import fitz

from src.literature.fetcher import Paper
from src.literature.fulltext import FullTextFetcher


def _pdf_bytes(text="The treatment reduces mortality in the study population.", title="Paper"):
    document = fitz.open()
    document.set_metadata({"title": title})
    page = document.new_page()
    page.insert_text((72, 72), text)
    data = document.tobytes()
    document.close()
    return data


class FakeResponse:
    def __init__(self, content, status_code=200, content_type="application/pdf"):
        self.content = content
        self.status_code = status_code
        self.headers = {"content-type": content_type}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


def _paper(url="https://example.org/paper.pdf"):
    return Paper("paper", "Paper", "Abstract", [], 2024, 1, "openAlex", "https://doi.org/example", url, "full_text")


def test_fetcher_extracts_public_pdf_passages_with_location():
    fetcher = FullTextFetcher(request_fn=lambda *args, **kwargs: FakeResponse(_pdf_bytes()))

    result = fetcher.fetch(_paper())

    assert result.status == "full_text"
    assert result.passages
    assert result.passages[0].document_id == "paper"
    assert result.passages[0].page_start == 1


def test_fetcher_reports_missing_url_without_network_call():
    fetcher = FullTextFetcher(request_fn=lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError()))

    result = fetcher.fetch(_paper(url=""))

    assert result.status == "metadata_only"
    assert result.passages == []


def test_fetcher_reports_unsupported_format_and_malformed_pdf():
    html = FullTextFetcher(request_fn=lambda *args, **kwargs: FakeResponse(b"<html />", content_type="text/html"))
    malformed = FullTextFetcher(request_fn=lambda *args, **kwargs: FakeResponse(b"not a pdf"))

    assert html.fetch(_paper(url="https://example.org/paper.html")).status == "unsupported_format"
    assert malformed.fetch(_paper()).status == "extraction_failed"


def test_fetcher_reports_http_failure_without_raising():
    fetcher = FullTextFetcher(request_fn=lambda *args, **kwargs: FakeResponse(b"", status_code=404))

    result = fetcher.fetch(_paper())

    assert result.status == "source_unavailable"
    assert result.passages == []


def test_fetcher_rejects_pdf_with_wrong_paper_identity():
    fetcher = FullTextFetcher(
        request_fn=lambda *args, **kwargs: FakeResponse(_pdf_bytes(title="Different paper"))
    )

    result = fetcher.fetch(_paper())

    assert result.status == "source_mismatch"
    assert result.passages == []


def test_fetcher_rejects_private_url_before_request():
    fetcher = FullTextFetcher(
        request_fn=lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("network called"))
    )

    result = fetcher.fetch(_paper(url="http://127.0.0.1/paper.pdf"))

    assert result.status == "source_unavailable"
    assert result.reason == "Private or local URL"


def test_fetcher_enforces_size_limit_while_streaming():
    class StreamingResponse:
        status_code = 200
        headers = {"content-type": "application/pdf"}

        def raise_for_status(self):
            return None

        def iter_content(self, chunk_size=65536):
            yield b"x" * (FullTextFetcher.MAX_BYTES + 1)

    fetcher = FullTextFetcher(request_fn=lambda *args, **kwargs: StreamingResponse())

    result = fetcher.fetch(_paper())

    assert result.status == "extraction_failed"
    assert result.reason == "Response exceeds size limit"
