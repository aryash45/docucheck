"""Small, dependency-free passage retriever used by Mode 3.

This is deliberately lexical for Phase 2: it is deterministic, inspectable, and
gives the eval harness a retrieval baseline before embeddings are introduced.
"""

from __future__ import annotations

import re
import os
import logging
from dataclasses import dataclass

from src.ingestion.chunker import TextChunk

logger = logging.getLogger(__name__)

_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{1,}")
_STOPWORDS = {
    "about", "after", "again", "also", "been", "being", "between", "from",
    "have", "into", "more", "only", "over", "that", "their", "there",
    "these", "they", "this", "those", "through", "using", "with", "would",
}


def _terms(text: str) -> set[str]:
    return {
        token.lower()
        for token in _TOKEN.findall(text)
        if token.lower() not in _STOPWORDS
    }


@dataclass(frozen=True)
class RetrievedPassage:
    chunk: TextChunk
    score: float
    matched_terms: tuple[str, ...]


class PassageRetriever:
    """Rank chunks by normalized lexical overlap with a claim."""

    def retrieve(
        self,
        claim: str,
        passages: list[TextChunk],
        top_k: int = 5,
    ) -> list[RetrievedPassage]:
        if top_k <= 0 or not passages:
            return []
        query_terms = _terms(claim)
        if not query_terms:
            return []

        scored: list[RetrievedPassage] = []
        for chunk in passages:
            passage_terms = _terms(chunk.text)
            matched = query_terms & passage_terms
            if not matched:
                continue
            overlap = len(matched) / len(query_terms)
            density = len(matched) / max(1, len(passage_terms))
            phrase_bonus = 0.15 if claim.lower().strip(" .?!") in chunk.text.lower() else 0.0
            score = min(1.0, (0.75 * overlap) + (0.25 * density) + phrase_bonus)
            scored.append(RetrievedPassage(
                chunk=chunk,
                score=round(score, 4),
                matched_terms=tuple(sorted(matched)),
            ))

        scored.sort(key=lambda item: (-item.score, item.chunk.chunk_id))
        return scored[:top_k]


class HybridPassageRetriever(PassageRetriever):
    """Combine lexical ranking with dense similarity when enabled."""

    def __init__(self, dense_enabled: bool | None = None):
        self.dense_enabled = (
            os.getenv("DOCUCHECK_ENABLE_DENSE_RETRIEVAL", "1") == "1"
            if dense_enabled is None else dense_enabled
        )
        self._embedder = None

    def retrieve(self, claim: str, passages: list[TextChunk], top_k: int = 5) -> list[RetrievedPassage]:
        lexical = super().retrieve(claim, passages, top_k=max(top_k * 2, 10))
        if not self.dense_enabled or not passages:
            return lexical[:top_k]
        try:
            from sentence_transformers import SentenceTransformer
            import numpy as np

            if self._embedder is None:
                self._embedder = SentenceTransformer("all-MiniLM-L6-v2")
            vectors = self._embedder.encode([claim] + [item.text for item in passages])
            query = vectors[0] / max(float(np.linalg.norm(vectors[0])), 1e-12)
            dense_scores = {}
            for index, chunk in enumerate(passages, start=1):
                vector = vectors[index] / max(float(np.linalg.norm(vectors[index])), 1e-12)
                dense_scores[chunk.chunk_id] = float(np.dot(query, vector))

            lexical_by_id = {item.chunk.chunk_id: item for item in lexical}
            merged: list[RetrievedPassage] = []
            for chunk in passages:
                lexical_score = lexical_by_id.get(chunk.chunk_id).score if chunk.chunk_id in lexical_by_id else 0.0
                dense_score = max(0.0, dense_scores.get(chunk.chunk_id, 0.0))
                if lexical_score or dense_score:
                    matched = lexical_by_id.get(chunk.chunk_id)
                    merged.append(RetrievedPassage(
                        chunk=chunk,
                        score=round((0.5 * lexical_score) + (0.5 * dense_score), 4),
                        matched_terms=matched.matched_terms if matched else (),
                    ))
            merged.sort(key=lambda item: (-item.score, item.chunk.chunk_id))
            return merged[:top_k]
        except Exception as exc:
            logger.warning("Dense retrieval unavailable; using lexical results: %s", exc)
            return lexical[:top_k]
