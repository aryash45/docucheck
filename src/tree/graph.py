"""
src/tree/graph.py
-----------------
Wires the five nodes into a plan-execute-verify pipeline.

Design
------
This is a pure-Python state machine with the same semantics as LangGraph
but zero extra dependencies.  Each step calls one node function, passes the
mutated ResearchState to the next, and the final state is serialised into a
structured evidence map.

Flow
----
    topic + papers (Stage 1)
          ↓
    [planner_node]        → generates research angles
          ↓
    [executor_node]       → gathers evidence per angle (calls Stage 2 sandbox)
          ↓
    [verifier_node]       → scores each angle's evidence strength
          ↓
    [claim_extractor_node]→ pulls verifiable claims from passing angles
          ↓
    [fact_checker_node]   → cross-references each claim against papers
          ↓
    structured evidence map  (consumed by Stage 5 writer)

Usage
-----
    from src.tree.graph import ResearchGraph
    from src.literature.fetcher import LiteraturePipeline

    pipeline = LiteraturePipeline()
    papers = pipeline.fetch("attention mechanism transformers")

    graph = ResearchGraph()
    output = graph.run(topic="attention mechanism transformers", papers=papers)
    # output is a dict with keys: angles, evidence, scores, claims, verifications
"""

from __future__ import annotations

import logging
import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .state import PipelineTraceEvent, ResearchState
from .nodes import (
    planner_node,
    executor_node,
    verifier_node,
    claim_extractor_node,
    fact_checker_node,
)

logger = logging.getLogger(__name__)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _state_counts(state: ResearchState) -> dict[str, int]:
    return {
        "papers": len(state.papers),
        "angles": len(state.angles),
        "evidence": len(state.evidence),
        "scores": len(state.scores),
        "claims": len(state.claims),
        "verifications": len(state.verifications),
        "errors": len(state.errors),
    }


def _run_traced_node(state: ResearchState, step_name: str, node_fn: Any) -> ResearchState:
    started_at = _utc_now()
    step_start = time.monotonic()
    inputs = _state_counts(state)
    status = "ok"
    error = ""

    try:
        state = node_fn(state)
    except Exception as exc:
        status = "error"
        error = str(exc)
        state.status = "failed"
        state.errors.append(f"Node '{step_name}' raised: {exc}")
        logger.error("ResearchGraph: %s raised: %s", step_name, exc, exc_info=True)

    state.trace.append(PipelineTraceEvent(
        node=step_name,
        status=status,
        started_at=started_at,
        duration_ms=round((time.monotonic() - step_start) * 1000),
        inputs=inputs,
        outputs=_state_counts(state),
        error=error,
    ))
    return state

# Full 5-node pipeline (Mode 1 — Research Scaffold)
_PIPELINE: list[tuple[str, Any]] = [
    ("planner",         planner_node),
    ("executor",        executor_node),
    ("verifier",        verifier_node),
    ("claim_extractor", claim_extractor_node),
    ("fact_checker",    fact_checker_node),
]

# Fact-check-only pipeline (Mode 3 — Fact Check uploaded document)
# Skips planner/executor/verifier/claim extraction; claims are pre-populated
# by IngestionPipeline and must retain their ingestion IDs.
_FACT_CHECK_PIPELINE: list[tuple[str, Any]] = [
    ("fact_checker",    fact_checker_node),
]

_EMPTY_FACT_CHECK_ERROR = (
    "Fact-check run received pre-populated claims but produced no claims "
    "or verifications."
)


class ResearchGraph:
    """
    The plan-execute-verify graph.

    Parameters
    ----------
    budget_usd : float
        Total E2B sandbox budget for one run.  Defaults to $0.50.
    max_angles : int
        How many research angles the planner generates.  Defaults to 3.
    evidence_score_threshold : float
        Minimum verifier score (0–1) for an angle to be considered strong.
    """

    def __init__(
        self,
        budget_usd: float = 0.50,
        max_angles: int = 3,
        evidence_score_threshold: float = 0.3,
        checkpoint_dir: str | Path | None = None,
    ):
        self.budget_usd = budget_usd
        self.max_angles = max_angles
        self.evidence_score_threshold = evidence_score_threshold
        self.checkpoint_dir = Path(checkpoint_dir) if checkpoint_dir else None

    def _checkpoint(self, state: ResearchState, step_name: str) -> None:
        if self.checkpoint_dir is None:
            return
        run_dir = self.checkpoint_dir / state.run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        target = run_dir / f"{step_name}.json"
        temp = target.with_suffix(".tmp")
        temp.write_text(json.dumps(state.to_output_dict(), indent=2), encoding="utf-8")
        temp.replace(target)

    def run(self, topic: str, papers: list) -> dict:
        """
        Execute the full pipeline and return the structured evidence map.

        Parameters
        ----------
        topic : str
            Research topic / question.
        papers : list[Paper]
            Papers returned by LiteraturePipeline.fetch() (Stage 1).

        Returns
        -------
        dict
            Structured evidence map.  Keys: topic, angles, evidence,
            scores, claims, verifications, budget, errors.
        """
        state = ResearchState(
            run_id=uuid.uuid4().hex,
            topic=topic,
            papers=papers,
            budget_usd=self.budget_usd,
            max_angles=self.max_angles,
            evidence_score_threshold=self.evidence_score_threshold,
        )

        logger.info(
            "ResearchGraph: starting run | topic='%s' papers=%d budget=$%.2f",
            topic, len(papers), self.budget_usd,
        )
        t0 = time.monotonic()

        for step_name, node_fn in _PIPELINE:
            logger.info("ResearchGraph: → %s", step_name)
            step_start = time.monotonic()
            state = _run_traced_node(state, step_name, node_fn)
            self._checkpoint(state, step_name)
            logger.info(
                "ResearchGraph: ← %s (%.2fs)", step_name, time.monotonic() - step_start
            )
            if state.status == "failed":
                break

        if state.status != "failed":
            state.status = "degraded" if state.errors else "completed"
        output = state.to_output_dict()
        elapsed = time.monotonic() - t0
        logger.info(
            "ResearchGraph: done in %.2fs | angles=%d claims=%d verified=%d errors=%d",
            elapsed,
            len(state.angles),
            len(state.claims),
            len(state.verifications),
            len(state.errors),
        )

        state.output = output
        return output

    def run_from_state(self, state: ResearchState) -> ResearchState:
        """
        Lower-level entry point: accepts a pre-built ResearchState,
        runs the full pipeline, and returns the mutated state (not the dict).
        Useful for testing individual nodes or resuming partial runs.
        """
        if not state.run_id:
            state.run_id = uuid.uuid4().hex
        for step_name, node_fn in _PIPELINE:
            state = _run_traced_node(state, step_name, node_fn)
            self._checkpoint(state, step_name)
            if state.status == "failed":
                break
        if state.status != "failed":
            state.status = "degraded" if state.errors else "completed"
        state.output = state.to_output_dict()
        return state

    def run_fact_check_only(self, state: ResearchState) -> ResearchState:
        """
        Mode 3 — Fact Check an uploaded document.

        Accepts a ResearchState whose ``claims`` field has already been
        populated by ``IngestionPipeline.run()``.  Runs only the
        FactChecker only, bypassing the Planner, Executor, Verifier, and
        ClaimExtractor nodes so ingestion claims and IDs remain unchanged.

        Parameters
        ----------
        state : ResearchState
            Must have ``state.claims`` populated before calling this method.
            ``state.papers`` should ideally contain a literature corpus for
            fact-checking context (can be empty; verdicts will be UNVERIFIABLE).

        Returns
        -------
        ResearchState
            Mutated state with ``state.verifications`` and ``state.output`` set.
        """
        if not state.run_id:
            state.run_id = uuid.uuid4().hex
        logger.info(
            "ResearchGraph.run_fact_check_only: claims=%d papers=%d",
            len(state.claims), len(state.papers),
        )
        t0 = time.monotonic()
        input_claim_count = len(state.claims)

        for step_name, node_fn in _FACT_CHECK_PIPELINE:
            logger.info("ResearchGraph: → %s (fact-check-only)", step_name)
            state = _run_traced_node(state, step_name, node_fn)
            self._checkpoint(state, step_name)
            if state.status == "failed":
                break

        if input_claim_count > 0 and (not state.claims or not state.verifications):
            state.errors.append(_EMPTY_FACT_CHECK_ERROR)
            state.status = "failed"
            logger.error(
                "ResearchGraph.run_fact_check_only: %s input=%d output_claims=%d "
                "verifications=%d",
                _EMPTY_FACT_CHECK_ERROR,
                input_claim_count,
                len(state.claims),
                len(state.verifications),
            )

        if state.status != "failed":
            state.status = "degraded" if state.errors else "completed"
        state.output = state.to_output_dict()
        logger.info(
            "ResearchGraph.run_fact_check_only: done in %.2fs | verified=%d errors=%d",
            time.monotonic() - t0,
            len(state.verifications),
            len(state.errors),
        )
        return state
