"""Canonical academic-source identity matching for retrieval evaluation."""

from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from evals.schema import EvalClaim

_DOI = re.compile(r"10\.\d{4,9}/\S+", re.IGNORECASE)


def _clean_url(url: str) -> str:
    parsed = urlparse(url.strip())
    query = urlencode([(k, v) for k, v in parse_qsl(parsed.query) if not k.lower().startswith("utm_")])
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path.rstrip("/"), "", query, ""))


def canonical_source_keys(source_id: str = "", url: str = "", title: str = "") -> set[str]:
    keys: set[str] = set()
    for value in (source_id, url):
        match = _DOI.search(value or "")
        if match:
            keys.add(f"doi:{match.group(0).rstrip('.,;)').lower()}")
    for value in (source_id, url):
        normalized = _clean_url(value) if value and "://" in value else value.strip().lower()
        if not normalized:
            continue
        if "openalex.org/" in normalized:
            keys.add("openalex:" + normalized.rsplit("/", 1)[-1])
        if "arxiv.org/" in normalized:
            keys.add("arxiv:" + normalized.rsplit("/", 1)[-1].removesuffix(".pdf"))
        if "semanticscholar.org/paper/" in normalized:
            keys.add("s2:" + normalized.rstrip("/").rsplit("/", 1)[-1])
        if "://" in normalized:
            keys.add("url:" + normalized)
    normalized_title = " ".join(re.findall(r"[a-z0-9]+", title.lower()))
    if normalized_title:
        keys.add(f"title:{normalized_title}")
    return keys


def match_gold_sources(claim: EvalClaim, papers: list) -> dict[str, list[str]]:
    matches: dict[str, list[str]] = {}
    for evidence in claim.gold_evidence:
        gold_keys = canonical_source_keys(evidence.source_id, evidence.url, evidence.source_title)
        matches[evidence.source_id] = [
            str(getattr(paper, "paper_id", ""))
            for paper in papers
            if gold_keys & canonical_source_keys(
                str(getattr(paper, "paper_id", "")),
                str(getattr(paper, "url", "")),
                str(getattr(paper, "title", "")),
            )
        ]
    return matches
