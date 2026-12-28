import fitz

from src.tree.evidence import classify_direction, review_evidence
from src.tree.state import PassageEvidence
from src.ingestion.chunker import TextChunk
from src.literature.fetcher import Paper
from src.tree.nodes import _verify_claim, fact_checker_node
from src.tree.state import Claim, CitationStatus, ClaimVerification, ResearchState
from src.citations.generator import generate_citation_proposals
from src.citations.resolver import CitationStatus as ResolverStatus
from src.citations.resolver import CitationResolver
from src.literature.fulltext import FullTextFetcher


def _evidence(direction: str, score: float = 0.8, quote: str = "Exact passage") -> PassageEvidence:
    return PassageEvidence(
        evidence_id=f"ev_{direction}", source_id="paper", source_title="Paper",
        quote=quote, direction=direction, score=score,
    )


def test_review_flags_conflict_and_missing_evidence():
    assert "missing_evidence" in review_evidence([])
    flags = review_evidence([_evidence("supporting"), _evidence("contradicting")])
    assert "conflicting_evidence" in flags


def test_review_flags_weak_and_invalid_citations():
    item = _evidence("supporting", score=0.1)
    item.source_id = ""
    item.quote = ""
    item.char_start, item.char_end = 10, 2
    flags = review_evidence([item])
    assert {"weak_evidence", "citation_integrity", "invalid_location"}.issubset(flags)


def test_review_flags_numeric_condition_mismatch():
    flags = review_evidence([_evidence("supporting", quote="Capacity was 180 mAh/g at 0.5C.")], claim="capacity reaches 210 mAh/g at 1C")
    assert "condition_mismatch" in flags


def test_review_flags_universal_claim_with_limited_evidence():
    flags = review_evidence(
        [_evidence("supporting", quote="On Dataset X, the model outperformed the baseline.")],
        claim="The model always outperforms the baseline",
    )
    assert "condition_mismatch" in flags


def test_review_does_not_flag_matching_claim_and_evidence_scope():
    flags = review_evidence(
        [_evidence("supporting", quote="Every patient in the study improved.")],
        claim="Every patient in the study improved",
    )
    assert "condition_mismatch" not in flags


def test_absence_language_is_not_mistaken_for_refutation():
    assert classify_direction(
        "The treatment reduces mortality",
        "The paper reports no comparable evidence for whether the treatment reduces mortality.",
    ) == "neutral"


def test_structured_missing_measurement_is_neutral():
    assert classify_direction(
        "The treatment reduces mortality",
        "The paper reports a result.",
        {"reference_status": "capacity: not_reported"},
    ) == "neutral"


def test_neutral_passage_forces_abstention(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    paper = Paper("paper", "Paper", "No comparable evidence is reported.", [], 2026, 0, "test", "")
    state = ResearchState(
        papers=[paper],
        claims=[Claim("claim", "eval", "The treatment reduces mortality", ["Paper"])],
        passages=[TextChunk("paper:chunk_0", "No comparable evidence is reported for whether the treatment reduces mortality.", 0, 1, document_id="paper")],
    )
    fact_checker_node(state)
    assert state.verifications[0].verdict == "UNVERIFIABLE"


def test_unverified_entailment_cannot_become_supported(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    paper = Paper("paper", "Paper", "The treatment reduces mortality.", [], 2026, 0, "test", "")
    state = ResearchState(
        papers=[paper],
        claims=[Claim("claim", "eval", "The treatment reduces mortality", ["Paper"])],
        passages=[TextChunk("paper:chunk_0", "The treatment reduces mortality.", 0, 1, document_id="paper")],
    )
    fact_checker_node(state)
    assert state.verifications[0].verdict == "UNVERIFIABLE"
    assert "entailment_unverified" in state.verifications[0].review_flags


def test_llm_verdict_does_not_mark_all_matching_passages_as_entailing(monkeypatch):
    monkeypatch.setattr(
        "src.tree.nodes._call_gemini",
        lambda prompt, max_tokens: '{"verdict":"SUPPORTED","confidence":0.9,"rationale":"The claim is supported."}',
    )
    claim = Claim("claim", "eval", "The treatment reduces mortality", ["Paper"])
    passages = [
        TextChunk(
            "paper:chunk_0", "The treatment reduces mortality in the study cohort.",
            0, 1, document_id="paper",
        ),
        TextChunk(
            "paper:chunk_1", "The treatment reduces mortality but the mechanism is unclear.",
            1, 2, document_id="paper",
        ),
    ]

    verification = _verify_claim(claim, [], "mortality", passages)

    assert verification.verdict == "SUPPORTED"
    assert verification.evidence
    assert all(
        item.conditions.get("entailment_verified") is not True
        for item in verification.evidence
    )


def test_citation_contract_blocks_claim_without_evidence():
    verification = ClaimVerification(
        claim_id="claim",
        supported=True,
        confidence=0.9,
        supporting_sources=["Paper"],
        contradicting_sources=[],
        verdict="SUPPORTED",
    )

    assert verification.citation_status == CitationStatus.NEEDS_REVIEW
    assert verification.citation_eligible is False


def test_citation_contract_allows_only_clean_supported_evidence():
    verification = ClaimVerification(
        claim_id="claim",
        supported=True,
        confidence=0.9,
        supporting_sources=["Paper"],
        contradicting_sources=[],
        verdict="SUPPORTED",
        evidence=[_evidence("supporting")],
    )

    assert verification.citation_eligible is True
    assert verification.citation_status == CitationStatus.NEEDS_REVIEW


def test_output_exposes_citation_contract():
    state = ResearchState(
        claims=[Claim("claim", "eval", "The treatment works", ["Paper"])],
        verifications=[ClaimVerification(
            claim_id="claim",
            supported=False,
            confidence=0.2,
            supporting_sources=[],
            contradicting_sources=[],
            verdict="UNVERIFIABLE",
        )],
    )

    output = state.to_output_dict()
    result = output["verifications"][0]
    assert result["citation_status"] == CitationStatus.NEEDS_REVIEW
    assert result["citation_eligible"] is False


def test_citation_generator_blocks_unsupported_claim():
    verification = ClaimVerification(
        claim_id="claim",
        supported=False,
        confidence=0.2,
        supporting_sources=[],
        contradicting_sources=[],
        verdict="UNVERIFIABLE",
    )

    proposal = generate_citation_proposals([verification], [])[0]
    assert proposal.status == CitationStatus.NEEDS_REVIEW
    assert proposal.citation_text == ""


def test_citation_generator_requires_independent_quote_check():
    evidence = _evidence("supporting")
    evidence.source_url = "https://example.org/paper"
    evidence.chunk_id = "paper:chunk_0"
    verification = ClaimVerification(
        claim_id="claim",
        supported=True,
        confidence=0.9,
        supporting_sources=["Paper"],
        contradicting_sources=[],
        verdict="SUPPORTED",
        evidence=[evidence],
    )
    paper = Paper("paper", "Paper", "", ["Ada Lovelace"], 2024, 0, "test", "https://example.org/paper")

    proposal = generate_citation_proposals(
        [verification], [paper], citation_statuses={"paper": "resolved"},
    )[0]
    assert proposal.status == CitationStatus.NEEDS_REVIEW
    assert "exact source-text quote match" in proposal.reason


def test_citation_generator_creates_apa_proposal_from_clean_evidence():
    evidence = _evidence("supporting")
    evidence.source_url = "https://example.org/paper"
    evidence.chunk_id = "paper:chunk_0"
    evidence.conditions["quote_verified"] = True
    verification = ClaimVerification(
        claim_id="claim",
        supported=True,
        confidence=0.9,
        supporting_sources=["Paper"],
        contradicting_sources=[],
        verdict="SUPPORTED",
        evidence=[evidence],
    )
    paper = Paper("paper", "Paper", "", ["Ada Lovelace"], 2024, 0, "test", "https://example.org/paper")

    proposal = generate_citation_proposals(
        [verification], [paper], citation_statuses={"paper": "resolved"},
    )[0]
    assert proposal.status == CitationStatus.VERIFIED
    assert proposal.citation_text == "(Lovelace, 2024)"
    assert proposal.quote == "Exact passage"
    assert verification.citation_status == CitationStatus.VERIFIED
    assert "Paper" in proposal.bibliography_entry
    assert "Lovelace, A." in proposal.bibliography_entry


def test_fact_checker_exposes_citation_proposals(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    paper = Paper("paper", "Paper", "No comparable evidence is reported.", [], 2026, 0, "test", "https://example.org/paper")
    state = ResearchState(
        papers=[paper],
        claims=[Claim("claim", "eval", "The treatment reduces mortality", ["Paper"])],
        passages=[TextChunk("paper:chunk_0", "No comparable evidence is reported for whether the treatment reduces mortality.", 0, 1, document_id="paper")],
    )

    fact_checker_node(state)
    assert len(state.citation_proposals) == 1
    assert state.citation_proposals[0].status == CitationStatus.NEEDS_REVIEW


def test_failed_quote_verification_abstains_from_supported_verdict(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    class FailedResolver:
        def verify_quote(self, source_id, url, quote):
            return ResolverStatus(
                source_id=source_id,
                url=url,
                status="unresolved",
                reason="Quote not found in source response",
                quote_verified=False,
            )

    monkeypatch.setattr("src.tree.nodes.CitationResolver", FailedResolver)
    paper = Paper(
        "paper", "Paper", "The treatment reduces mortality.", [], 2026, 0,
        "test", "https://example.org/paper",
    )
    state = ResearchState(
        papers=[paper],
        claims=[Claim("claim", "eval", "The treatment reduces mortality", ["Paper"])],
        passages=[TextChunk(
            "paper:chunk_0", "The treatment reduces mortality.", 0, 1,
            document_id="paper", metadata={"source_text_verified": False},
        )],
        resolve_citations=True,
    )

    fact_checker_node(state)

    verification = state.verifications[0]
    # An unverified source quote cannot support a claim.
    assert verification.verdict == "UNVERIFIABLE"
    assert verification.supported is False
    assert "quote_unverified" in verification.review_flags
    assert verification.confidence == 0.35
    assert state.citation_proposals[0].status == CitationStatus.NEEDS_REVIEW


def test_failed_quote_verification_abstains_from_refuted_verdict(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    class FailedResolver:
        def verify_quote(self, source_id, url, quote):
            return ResolverStatus(
                source_id=source_id,
                url=url,
                status="unresolved",
                reason="Quote not found in source response",
                quote_verified=False,
            )

    monkeypatch.setattr("src.tree.nodes.CitationResolver", FailedResolver)
    paper = Paper(
        "paper", "Paper",
        "However, the treatment does not reduce mortality.", [], 2026, 0,
        "test", "https://example.org/paper",
    )
    state = ResearchState(
        papers=[paper],
        claims=[Claim("claim", "eval", "The treatment reduces mortality", ["Paper"])],
        passages=[TextChunk(
            "paper:chunk_0", "However, the treatment does not reduce mortality.", 0, 1,
            document_id="paper", metadata={"source_text_verified": False},
        )],
        resolve_citations=True,
    )

    fact_checker_node(state)

    verification = state.verifications[0]
    # Ranking can surface a negation-heavy passage; an unverified contradiction
    # cannot produce a confident REFUTED verdict.
    assert verification.verdict == "UNVERIFIABLE"
    assert verification.supported is False
    assert "quote_unverified" in verification.review_flags
    assert verification.confidence == 0.35


def test_verified_quote_does_not_prove_entailment(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    class VerifiedResolver:
        def verify_quote(self, source_id, url, quote):
            return ResolverStatus(
                source_id=source_id,
                url=url,
                status="resolved",
                quote_verified=True,
            )

    monkeypatch.setattr("src.tree.nodes.CitationResolver", VerifiedResolver)
    paper = Paper(
        "paper", "Paper", "The treatment reduces mortality.", ["Ada Lovelace"],
        2026, 0, "test", "https://example.org/paper",
    )
    state = ResearchState(
        papers=[paper],
        claims=[Claim("claim", "eval", "The treatment reduces mortality", ["Paper"])],
        passages=[TextChunk(
            "paper:chunk_0", "The treatment reduces mortality.", 0, 1,
            document_id="paper",
        )],
        resolve_citations=True,
    )

    fact_checker_node(state)

    verification = state.verifications[0]
    # A verified quote does not automatically prove entailment.
    assert verification.verdict == "UNVERIFIABLE"
    assert verification.supported is False
    assert verification.evidence[0].conditions["quote_verified"] is True
    assert verification.evidence[0].conditions["entailment_verified"] is False
    assert verification.evidence[0].conditions["source_verification"] == "verified"
    assert verification.evidence[0].conditions["quote_verification"] == "verified"
    assert verification.evidence[0].conditions["entailment_verification"] == "unverified"
    assert "entailment_unverified" in verification.review_flags
    # Citation eligibility requires no review flags (entailment unverified brings it down).
    assert state.citation_proposals[0].status == CitationStatus.NEEDS_REVIEW


def test_pdf_full_text_quote_reaches_fact_checker_without_false_quote_failure(monkeypatch):
    document = fitz.open()
    document.set_metadata({"title": "Paper"})
    page = document.new_page()
    page.insert_text((72, 72), "The treatment reduces mortality in the study population.")
    pdf_bytes = document.tobytes()
    document.close()

    class Response:
        status_code = 200
        url = "https://example.org/paper.pdf"
        headers = {"content-type": "application/pdf"}
        content = pdf_bytes

        def raise_for_status(self):
            return None

    response = Response()
    monkeypatch.setattr(
        "src.tree.nodes.CitationResolver",
        lambda: CitationResolver(
            request_fn=lambda *_args, **_kwargs: response,
            get_fn=lambda *_args, **_kwargs: response,
        ),
    )
    paper = Paper(
        "paper", "Paper", "", [], 2024, 1, "openAlex",
        "https://doi.org/example", response.url, "full_text",
    )
    passages = FullTextFetcher(
        request_fn=lambda *_args, **_kwargs: response,
    ).fetch(paper).passages
    state = ResearchState(
        papers=[paper],
        claims=[Claim("claim", "eval", "The treatment reduces mortality", ["Paper"])],
        passages=passages,
        resolve_citations=True,
    )

    fact_checker_node(state)

    evidence = state.verifications[0].evidence[0]
    assert evidence.quote_verification == "verified"
    assert "quote_unverified" not in state.verifications[0].review_flags
