"""Conservative citation proposals from verified claim evidence."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from src.tree.state import CitationStatus, ClaimVerification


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
        author_text = ", ".join(self.authors or []) or self.source_title
        year_text = str(self.year) if self.year else "n.d."
        return f"{author_text} ({year_text}). {self.source_title}. {self.url}".strip()

    def to_dict(self) -> dict:
        return asdict(self)


def generate_citation_proposals(
    verifications: list[ClaimVerification],
    papers: list,
    style: str = "apa",
) -> list[CitationProposal]:
    """Create citations only from supported, review-free evidence records."""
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

