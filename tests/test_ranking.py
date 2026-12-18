from evals.ranking import rank_papers
from src.literature.fetcher import Paper


def _paper(paper_id: str, title: str, abstract: str, citations: int) -> Paper:
    return Paper(
        paper_id=paper_id,
        title=title,
        abstract=abstract,
        authors=[],
        year=2024,
        citation_count=citations,
        source="openAlex",
        url=f"https://example.org/{paper_id}",
    )


def test_rank_papers_prioritizes_claim_relevance_over_citations():
    papers = [
        _paper("relevant", "Transformer attention mechanisms", "Attention layers improve sequence modeling.", 5),
        _paper("popular", "A survey of language models", "A broad overview of modern language models.", 10000),
        _paper("other", "Convolutional image networks", "Vision architectures for image recognition.", 500),
    ]

    ranked = rank_papers("transformer attention mechanisms", papers, top_k=2)

    assert [paper.paper_id for paper in ranked] == ["relevant", "popular"]


def test_rank_papers_is_deterministic_for_ties():
    papers = [
        _paper("first", "Unrelated paper one", "", 0),
        _paper("second", "Unrelated paper two", "", 0),
    ]

    assert [paper.paper_id for paper in rank_papers("missing terms", papers, top_k=2)] == [
        "first", "second"
    ]
