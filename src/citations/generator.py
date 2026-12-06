"""Conservative citation proposals from verified claim evidence."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from src.tree.state import CitationStatus, ClaimVerification


def _apa_author(author: str) -> str:
    parts = author.split()
    if len(parts) < 2:
        return author
    return f"{parts[-1]}, " + " ".join(f"{part[0]}." for part in parts[:-1])


def _format_apa(authors: list[str], title: str, year: int | None, url: str) -> str:
    formatted_authors = [_apa_author(author) for author in authors if author.strip()]
    if not formatted_authors:
        author_text = title
    elif len(formatted_authors) == 1:
        author_text = formatted_authors[0]
    elif len(formatted_authors) <= 20:
        author_text = ", ".join(formatted_authors[:-1]) + ", & " + formatted_authors[-1]
    else:
        author_text = ", ".join(formatted_authors[:19]) + ", ... " + formatted_authors[-1]
    return f"{author_text} ({year or 'n.d.'}). {title}. {url}".strip()


@dataclass
class CitationProposal:
    claim_id: str
    source_id: str = ""
    source_title: str = ""
    authors: list[str] | None = None
    year: int | None = None
    doi: str = ""
    url: str = ""
    quote: str = ""
    page_start: int | None = None
    page_end: int | None = None
    char_start: int | None = None
    char_end: int | None = None
    citation_text: str = ""
    style: str = "apa"
    status: str = CitationStatus.NEEDS_REVIEW
    reason: str = ""

    @property
    def bibliography_entry(self) -> str:
        if self.status != CitationStatus.VERIFIED:
            return ""
        if self.style.lower() != "apa":
            return ""
        return _format_apa(self.authors or [], self.source_title, self.year, self.url)

    def to_dict(self) -> dict:
        return asdict(self)


def generate_citation_proposals(
    verifications: list[ClaimVerification],
    papers: list,
    citation_statuses: dict[str, object] | None = None,
    style: str = "apa",
) -> list[CitationProposal]:
    """Create citations only from supported, review-free evidence records."""
    if style.lower() != "apa":
        raise ValueError("Only APA citation formatting is implemented")
    paper_by_id = {str(getattr(p, "paper_id", "")): p for p in papers}
    proposals: list[CitationProposal] = []

    for verification in verifications:
        evidence = next(
            (item for item in verification.evidence if item.direction == "supporting"),
            None,
        )
        if not verification.citation_eligible or evidence is None:
            proposal = CitationProposal(
                claim_id=verification.claim_id,
                style=style,
                status=CitationStatus.NEEDS_REVIEW,
                reason="Claim lacks clean, supporting evidence.",
            )
            verification.citation_status = proposal.status
            proposals.append(proposal)
            continue

        paper = paper_by_id.get(evidence.source_id)
        status_record = (citation_statuses or {}).get(evidence.source_id, "not_checked")
        resolved_status = getattr(status_record, "status", status_record)
        quote_verified = bool(
            evidence.conditions.get("quote_verified", False)
            or getattr(status_record, "quote_verified", False)
        )
        source_title = evidence.source_title or str(getattr(paper, "title", ""))
        authors = list(getattr(paper, "authors", []) or []) if paper else []
        year = getattr(paper, "year", None) if paper else None
        url = evidence.source_url or str(getattr(paper, "url", "") or "") if paper else evidence.source_url

        missing = []
        if not source_title:
            missing.append("source title")
        if not url:
            missing.append("source URL")
        if not evidence.quote.strip():
            missing.append("evidence quote")
        if resolved_status != "resolved":
            missing.append("resolved source URL")
        if not quote_verified:
            missing.append("exact source-text quote match")
        if evidence.page_start is None and evidence.char_start is None and not evidence.chunk_id:
            missing.append("evidence location")

        if missing:
            proposal = CitationProposal(
                claim_id=verification.claim_id,
                source_id=evidence.source_id,
                source_title=source_title,
                quote=evidence.quote,
                style=style,
                status=CitationStatus.NEEDS_REVIEW,
                reason="Missing " + ", ".join(missing) + ".",
            )
            verification.citation_status = proposal.status
            proposals.append(proposal)
            continue

        author_text = authors[0].split()[-1] if authors else source_title
        if len(authors) > 1:
            author_text += " et al."
        citation_text = f"({author_text}, {year})" if year else f"({author_text}, n.d.)"
        proposal = CitationProposal(
            claim_id=verification.claim_id,
            source_id=evidence.source_id,
            source_title=source_title,
            authors=authors,
            year=year,
            doi=str(getattr(paper, "doi", "") or "") if paper else "",
            url=url,
            quote=evidence.quote,
            page_start=evidence.page_start,
            page_end=evidence.page_end,
            char_start=evidence.char_start,
            char_end=evidence.char_end,
            citation_text=citation_text,
            style=style,
            status=CitationStatus.VERIFIED,
        )
        verification.citation_status = proposal.status
        proposals.append(proposal)

    return proposals

