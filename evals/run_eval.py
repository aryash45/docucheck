"""
evals/run_eval.py
-----------------
Eval runner: loads a claim dataset, runs each claim through the DocuCheck
heuristic (or LLM) verification path, computes metrics, and writes outputs.

Usage:
    python -m evals.run_eval --dataset evals/data/smoke.jsonl
    python -m evals.run_eval --dataset evals/data/smoke.jsonl --provider gemini
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evals.schema import EvalClaim, EvalConfig, EvalRunSummary, Prediction, load_eval_claims
from evals.metrics import compute_metrics
from evals.identity import match_gold_sources
from evals.ranking import rank_papers
from src.literature.fetcher import LiteraturePipeline, Paper
from src.literature.fulltext import FullTextFetcher
from src.ingestion.chunker import TextChunk
from src.tree.state import Claim, ResearchState
from src.tree.nodes import fact_checker_node

logger = logging.getLogger(__name__)


def _git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL, text=True, timeout=5,
        ).strip()
    except Exception:
        return "unknown"


def _git_branch() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            stderr=subprocess.DEVNULL, text=True, timeout=5,
        ).strip()
    except Exception:
        return "unknown"


def _build_mock_papers(claim: EvalClaim) -> list[Paper]:
    """Build Paper objects from the claim's gold evidence for retrieval context."""
    papers = []
    for ev in claim.gold_evidence:
        papers.append(Paper(
            paper_id=ev.source_id,
            title=ev.source_title,
            abstract=ev.quote or "",
            authors=[],
            year=0,
            citation_count=0,
            source="eval_gold",
            url=ev.url,
        ))
    return papers


def _build_mock_passages(claim: EvalClaim) -> list[TextChunk]:
    passages = []
    for index, ev in enumerate(claim.gold_evidence):
        location = ev.location or {}
        passages.append(TextChunk(
            chunk_id=f"{ev.source_id}:eval_chunk_{index}",
            text=ev.quote or ev.source_title,
            sentence_start=index,
            sentence_end=index + 1,
            document_id=ev.source_id,
            char_start=location.get("char_start", 0),
            char_end=location.get("char_end", len(ev.quote or ev.source_title)),
            page_start=location.get("page"),
            page_end=location.get("page"),
            metadata=ev.conditions,
        ))
    return passages


def _build_retrieved_context(
    claim: EvalClaim,
    literature_pipeline: LiteraturePipeline,
    retrieval_source: str = "openalex",
    full_text_fetcher: FullTextFetcher | None = None,
    candidate_ranker: str = "none",
    candidate_papers: list[Paper] | None = None,
) -> tuple[list[Paper], list[TextChunk], dict[str, str]]:
    """Fetch independent papers and prefer public full-text passages."""
    candidate_limit = 20 if candidate_ranker in {"tfidf", "baseline20"} else 5
    if candidate_papers is not None:
        papers = list(candidate_papers)
    elif retrieval_source == "openalex":
        papers = literature_pipeline.oa.search(claim.claim, limit=candidate_limit)
    else:
        papers = literature_pipeline.fetch(claim.claim, limit_per_source=candidate_limit, cache_results=False)
    papers = rank_papers(claim.claim, papers, top_k=5) if candidate_ranker == "tfidf" else papers[:5]
    passages = []
    full_text_statuses = {}
    fetcher = full_text_fetcher or FullTextFetcher()
    for paper in papers:
        result = fetcher.fetch(paper)
        full_text_statuses[paper.paper_id] = result.status
        if result.passages:
            passages.extend(result.passages)
            continue
        if paper.abstract.strip():
            passages.append(TextChunk(
                chunk_id=f"{paper.paper_id}:abstract",
                text=paper.abstract,
                sentence_start=0,
                sentence_end=1,
                document_id=paper.paper_id,
                char_start=0,
                char_end=len(paper.abstract),
                metadata={
                    "retrieval_source": paper.source,
                    "evidence_source": "abstract",
                    "availability": result.status,
                    "source_url": result.source_url or paper.url,
                },
            ))
    return papers, passages, full_text_statuses


def _run_single_claim(
    eval_claim: EvalClaim,
    provider: str,
    resolve_citations: bool = False,
    context_mode: str = "none",
    literature_pipeline: LiteraturePipeline | None = None,
    retrieval_source: str = "openalex",
    full_text_fetcher: FullTextFetcher | None = None,
    candidate_ranker: str = "none",
    candidate_papers: list[Paper] | None = None,
) -> Prediction:
    """Run the DocuCheck verifier on a single eval claim and return a Prediction."""
    full_text_statuses = {}
    if context_mode == "gold":
        papers = _build_mock_papers(eval_claim)
        passages = _build_mock_passages(eval_claim)
    elif context_mode == "independent":
        pipeline = literature_pipeline or LiteraturePipeline()
        papers, passages, full_text_statuses = _build_retrieved_context(
            eval_claim, pipeline, retrieval_source=retrieval_source,
            full_text_fetcher=full_text_fetcher,
            candidate_ranker=candidate_ranker,
            candidate_papers=candidate_papers,
        )
    else:
        papers = []
        passages = []
    retrieved_candidate_ids = [paper.paper_id for paper in papers]
    candidate_identity_matches = match_gold_sources(eval_claim, papers)
    tree_claim = Claim(
        claim_id=eval_claim.id,
        angle_id="eval",
        text=eval_claim.claim,
        source_titles=[p.title for p in papers],
    )

    state = ResearchState(
        topic=eval_claim.domain,
        papers=papers,
        claims=[tree_claim],
        passages=passages,
        resolve_citations=resolve_citations,
    )

    # Force heuristic path if provider is not gemini
    had_key = "GEMINI_API_KEY" in os.environ
    original_key = os.environ.get("GEMINI_API_KEY")
    if provider != "gemini":
        os.environ["GEMINI_API_KEY"] = "your_dummy"

    try:
        state = fact_checker_node(state)
    finally:
        if provider != "gemini":
            if had_key and original_key is not None:
                os.environ["GEMINI_API_KEY"] = original_key
            else:
                os.environ.pop("GEMINI_API_KEY", None)

    if state.verifications:
        v = state.verifications[0]
        evidence_ids = [item.source_id for item in v.evidence if item.source_id]
        evidence_directions = {
            item.source_id: item.direction for item in v.evidence
        }
        citation_statuses = {
            status.source_id: status.status for status in state.citation_statuses
        }
        quote_verification = {
            status.source_id: status.quote_verified
            for status in state.citation_statuses
            if status.status in {"resolved", "unresolved", "invalid"}
        }
        return Prediction(
            claim_id=eval_claim.id,
            predicted_label=v.verdict,
            confidence=v.confidence,
            evidence_ids=evidence_ids,
            evidence_directions=evidence_directions,
            citation_statuses=citation_statuses,
            quote_verification=quote_verification,
            retrieved_candidate_ids=retrieved_candidate_ids,
            candidate_identity_matches=candidate_identity_matches,
            full_text_statuses=full_text_statuses,
            fallback_used=(provider != "gemini"),
        )

    return Prediction(
        claim_id=eval_claim.id,
        predicted_label="UNVERIFIABLE",
        confidence=0.0,
        fallback_used=True,
        retrieved_candidate_ids=retrieved_candidate_ids,
        candidate_identity_matches=candidate_identity_matches,
        full_text_statuses=full_text_statuses,
        error="No verification produced",
    )


def _fetch_candidate_pool(claim: EvalClaim, pipeline: LiteraturePipeline, source: str) -> list[Paper]:
    if source == "openalex":
        return pipeline.oa.search(claim.claim, limit=20)
    return pipeline.fetch(claim.claim, limit_per_source=20, cache_results=False)


def _require_verified_evidence(prediction: Prediction, enabled: bool) -> Prediction:
    direction = {"SUPPORTED": "supporting", "REFUTED": "contradicting"}.get(
        prediction.predicted_label
    )
    required_sources = [
        source_id for source_id, item_direction in prediction.evidence_directions.items()
        if item_direction == direction
    ]
    if enabled and direction and not any(
        prediction.quote_verification.get(source_id, False) for source_id in required_sources
    ):
        prediction.predicted_label = "UNVERIFIABLE"
        prediction.confidence = min(prediction.confidence, 0.35)
    return prediction


def run_eval(
    dataset_path: str,
    provider: str = "heuristic",
    notes: str = "",
    resolve_citations: bool = False,
    context_mode: str = "none",
    retrieval_source: str = "openalex",
    candidate_ranker: str = "none",
) -> Path:
    """Run the full eval: load claims, predict, compute metrics, write outputs."""
    claims = load_eval_claims(dataset_path)
    logger.info("Loaded %d eval claims from %s", len(claims), dataset_path)

    literature_pipeline = LiteraturePipeline() if context_mode == "independent" else None

    # Run predictions
    predictions: list[Prediction] = []
    for claim in claims:
        t0 = time.monotonic()
        if candidate_ranker == "shadow_tfidf":
            pool = _fetch_candidate_pool(claim, literature_pipeline, retrieval_source)
            ranked = _run_single_claim(
                claim, provider, resolve_citations=resolve_citations, context_mode=context_mode,
                literature_pipeline=literature_pipeline, retrieval_source=retrieval_source,
                full_text_fetcher=FullTextFetcher() if context_mode == "independent" else None,
                candidate_ranker="tfidf",
                candidate_papers=pool,
            )
            ranked = _require_verified_evidence(ranked, resolve_citations)
            risky = (
                ranked.predicted_label == "UNVERIFIABLE"
                or not ranked.evidence_ids
                or ranked.confidence < 0.6
            )
            baseline = ranked
            if risky:
                baseline = _run_single_claim(
                    claim, provider, resolve_citations=resolve_citations, context_mode=context_mode,
                    literature_pipeline=literature_pipeline, retrieval_source=retrieval_source,
                    full_text_fetcher=FullTextFetcher() if context_mode == "independent" else None,
                    candidate_ranker="baseline20", candidate_papers=pool,
                )
                baseline = _require_verified_evidence(baseline, resolve_citations)
            pred = baseline if risky else ranked
            pred.retrieved_candidate_ids = ranked.retrieved_candidate_ids
            pred.candidate_identity_matches = ranked.candidate_identity_matches
            pred.shadow_disagreement = ranked.predicted_label != baseline.predicted_label
            pred.shadow_fallback = risky or pred.shadow_disagreement
        else:
            pred = _run_single_claim(
                claim, provider, resolve_citations=resolve_citations, context_mode=context_mode,
                literature_pipeline=literature_pipeline, retrieval_source=retrieval_source,
                full_text_fetcher=FullTextFetcher() if context_mode == "independent" else None,
                candidate_ranker=candidate_ranker,
            )
        elapsed = round((time.monotonic() - t0) * 1000)
        predictions.append(pred)
        logger.info(
            "  %s: gold=%s pred=%s conf=%.2f (%dms)",
            claim.id, claim.gold_label, pred.predicted_label, pred.confidence, elapsed,
        )

    # Compute metrics
    metrics = compute_metrics(claims, predictions)
    logger.info(
        "Metrics: accuracy=%.2f%% f1_macro=%.4f conf_wrong=%.2f%% abstention=%.2f%%",
        metrics.accuracy * 100, metrics.f1_macro,
        metrics.confidently_wrong_rate * 100, metrics.abstention_rate * 100,
    )

    # Write outputs
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = Path("outputs/evals") / timestamp
    out_dir.mkdir(parents=True, exist_ok=True)

    git_sha = _git_sha()
    config = EvalConfig(
        git_sha=git_sha,
        branch=_git_branch(),
        dataset=Path(dataset_path).name,
        provider=provider,
        model="gemini-1.5-flash" if provider == "gemini" else "none",
        thresholds={"confidence": 0.6},
        environment={
            "forced_heuristic": provider != "gemini",
            "context_mode": context_mode,
            "gold_evidence_as_context": context_mode == "gold",
            "independent_retrieval": context_mode == "independent",
            "resolve_citations": resolve_citations,
            "retrieval_source": retrieval_source,
            "candidate_ranker": candidate_ranker,
        },
        notes=notes,
    )

    (out_dir / "config.json").write_text(config.to_json(), encoding="utf-8")
    (out_dir / "metrics.json").write_text(
        json.dumps(metrics.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    with (out_dir / "predictions.jsonl").open("w", encoding="utf-8") as f:
        for p in predictions:
            f.write(p.to_json() + "\n")

    # Append to index
    index_path = Path("outputs/evals/index.jsonl")
    index_path.parent.mkdir(parents=True, exist_ok=True)
    summary = EvalRunSummary(
        timestamp=timestamp,
        git_sha=git_sha,
        dataset=Path(dataset_path).name,
        provider=provider,
        accuracy=metrics.accuracy,
        f1_macro=metrics.f1_macro,
        confidently_wrong_rate=metrics.confidently_wrong_rate,
        abstention_rate=metrics.abstention_rate,
        num_claims=metrics.num_claims,
        retrieval_recall_at_k=metrics.retrieval_recall_at_k,
        evidence_direction_accuracy=metrics.evidence_direction_accuracy,
        citation_link_resolution_rate=metrics.citation_link_resolution_rate,
        quote_verification_rate=metrics.quote_verification_rate,
        candidate_recall_at_k=metrics.candidate_recall_at_k,
        candidate_mrr=metrics.candidate_mrr,
        candidate_ndcg=metrics.candidate_ndcg,
        shadow_disagreement_rate=metrics.shadow_disagreement_rate,
        shadow_fallback_rate=metrics.shadow_fallback_rate,
        full_text_coverage_rate=metrics.full_text_coverage_rate,
        notes=notes,
    )
    with index_path.open("a", encoding="utf-8") as f:
        f.write(summary.to_json() + "\n")

    _append_changelog_row(
        date=datetime.now(timezone.utc).date().isoformat(),
        git_sha=git_sha,
        dataset=Path(dataset_path).name,
        provider=provider,
        change=notes or f"{provider} baseline",
        metrics=metrics,
    )

    logger.info("Results written to %s", out_dir)
    return out_dir


def _append_changelog_row(
    *, date: str, git_sha: str, dataset: str, provider: str,
    change: str, metrics,
) -> None:
    """Append one measured run to the human-readable metrics changelog."""
    changelog = Path("evals/results/CHANGELOG.md")
    changelog.parent.mkdir(parents=True, exist_ok=True)
    if not changelog.exists():
        changelog.write_text(
            "# DocuCheck Eval Metrics Changelog\n\n"
            "| Date | Git SHA | Dataset | Provider | Change | Accuracy | F1 Macro | Conf-Wrong | Abstention | Notes |\n"
            "|------|---------|---------|----------|--------|----------|----------|------------|------------|-------|\n",
            encoding="utf-8",
        )
    row = (
        f"| {date} | {git_sha} | {dataset} | {provider} | {change.replace('|', '/')} | "
        f"{metrics.accuracy:.4f} | {metrics.f1_macro:.4f} | "
        f"{metrics.confidently_wrong_rate:.4f} | {metrics.abstention_rate:.4f} | "
        f"retrieval_recall={metrics.retrieval_recall_at_k} ({metrics.retrieval_claims} claims); "
        f"candidate_recall={metrics.candidate_recall_at_k}; "
        f"candidate_mrr={metrics.candidate_mrr}; candidate_ndcg={metrics.candidate_ndcg} |\n"
    )
    with changelog.open("a", encoding="utf-8") as f:
        f.write(row)


def main():
    parser = argparse.ArgumentParser(description="DocuCheck eval runner")
    parser.add_argument("--dataset", required=True, help="Path to eval JSONL file")
    parser.add_argument("--provider", default="heuristic", choices=["heuristic", "gemini"],
                        help="Verification provider (default: heuristic)")
    parser.add_argument("--notes", default="", help="Free-text notes for this run")
    parser.add_argument(
        "--resolve-citations", action="store_true",
        help="Perform bounded HTTP citation checks (network-enabled run)",
    )
    parser.add_argument(
        "--context-mode", choices=["none", "gold", "independent"], default="none",
        help="Evaluation context: empty, gold fixture, or live independent retrieval",
    )
    parser.add_argument(
        "--retrieval-source", choices=["openalex", "combined"], default="openalex",
        help="Independent retrieval source: OpenAlex only or existing combined pipeline",
    )
    parser.add_argument(
        "--candidate-ranker", choices=["none", "tfidf", "shadow_tfidf"], default="none",
        help="Evaluation-only candidate ranking experiment",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s — %(message)s")
    out_dir = run_eval(
        args.dataset, args.provider, args.notes, args.resolve_citations, args.context_mode,
        args.retrieval_source,
        args.candidate_ranker,
    )
    print(f"\n[OK] Eval complete. Results: {out_dir}")


if __name__ == "__main__":
    main()
