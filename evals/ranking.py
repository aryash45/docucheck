"""Deterministic paper-candidate ranking for evaluation experiments."""

from __future__ import annotations

import math
import re
from collections import Counter

from src.literature.fetcher import Paper

_TOKEN = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def _cosine(left: Counter, right: Counter) -> float:
    denominator = math.sqrt(sum(value * value for value in left.values())) * math.sqrt(
        sum(value * value for value in right.values())
    )
    if not denominator:
        return 0.0
    return sum(left[token] * right.get(token, 0.0) for token in left) / denominator


def _title_tokens(paper: Paper) -> set[str]:
    return set(_tokens(paper.title))


def _novelty(paper: Paper, selected: list[Paper]) -> float:
    if not selected:
        return 1.0
    title = _title_tokens(paper)
    similarities = []
    for other in selected:
        other_title = _title_tokens(other)
        union = title | other_title
        similarities.append(len(title & other_title) / len(union) if union else 0.0)
    duplicate_penalty = max(similarities, default=0.0)
    source_bonus = 1.0 if all(paper.source != other.source for other in selected) else 0.0
    return 0.5 * source_bonus + 0.5 * (1.0 - duplicate_penalty)


def rank_papers(query: str, papers: list[Paper], top_k: int = 5) -> list[Paper]:
    """Rank candidates with TF-IDF-style relevance, citations, and novelty."""
    if not papers:
        return []

    query_tokens = _tokens(query)
    documents = [_tokens(f"{paper.title} {paper.title} {paper.abstract}") for paper in papers]
    query_counts = Counter(query_tokens)
    document_counts = [Counter(document) for document in documents]
    document_frequency = Counter(token for counts in document_counts for token in counts)

    def weights(counts: Counter) -> Counter:
        return Counter({
            token: (1.0 + math.log(count))
            * math.log((len(documents) + 1) / (document_frequency[token] + 1))
            for token, count in counts.items()
            if token in query_counts
        })

    query_vector = weights(query_counts)
    document_vectors = [weights(counts) for counts in document_counts]
    max_citations = max((math.log1p(max(paper.citation_count, 0)) for paper in papers), default=0.0)
    remaining = list(range(len(papers)))
    selected: list[int] = []

    while remaining and len(selected) < top_k:
        best_index = max(
            remaining,
            key=lambda index: (
                0.8 * _cosine(query_vector, document_vectors[index])
                + 0.1 * (math.log1p(max(papers[index].citation_count, 0)) / max_citations
                          if max_citations else 0.0)
                + 0.1 * _novelty(papers[index], [papers[item] for item in selected]),
                -index,
            ),
        )
        selected.append(best_index)
        remaining.remove(best_index)

    return [papers[index] for index in selected]
