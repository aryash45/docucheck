"""Bounded retrieval of public PDF text for academic evidence."""

from __future__ import annotations

from dataclasses import dataclass, field
import ipaddress
import socket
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
    source_status: str = "not_checked"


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
            if self._is_private_url(url):
                return FullTextResult(
                    status="source_unavailable", source_url=url,
                    reason="Private or local URL",
                )
            response = self.request_fn(
                url,
                allow_redirects=True,
                timeout=self.timeout_seconds,
                headers={"User-Agent": "DocuCheck/phase1"},
                stream=True,
            )
            if response.status_code < 200 or response.status_code >= 400:
                return FullTextResult(
                    status="source_unavailable",
                    source_url=url,
                    reason=f"HTTP {response.status_code}",
                )

            final_url = str(getattr(response, "url", "") or url)
            if self._is_private_url(final_url):
                return FullTextResult(
                    status="source_unavailable", source_url=url,
                    reason="Redirected to private or local URL",
                )
            content, too_large = self._read_content(response)
            if too_large:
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
            passages, source_status = self._extract_passages(
                content, paper.paper_id, paper.title, url,
            )
            if source_status == "mismatch":
                return FullTextResult(
                    status="source_mismatch", source_url=url,
                    content_type=content_type, reason="PDF title does not match paper metadata",
                    source_status="unverified",
                )
            return FullTextResult(
                status="full_text" if passages else "extraction_failed",
                source_url=url,
                content_type=content_type,
                passages=passages,
                reason="" if passages else "No extractable text",
                source_status=source_status,
            )
        except Exception as exc:
            return FullTextResult(
                status="extraction_failed", source_url=url, reason=str(exc)[:200],
            )

    def _read_content(self, response: Any) -> tuple[bytes, bool]:
        if hasattr(response, "iter_content"):
            chunks = []
            total = 0
            for chunk in response.iter_content(chunk_size=65536):
                if not chunk:
                    continue
                total += len(chunk)
                if total > self.MAX_BYTES:
                    return b"", True
                chunks.append(chunk)
            return b"".join(chunks), False
        content = bytes(getattr(response, "content", b""))
        return content, len(content) > self.MAX_BYTES

    @staticmethod
    def _is_private_url(url: str) -> bool:
        host = urlparse(url).hostname or ""
        if host.lower() in {"localhost", "localhost.localdomain"}:
            return True
        try:
            addresses = [ipaddress.ip_address(host)]
        except ValueError:
            try:
                addresses = [
                    ipaddress.ip_address(info[4][0])
                    for info in socket.getaddrinfo(host, None)
                ]
            except OSError:
                return False
        return any(address.is_private or address.is_loopback or address.is_link_local or address.is_reserved for address in addresses)

    def _extract_passages(
        self, content: bytes, document_id: str, expected_title: str, source_url: str,
    ) -> tuple[list[TextChunk], str]:
        document = fitz.open(stream=content, filetype="pdf")
        try:
            if len(document) > self.MAX_PAGES:
                raise ValueError("PDF exceeds page limit")
            source_status = self._source_status(document.metadata.get("title", ""), expected_title)
            if source_status == "mismatch":
                return [], source_status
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
                "source_verification": source_status,
            })
        return chunks, source_status

    @staticmethod
    def _source_status(actual_title: str, expected_title: str) -> str:
        actual = {word for word in actual_title.lower().split() if len(word) > 2}
        expected = {word for word in expected_title.lower().split() if len(word) > 2}
        if not actual or not expected:
            return "unverified"
        overlap = len(actual & expected) / max(len(actual), len(expected))
        return "verified" if overlap >= 0.8 else "mismatch"
