"""Bounded retrieval of public PDF text for academic evidence."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable
from urllib.parse import urlparse

import fitz
import requests

from src.ingestion.chunker import TextChunk, TextChunker
from src.literature.fetcher import Paper


@dataclass
class FullTextResult:
    status: str
    source_url: str = ""
    content_type: str = ""
    passages: list[TextChunk] = field(default_factory=list)
    reason: str = ""


class FullTextFetcher:
    """Fetch and chunk bounded, public PDF sources without failing a run."""

    MAX_BYTES = 15 * 1024 * 1024
    MAX_PAGES = 100

    def __init__(
        self,
        request_fn: Callable[..., Any] | None = None,
        timeout_seconds: float = 15.0,
    ):
        self.request_fn = request_fn or requests.get
        self.timeout_seconds = timeout_seconds

    def fetch(self, paper: Paper) -> FullTextResult:
        url = str(getattr(paper, "full_text_url", "") or "")
        if not url:
            return FullTextResult(
                status="metadata_only",
                source_url=str(getattr(paper, "url", "") or ""),
                reason="No public full-text URL",
            )

        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            return FullTextResult(status="source_unavailable", source_url=url, reason="Invalid URL")

        try:
            response = self.request_fn(
                url,
                allow_redirects=True,
                timeout=self.timeout_seconds,
                headers={"User-Agent": "DocuCheck/phase1"},
            )
            if response.status_code < 200 or response.status_code >= 400:
                return FullTextResult(
                    status="source_unavailable",
                    source_url=url,
                    reason=f"HTTP {response.status_code}",
                )

            content = bytes(getattr(response, "content", b""))
            if len(content) > self.MAX_BYTES:
                return FullTextResult(
                    status="extraction_failed", source_url=url, reason="Response exceeds size limit",
                )
            content_type = str(getattr(response, "headers", {}).get("content-type", "")).lower()
            if "pdf" not in content_type and not parsed.path.lower().endswith(".pdf"):
                return FullTextResult(
                    status="unsupported_format", source_url=url,
                    content_type=content_type, reason="Only public PDF text is supported",
                )
            response.raise_for_status()
            passages = self._extract_passages(content, paper.paper_id, url)
            return FullTextResult(
                status="full_text" if passages else "extraction_failed",
                source_url=url,
                content_type=content_type,
                passages=passages,
                reason="" if passages else "No extractable text",
            )
        except Exception as exc:
            return FullTextResult(
                status="extraction_failed", source_url=url, reason=str(exc)[:200],
            )

    def _extract_passages(self, content: bytes, document_id: str, source_url: str) -> list[TextChunk]:
        document = fitz.open(stream=content, filetype="pdf")
        try:
            if len(document) > self.MAX_PAGES:
                raise ValueError("PDF exceeds page limit")
            pages = [page.get_text("text").strip() for page in document]
        finally:
            document.close()

        page_ranges = []
        full_text_parts = []
        cursor = 0
        for page_number, page_text in enumerate(pages, start=1):
            if not page_text:
                continue
            if full_text_parts:
                cursor += 2
            start = cursor
            full_text_parts.append(page_text)
            cursor += len(page_text)
            page_ranges.append((start, cursor, page_number))

        chunks = TextChunker(max_words=200, min_chars=30).chunk(
            "\n\n".join(full_text_parts), document_id=document_id, page_ranges=page_ranges,
        )
        for chunk in chunks:
            chunk.metadata.update({
                "evidence_source": "full_text",
                "source_url": source_url,
                "availability": "full_text",
            })
        return chunks
