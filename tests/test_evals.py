"""
tests/test_evals.py
-------------------
Unit tests for the evaluation harness:
- Schema serialization and immutability of inputs
- Streaming loader
- Metrics computation (including unknown/malformed labels and edge cases)
- Subprocess timeouts and environment variable safety
"""

import os
import pytest
from pathlib import Path

from evals.schema import EvalClaim, GoldEvidence, Prediction, load_eval_claims
from evals.metrics import compute_metrics, LABELS
from evals.run_eval import _build_retrieved_context, _require_verified_evidence, _run_single_claim
from src.literature.fetcher import Paper
from src.literature.fulltext import FullTextResult
from src.ingestion.chunker import TextChunk


def test_eval_claim_from_dict_does_not_mutate_input():
    raw_dict = {
        "id": "claim_test_1",
        "domain": "ml",
        "document_id": "doc_1",
        "claim": "Test claim statement",
        "gold_label": "supported",
        "gold_evidence": [
            {
                "source_id": "src_1",
                "source_title": "Paper 1",
                "quote": "Quote text",
            }
        ],
    }
    # Pass raw_dict and ensure original dictionary is untouched
    claim = EvalClaim.from_dict(raw_dict)
    assert "gold_evidence" in raw_dict
    assert len(raw_dict["gold_evidence"]) == 1
    assert claim.id == "claim_test_1"
    assert len(claim.gold_evidence) == 1
    assert claim.gold_evidence[0].source_id == "src_1"


def test_load_eval_claims_streaming(tmp_path):
    test_jsonl = tmp_path / "test_claims.jsonl"
    lines = [
        '{"id": "c1", "domain": "cs", "document_id": "d1", "claim": "Statement 1", "gold_label": "supported"}',
        '{"id": "c2", "domain": "bio", "document_id": "d2", "claim": "Statement 2", "gold_label": "refuted"}',
        '',  # empty line should be ignored
    ]
    test_jsonl.write_text("\n".join(lines), encoding="utf-8")

    loaded = load_eval_claims(test_jsonl)
    assert len(loaded) == 2
    assert loaded[0].id == "c1"
    assert loaded[1].id == "c2"


def test_compute_metrics_unknown_and_malformed_labels():
    claims = [
        EvalClaim(id="c1", domain="x", document_id="d1", claim="c1", gold_label="supported"),
        EvalClaim(id="c2", domain="x", document_id="d1", claim="c2", gold_label="REFUTED "),
        EvalClaim(id="c3", domain="x", document_id="d1", claim="c3", gold_label="custom_unknown_label"),
    ]
    predictions = [
        Prediction(claim_id="c1", predicted_label="SUPPORTED", confidence=0.8),
        Prediction(claim_id="c2", predicted_label="unverifiable", confidence=0.3),
        Prediction(claim_id="c3", predicted_label="UNEXPECTED_LABEL", confidence=0.5),
    ]

    # Must compute cleanly without KeyError
    metrics = compute_metrics(claims, predictions)
    assert metrics.num_claims == 3
    assert metrics.num_correct == 1
    assert metrics.accuracy == round(1 / 3, 4)


def test_compute_metrics_retrieval_recall_uses_evidence_ids():
    claims = [
        EvalClaim(
            id="c1", domain="x", document_id="d1", claim="c1",
            gold_label="supported",
            gold_evidence=[
                GoldEvidence(source_id="src_a", source_title="A"),
                GoldEvidence(source_id="src_b", source_title="B"),
            ],
        ),
        EvalClaim(
            id="c2", domain="x", document_id="d1", claim="c2",
            gold_label="unverifiable",
        ),
    ]
    predictions = [
        Prediction(
            claim_id="c1", predicted_label="SUPPORTED", confidence=0.8,
            evidence_ids=["src_a"],
        ),
        Prediction(claim_id="c2", predicted_label="UNVERIFIABLE", confidence=0.2),
    ]

    metrics = compute_metrics(claims, predictions)

    assert metrics.retrieval_recall_at_k == 0.5
    assert metrics.retrieval_claims == 1


def test_compute_metrics_direction_and_citation_rates():
    claims = [EvalClaim(
        id="c1", domain="x", document_id="d1", claim="c1",
        gold_label="supported",
        gold_evidence=[GoldEvidence(
            source_id="src_a", source_title="A", direction="supporting"
        )],
    )]
    predictions = [Prediction(
        claim_id="c1", predicted_label="SUPPORTED", confidence=0.8,
        evidence_ids=["src_a"],
        evidence_directions={"src_a": "supporting"},
        citation_statuses={"src_a": "resolved"},
    )]

    metrics = compute_metrics(claims, predictions)

    assert metrics.evidence_direction_accuracy == 1.0
    assert metrics.evidence_direction_items == 1
    assert metrics.citation_link_resolution_rate == 1.0
    assert metrics.citation_links_checked == 1


def test_compute_metrics_quote_verification_rate():
    claims = [
        EvalClaim(id="c1", domain="x", document_id="d1", claim="c1", gold_label="supported"),
        EvalClaim(id="c2", domain="x", document_id="d1", claim="c2", gold_label="supported"),
    ]
    predictions = [
        Prediction(
            claim_id="c1", predicted_label="SUPPORTED", confidence=0.8,
            quote_verification={"src_a": True},
        ),
        Prediction(
            claim_id="c2", predicted_label="UNVERIFIABLE", confidence=0.2,
            quote_verification={"src_b": False},
        ),
    ]

    metrics = compute_metrics(claims, predictions)

    assert metrics.quote_verification_rate == 0.5
    assert metrics.quotes_checked == 2


def test_compute_metrics_candidate_recall_is_separate_from_selected_evidence():
    claims = [EvalClaim(
        id="c1", domain="x", document_id="d1", claim="c1", gold_label="supported",
        gold_evidence=[GoldEvidence(source_id="gold", source_title="Gold")],
    )]
    predictions = [Prediction(
        claim_id="c1", predicted_label="UNVERIFIABLE", confidence=0.2,
        evidence_ids=[], retrieved_candidate_ids=["gold", "other"],
        candidate_identity_matches={"gold": ["gold"]},
    )]

    metrics = compute_metrics(claims, predictions)

    assert metrics.retrieval_recall_at_k == 0.0
    assert metrics.candidate_recall_at_k == 1.0
    assert metrics.candidate_mrr == 1.0
    assert metrics.candidate_ndcg == 1.0


def test_compute_metrics_records_shadow_safety_rates():
    claims = [
        EvalClaim(id="c1", domain="x", document_id="d1", claim="c1", gold_label="supported"),
        EvalClaim(id="c2", domain="x", document_id="d1", claim="c2", gold_label="supported"),
    ]
    predictions = [
        Prediction(claim_id="c1", predicted_label="UNVERIFIABLE", confidence=0.2,
                   shadow_disagreement=True, shadow_fallback=True),
        Prediction(claim_id="c2", predicted_label="UNVERIFIABLE", confidence=0.2),
    ]

    metrics = compute_metrics(claims, predictions)

    assert metrics.shadow_disagreement_rate == 0.5
    assert metrics.shadow_fallback_rate == 0.5


def test_verified_evidence_gate_abstains_without_verified_quote():
    prediction = Prediction(
        claim_id="c1", predicted_label="SUPPORTED", confidence=0.9,
        quote_verification={"paper": False},
    )

    gated = _require_verified_evidence(prediction, enabled=True)

    assert gated.predicted_label == "UNVERIFIABLE"
    assert gated.confidence == 0.35


def test_verified_evidence_gate_requires_the_verdict_direction():
    prediction = Prediction(
        claim_id="c1", predicted_label="REFUTED", confidence=0.9,
        evidence_directions={"support": "supporting", "counter": "contradicting"},
        quote_verification={"support": True, "counter": False},
    )

    gated = _require_verified_evidence(prediction, enabled=True)

    assert gated.predicted_label == "UNVERIFIABLE"


def test_run_eval_env_var_safety():
    # If GEMINI_API_KEY was not in os.environ, running a heuristic prediction
    # should NOT leave an empty string in os.environ
    os.environ.pop("GEMINI_API_KEY", None)
    claim = EvalClaim(id="c1", domain="x", document_id="d1", claim="test", gold_label="supported")
    pred = _run_single_claim(claim, provider="heuristic")

    assert "GEMINI_API_KEY" not in os.environ
    assert pred.claim_id == "c1"

    # If GEMINI_API_KEY was originally present, it should be restored
    os.environ["GEMINI_API_KEY"] = "original_secret_key"
    try:
        pred = _run_single_claim(claim, provider="heuristic")
        assert os.environ.get("GEMINI_API_KEY") == "original_secret_key"
    finally:
        os.environ.pop("GEMINI_API_KEY", None)


def test_gold_context_prediction_has_no_full_text_statuses(monkeypatch):
    monkeypatch.setenv("DOCUCHECK_ENABLE_DENSE_RETRIEVAL", "0")
    claim = EvalClaim(
        id="c-gold", domain="x", document_id="d1", claim="The treatment works",
        gold_label="supported", gold_evidence=[GoldEvidence(
            source_id="gold-paper", source_title="Gold paper", quote="The treatment works.",
        )],
    )

    prediction = _run_single_claim(claim, provider="heuristic", context_mode="gold")

    assert prediction.full_text_statuses == {}


def test_independent_context_uses_retrieved_papers_not_gold_evidence(monkeypatch):
    class FakeOpenAlex:
        def __init__(self):
            self.queries = []

        def search(self, query, limit=5):
            self.queries.append(query)
            return [Paper(
                paper_id="openalex-paper",
                title="OpenAlex paper",
                abstract="The treatment reduces mortality in the study population.",
                authors=[], year=2024, citation_count=1,
                source="openAlex", url="https://example.org/openalex-paper",
            )]

    class FakeLiteraturePipeline:
        def __init__(self):
            self.queries = []
            self.oa = FakeOpenAlex()

        def fetch(self, query, limit_per_source=5, cache_results=True):
            self.queries.append(query)
            return [Paper(
                paper_id="retrieved-paper",
                title="Retrieved paper",
                abstract="The treatment reduces mortality in the study population.",
                authors=[], year=2024, citation_count=1,
                source="semantic_scholar", url="https://example.org/paper",
            )]

    fake = FakeLiteraturePipeline()
    seen = {}

    def inspect_state(state):
        seen["papers"] = state.papers
        seen["passages"] = state.passages
        return state

    monkeypatch.setattr("evals.run_eval.fact_checker_node", inspect_state)
    claim = EvalClaim(
        id="c-independent",
        domain="medicine",
        document_id="d1",
        claim="The treatment reduces mortality.",
        gold_label="supported",
        gold_evidence=[GoldEvidence(
            source_id="gold-paper",
            source_title="OpenAlex paper",
            url="https://example.org/openalex-paper",
            quote="Gold-only evidence must not enter independent context.",
        )],
    )

    _run_single_claim(
        claim,
        provider="heuristic",
        context_mode="independent",
        retrieval_source="openalex",
        literature_pipeline=fake,
    )

    assert fake.queries == []
    assert fake.oa.queries == [claim.claim]
    assert [paper.paper_id for paper in seen["papers"]] == ["openalex-paper"]
    assert "Gold-only evidence" not in seen["passages"][0].text

    prediction = _run_single_claim(
        claim,
        provider="heuristic",
        context_mode="independent",
        retrieval_source="openalex",
        literature_pipeline=fake,
    )
    assert prediction.candidate_identity_matches == {"gold-paper": ["openalex-paper"]}


def test_independent_context_prefers_full_text_and_records_availability():
    class FakeOpenAlex:
        def search(self, query, limit=5):
            return [Paper(
                paper_id="openalex-paper",
                title="OpenAlex paper",
                abstract="Abstract fallback.",
                authors=[], year=2024, citation_count=1,
                source="openAlex", url="https://example.org/paper",
                full_text_url="https://example.org/paper.pdf",
                full_text_status="full_text",
            )]

    class FakeLiteraturePipeline:
        def __init__(self):
            self.oa = FakeOpenAlex()

    class FakeFullTextFetcher:
        def fetch(self, paper):
            return FullTextResult(
                status="full_text",
                source_url=paper.full_text_url,
                passages=[TextChunk(
                    "openalex-paper:chunk_0", "Full text evidence passage.", 0, 1,
                    document_id="openalex-paper", page_start=2,
                    metadata={"evidence_source": "full_text"},
                )],
            )

    claim = EvalClaim(
        id="c-full-text", domain="medicine", document_id="d1",
        claim="The treatment reduces mortality.", gold_label="supported",
    )

    papers, passages, availability = _build_retrieved_context(
        claim, FakeLiteraturePipeline(), retrieval_source="openalex",
        full_text_fetcher=FakeFullTextFetcher(),
    )

    assert [paper.paper_id for paper in papers] == ["openalex-paper"]
    assert passages[0].metadata["evidence_source"] == "full_text"
    assert availability == {"openalex-paper": "full_text"}


def test_independent_abstract_fallback_preserves_attempted_full_text_url():
    class FakeOpenAlex:
        def search(self, query, limit=5):
            return [Paper(
                paper_id="openalex-paper", title="OpenAlex paper",
                abstract="Abstract fallback.", authors=[], year=2024,
                citation_count=1, source="openAlex", url="https://example.org/landing",
                full_text_url="https://example.org/full.pdf", full_text_status="full_text",
            )]

    class FakeFullTextFetcher:
        def fetch(self, paper):
            return FullTextResult(
                status="source_unavailable", source_url=paper.full_text_url,
                reason="HTTP 404",
            )

    papers, passages, availability = _build_retrieved_context(
        EvalClaim(id="c-fallback", domain="x", document_id="d", claim="claim", gold_label="unverifiable"),
        type("Pipeline", (), {"oa": FakeOpenAlex()})(),
        retrieval_source="openalex", full_text_fetcher=FakeFullTextFetcher(),
    )

    assert papers[0].paper_id == "openalex-paper"
    assert passages[0].metadata["source_url"] == "https://example.org/full.pdf"
    assert availability == {"openalex-paper": "source_unavailable"}


def test_retrieved_context_reuses_supplied_candidate_pool():
    class FailingOpenAlex:
        def search(self, query, limit=5):
            raise AssertionError("provider should not be called")

    paper = Paper(
        paper_id="pooled-paper", title="Pooled paper", abstract="Evidence", authors=[],
        year=2024, citation_count=1, source="openAlex", url="https://example.org/paper",
    )
    papers, _, _ = _build_retrieved_context(
        EvalClaim(id="pool", domain="x", document_id="d", claim="claim", gold_label="unverifiable"),
        type("Pipeline", (), {"oa": FailingOpenAlex()})(),
        retrieval_source="openalex", candidate_ranker="baseline20",
        candidate_papers=[paper], full_text_fetcher=type(
            "Fetcher", (), {"fetch": lambda self, item: FullTextResult(status="metadata_only")}
        )(),
    )

    assert [item.paper_id for item in papers] == ["pooled-paper"]
