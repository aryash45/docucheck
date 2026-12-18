"""
evals/metrics.py
----------------
Compute verification quality metrics from predictions against gold labels.

Reports: accuracy, per-class P/R/F1, confidently-wrong rate, abstention rate,
and retrieval recall when evidence labels exist.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field, asdict
from typing import Sequence

from .schema import EvalClaim, Prediction

LABELS = ("supported", "refuted", "unverifiable")
_CONFIDENCE_THRESHOLD = 0.6


@dataclass
class ClassMetrics:
    label: str
    precision: float = 0.0
    recall: float = 0.0
    f1: float = 0.0
    support: int = 0


@dataclass
class EvalMetrics:
    accuracy: float = 0.0
    per_class: list[ClassMetrics] = field(default_factory=list)
    f1_macro: float = 0.0
    confidently_wrong_rate: float = 0.0
    abstention_rate: float = 0.0
    retrieval_recall_at_k: float | None = None
    retrieval_claims: int = 0
    evidence_direction_accuracy: float | None = None
    evidence_direction_items: int = 0
    citation_link_resolution_rate: float | None = None
    citation_links_checked: int = 0
    quote_verification_rate: float | None = None
    quotes_checked: int = 0
    candidate_recall_at_k: float | None = None
    candidate_retrieval_claims: int = 0
    candidate_mrr: float | None = None
    candidate_ndcg: float | None = None
    shadow_disagreement_rate: float = 0.0
    shadow_fallback_rate: float = 0.0
    full_text_coverage_rate: float | None = None
    full_text_claims: int = 0
    num_claims: int = 0
    num_correct: int = 0
    num_confidently_wrong: int = 0
    num_abstained: int = 0
    label_distribution: dict[str, int] = field(default_factory=dict)
    predicted_distribution: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["per_class"] = [asdict(c) for c in self.per_class]
        return d


def _safe_div(a: float, b: float) -> float:
    return a / b if b else 0.0


def _class_prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p = _safe_div(tp, tp + fp)
    r = _safe_div(tp, tp + fn)
    f1 = _safe_div(2 * p * r, p + r)
    return round(p, 4), round(r, 4), round(f1, 4)


def compute_metrics(
    claims: Sequence[EvalClaim],
    predictions: Sequence[Prediction],
    confidence_threshold: float = _CONFIDENCE_THRESHOLD,
) -> EvalMetrics:
    """Compute all eval metrics from gold claims and model predictions."""
    pred_map = {p.claim_id: p for p in predictions}
    n = len(claims)
    if n == 0:
        return EvalMetrics()

    correct = 0
    confidently_wrong = 0
    abstained = 0
    gold_counts: Counter[str] = Counter()
    pred_counts: Counter[str] = Counter()
    tp: dict[str, int] = {l: 0 for l in LABELS}
    fp: dict[str, int] = {l: 0 for l in LABELS}
    fn: dict[str, int] = {l: 0 for l in LABELS}

    for claim in claims:
        pred = pred_map.get(claim.id)
        gold = claim.gold_label.strip().lower()
        gold_counts[gold] += 1

        if pred is None:
            if gold in fn:
                fn[gold] += 1
            continue

        predicted = pred.predicted_label.strip().lower()
        pred_counts[predicted] += 1

        if predicted == "unverifiable":
            abstained += 1

        if predicted == gold:
            correct += 1
            if gold in tp:
                tp[gold] += 1
        else:
            if predicted in fp:
                fp[predicted] += 1
            if gold in fn:
                fn[gold] += 1
            if pred.confidence >= confidence_threshold:
                confidently_wrong += 1

    # Per-class metrics
    per_class = []
    f1_sum = 0.0
    for label in LABELS:
        p, r, f1 = _class_prf(tp[label], fp[label], fn[label])
        per_class.append(ClassMetrics(label=label, precision=p, recall=r, f1=f1, support=gold_counts[label]))
        f1_sum += f1

    # Retrieval recall (if any gold evidence exists). This is intentionally
    # computed from IDs supplied by the runner rather than from verdict text.
    # A future retriever can populate Prediction.evidence_ids without changing
    # the metric implementation.
    retrieval_recalls: list[float] = []
    for claim in claims:
        gold_ids = {e.source_id for e in claim.gold_evidence if e.source_id}
        if not gold_ids:
            continue
        pred = pred_map.get(claim.id)
        predicted_ids = set(pred.evidence_ids) if pred else set()
        retrieval_recalls.append(len(gold_ids & predicted_ids) / len(gold_ids))
    retrieval_recall = (
        round(sum(retrieval_recalls) / len(retrieval_recalls), 4)
        if retrieval_recalls else None
    )

    candidate_recalls: list[float] = []
    for claim in claims:
        gold_ids = {e.source_id for e in claim.gold_evidence if e.source_id}
        pred = pred_map.get(claim.id)
        if not gold_ids or not pred or not pred.retrieved_candidate_ids:
            continue
        if pred.candidate_identity_matches:
            matched_gold = {
                source_id
                for source_id in gold_ids
                if pred.candidate_identity_matches.get(source_id)
            }
            candidate_recalls.append(len(matched_gold) / len(gold_ids))
        else:
            # Preserve compatibility for callers that construct legacy
            # predictions without identity diagnostics.
            candidate_recalls.append(
                len(gold_ids & set(pred.retrieved_candidate_ids)) / len(gold_ids)
            )
    candidate_recall = (
        round(sum(candidate_recalls) / len(candidate_recalls), 4)
        if candidate_recalls else None
    )

    candidate_mrrs: list[float] = []
    candidate_ndcgs: list[float] = []
    for claim in claims:
        pred = pred_map.get(claim.id)
        if not pred or not pred.candidate_identity_matches:
            continue
        gold_ids = [e.source_id for e in claim.gold_evidence if e.source_id]
        matched_ids = {
            candidate_id
            for source_id in gold_ids
            for candidate_id in pred.candidate_identity_matches.get(source_id, [])
        }
        ranked = pred.retrieved_candidate_ids
        rank = next((index + 1 for index, candidate_id in enumerate(ranked) if candidate_id in matched_ids), None)
        candidate_mrrs.append(1.0 / rank if rank else 0.0)
        relevance = [1 if candidate_id in matched_ids else 0 for candidate_id in ranked]
        dcg = sum(value / math.log2(index + 2) for index, value in enumerate(relevance))
        ideal = sorted(relevance, reverse=True)
        idcg = sum(value / math.log2(index + 2) for index, value in enumerate(ideal))
        candidate_ndcgs.append(dcg / idcg if idcg else 0.0)

    full_text_statuses = [
        status
        for pred in predictions
        for status in pred.full_text_statuses.values()
    ]
    full_text_coverage = (
        round(sum(status == "full_text" for status in full_text_statuses) / len(full_text_statuses), 4)
        if full_text_statuses else None
    )

    direction_matches = 0
    direction_items = 0
    for claim in claims:
        gold_directions = {
            evidence.source_id: evidence.direction
            for evidence in claim.gold_evidence
            if evidence.source_id and evidence.direction
        }
        pred = pred_map.get(claim.id)
        if not pred:
            continue
        for source_id, direction in pred.evidence_directions.items():
            if source_id in gold_directions:
                direction_items += 1
                direction_matches += int(direction == gold_directions[source_id])
    direction_accuracy = (
        round(direction_matches / direction_items, 4)
        if direction_items else None
    )

    checked_statuses = [
        status
        for pred in predictions
        for status in pred.citation_statuses.values()
        if status in {"resolved", "unresolved", "invalid"}
    ]
    citation_resolution = (
        round(sum(status == "resolved" for status in checked_statuses) / len(checked_statuses), 4)
        if checked_statuses else None
    )

    quote_checks = [
        verified
        for pred in predictions
        for verified in pred.quote_verification.values()
    ]
    quote_verification_rate = (
        round(sum(quote_checks) / len(quote_checks), 4)
        if quote_checks else None
    )
    shadow_disagreements = sum(pred.shadow_disagreement for pred in predictions)
    shadow_fallbacks = sum(pred.shadow_fallback for pred in predictions)

    return EvalMetrics(
        accuracy=round(_safe_div(correct, n), 4),
        per_class=per_class,
        f1_macro=round(_safe_div(f1_sum, len(LABELS)), 4),
        confidently_wrong_rate=round(_safe_div(confidently_wrong, n), 4),
        abstention_rate=round(_safe_div(abstained, n), 4),
        retrieval_recall_at_k=retrieval_recall,
        retrieval_claims=len(retrieval_recalls),
        evidence_direction_accuracy=direction_accuracy,
        evidence_direction_items=direction_items,
        citation_link_resolution_rate=citation_resolution,
        citation_links_checked=len(checked_statuses),
        quote_verification_rate=quote_verification_rate,
        quotes_checked=len(quote_checks),
        candidate_recall_at_k=candidate_recall,
        candidate_retrieval_claims=len(candidate_recalls),
        candidate_mrr=round(sum(candidate_mrrs) / len(candidate_mrrs), 4) if candidate_mrrs else None,
        candidate_ndcg=round(sum(candidate_ndcgs) / len(candidate_ndcgs), 4) if candidate_ndcgs else None,
        shadow_disagreement_rate=round(_safe_div(shadow_disagreements, n), 4),
        shadow_fallback_rate=round(_safe_div(shadow_fallbacks, n), 4),
        full_text_coverage_rate=full_text_coverage,
        full_text_claims=len(full_text_statuses),
        num_claims=n,
        num_correct=correct,
        num_confidently_wrong=confidently_wrong,
        num_abstained=abstained,
        label_distribution=dict(gold_counts),
        predicted_distribution=dict(pred_counts),
    )
