import pytest
import fitz

from src.citations.resolver import CitationResolver

pytestmark = pytest.mark.local


class FakeResponse:
    def __init__(self, status_code, url):
        self.status_code = status_code
        self.url = url


def test_resolver_records_redirected_success():
    def request(url, **kwargs):
        assert kwargs["allow_redirects"] is True
        return FakeResponse(200, "https://example.test/final")

    status = CitationResolver(request_fn=request).resolve(
        "paper_1", "https://example.test/start"
    )

    assert status.status == "resolved"
    assert status.http_status == 200
    assert status.final_url.endswith("final")


def test_resolver_handles_invalid_and_missing_urls():
    resolver = CitationResolver(request_fn=lambda *_args, **_kwargs: None)
    assert resolver.resolve("missing", "").status == "not_checked"
    assert resolver.resolve("bad", "ftp://example.test/paper").status == "invalid"


def test_resolver_converts_http_failure_to_status():
    status = CitationResolver(
        request_fn=lambda *_args, **_kwargs: FakeResponse(404, "https://example.test/nope")
    ).resolve("paper_1", "https://example.test/nope")
    assert status.status == "unresolved"
    assert status.http_status == 404


def test_resolver_verifies_quote():
    class Response:
        status_code = 200
        url = "https://example.test/paper"
        text = "The exact evidence passage appears here."

        def raise_for_status(self):
            return None

    response = Response()
    resolver = CitationResolver(
        request_fn=lambda *_args, **_kwargs: response,
        get_fn=lambda *_args, **_kwargs: response,
    )
    status = resolver.verify_quote(
        "paper", "https://example.test/paper", "exact evidence passage",
    )
    assert status.status == "resolved"
    assert status.quote_verified is True


def test_resolver_verifies_quote_inside_pdf_bytes():
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "The exact PDF evidence passage appears here.")
    pdf_bytes = document.tobytes()
    document.close()

    class PdfResponse:
        status_code = 200
        url = "https://example.test/paper.pdf"
        headers = {"content-type": "application/pdf"}
        content = pdf_bytes

        def raise_for_status(self):
            return None

    response = PdfResponse()
    resolver = CitationResolver(
        request_fn=lambda *_args, **_kwargs: response,
        get_fn=lambda *_args, **_kwargs: response,
    )

    status = resolver.verify_quote(
        "paper", response.url, "exact PDF evidence passage appears here",
    )

    assert status.status == "resolved"
    assert status.quote_verified is True
