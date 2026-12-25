"""Evidence construction and direction classification for claim verification."""

from __future__ import annotations

import re

from src.retrieval.evidence import RetrievedPassage
from .state import PassageEvidence

_NEGATION = re.compile(
    r"\b(?:not|no|never|without|fails? to|unable to|contrary|however|refute|disagree)\b",
    re.IGNORECASE,
)
_ABSENCE = re.compile(
    r"\b(?:not reported|not specified|no comparable evidence|no evidence|"
    r"cannot be determined|unable to determine|not enough information)\b",
    re.IGNORECASE,
)
# Keywords that signal a claim generalizes beyond its evidence scope.
# If the claim uses universal/cumulative language but the evidence is
# restricted (e.g. "on Dataset X", "in patients with condition Y"), this
# flag is raised so the reviewer can surface the mismatch.
CLAIM_GENERALIZERS = re.compile(
    r"\b(?:always|consistently|every|all |any |each )\b",
    re.IGNORECASE,
)
EVIDENCE_LIMITERS = re.compile(
    r"\b(?:on |in |using |with |under |within |limited to )\b",
    re.IGNORECASE,
)


def classify_direction(claim: str, quote: str, conditions: dict | None = None) -> str:
    """Classify a passage conservatively using lexical evidence only."""
    claim_terms = set(re.findall(r"[a-z0-9]{3,}", claim.lower()))
    quote_terms = set(re.findall(r"[a-z0-9]{3,}", quote.lower()))
    overlap = len(claim_terms & quote_terms)
    if overlap < 2:
        return "neutral"
    if _ABSENCE.search(quote):
        return "neutral"
    status = str((conditions or {}).get("reference_status", "")).lower()
    if "not_reported" in status or "no_comparable" in status:
        return "neutral"
    if _NEGATION.search(quote) and not _NEGATION.search(claim):
        return "contradicting"
    return "supporting"


def to_passage_evidence(
    claim: str,
    retrieved: list[RetrievedPassage],
) -> list[PassageEvidence]:
    """Convert retrieval results into stable, serializable evidence records."""
    evidence: list[PassageEvidence] = []
    for item in retrieved:
        chunk = item.chunk
        direction = classify_direction(claim, chunk.text, chunk.metadata)
        conditions = dict(chunk.metadata)
        # A retrieved chunk is not proof that the external citation source
        # contains the same text. Only an explicit source-fetch step may set
        # this flag to true.
        conditions["quote_verified"] = bool(conditions.get("source_text_verified", False))
        evidence.append(PassageEvidence(
            evidence_id=f"{chunk.chunk_id}:evidence",
            source_id=chunk.document_id or "document",
            source_title=chunk.document_id or "document",
            quote=chunk.text,
            direction=direction,
            score=item.score,
            chunk_id=chunk.chunk_id,
            page_start=chunk.page_start,
            page_end=chunk.page_end,
            char_start=chunk.char_start,
            char_end=chunk.char_end,
            source_url=str(conditions.get("source_url", "")),
            source_verification=str(conditions.get("source_verification", "not_checked")),
            quote_verification=(
                "verified" if conditions.get("source_text_verified", False)
                else "not_checked"
            ),
            entailment_verification="not_checked",
            conditions=conditions,
        ))
    return evidence


def review_evidence(
    evidence: list[PassageEvidence],
    claim: str = "",
    min_score: float = 0.35,
) -> list[str]:
    """Return conservative reviewer flags for a verification's evidence."""
    flags: list[str] = []
    directions = {item.direction for item in evidence}
    if not evidence:
        flags.append("missing_evidence")
    if {"supporting", "contradicting"}.issubset(directions):
        flags.append("conflicting_evidence")
    if evidence and max(item.score for item in evidence) < min_score:
        flags.append("weak_evidence")
    if claim:
        # Existing: numeric claim numbers disjoint from evidence numbers.
        claim_numbers = set(re.findall(r"\d+(?:\.\d+)?", claim))
        evidence_numbers = set(re.findall(r"\d+(?:\.\d+)?", " ".join(item.quote for item in evidence)))
        if claim_numbers and evidence_numbers and claim_numbers.isdisjoint(evidence_numbers):
            flags.append("condition_mismatch")
        # New: detect when the claim universalizes but the evidence is
        # explicitly restricted (e.g. claim "always outperforms", evidence
        # "on Dataset X").  This catches condition mismatches that the
        # pure-number check misses.
        claim_has_generalizer = bool(CLAIM_GENERALIZERS.search(claim))
        claim_has_limiter = bool(EVIDENCE_LIMITERS.search(claim))
        evidence_has_limiter = bool(EVIDENCE_LIMITERS.search(" ".join(item.quote for item in evidence)))
        if claim_has_generalizer and evidence_has_limiter and not claim_has_limiter:
            # Only flag if the claim numbers check didn't already catch it;
            # the numeric check is a stronger signal.
            if "condition_mismatch" not in flags:
                flags.append("condition_mismatch")
    if any(not item.source_id or not item.quote.strip() for item in evidence):
        flags.append("citation_integrity")
    if any(item.char_start is not None and item.char_end is not None and item.char_end < item.char_start for item in evidence):
        flags.append("invalid_location")
    return flags
