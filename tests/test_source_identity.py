from evals.identity import canonical_source_keys, match_gold_sources
from evals.schema import EvalClaim, GoldEvidence
from src.literature.fetcher import Paper


def test_canonical_source_keys_normalize_doi_and_title():
    keys = canonical_source_keys(
        source_id="10.1234/ABC",
        url="https://doi.org/10.1234/ABC?utm_source=test",
        title="Paper",
    )

    assert "doi:10.1234/abc" in keys
    assert "title:paper" in keys


def test_match_gold_source_by_arxiv_doi_and_title_fallback():
    claim = EvalClaim(
        id="c1", domain="x", document_id="d1", claim="claim", gold_label="supported",
        gold_evidence=[GoldEvidence(
            source_id="vaswani2017", source_title="Attention Is All You Need",
            url="https://arxiv.org/abs/1706.03762",
        )],
    )
    papers = [Paper(
        paper_id="W123", title="Attention Is All You Need", abstract="",
        authors=[], year=2017, citation_count=1, source="openAlex",
        url="https://doi.org/10.48550/arXiv.1706.03762",
    )]

    assert match_gold_sources(claim, papers) == {"vaswani2017": ["W123"]}
