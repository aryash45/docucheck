from src.literature.fetcher import OpenAlexFetcher


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_openalex_normalizes_public_full_text_candidate(monkeypatch):
    payload = {
        "results": [{
            "id": "https://openalex.org/W123",
            "title": "A public paper",
            "abstract_inverted_index": {"Evidence": [0], "matters": [1]},
            "authorships": [],
            "publication_year": 2024,
            "cited_by_count": 3,
            "doi": "https://doi.org/10.1234/example",
            "best_oa_location": {
                "pdf_url": "https://example.org/paper.pdf",
                "landing_page_url": "https://example.org/paper",
            },
        }],
    }
    monkeypatch.setattr("src.literature.fetcher.requests.get", lambda *args, **kwargs: FakeResponse(payload))

    paper = OpenAlexFetcher().search("evidence", limit=1)[0]

    assert paper.full_text_url == "https://example.org/paper.pdf"
    assert paper.full_text_status == "full_text"


def test_openalex_marks_work_without_public_full_text_as_metadata_only(monkeypatch):
    payload = {
        "results": [{
            "id": "https://openalex.org/W456",
            "title": "Metadata-only paper",
            "abstract_inverted_index": {"Abstract": [0]},
            "authorships": [],
            "publication_year": 2024,
            "cited_by_count": 0,
            "doi": "https://doi.org/10.1234/metadata",
            "best_oa_location": None,
        }],
    }
    monkeypatch.setattr("src.literature.fetcher.requests.get", lambda *args, **kwargs: FakeResponse(payload))

    paper = OpenAlexFetcher().search("metadata", limit=1)[0]

    assert paper.full_text_url == ""
    assert paper.full_text_status == "metadata_only"
