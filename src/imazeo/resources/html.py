"""Direct HTML image capture."""

from __future__ import annotations

from imazeo.pdf_types import HtmlCaptureInput
from imazeo.resources.project import ProjectResource, processing_headers
from imazeo.types import BinaryResult
from imazeo.version import PDF_TIMEOUT_MS


class HtmlResource(ProjectResource):
    def capture(
        self,
        input: HtmlCaptureInput,
        *,
        idempotency_key: str | None = None,
        quote_id: str | None = None,
    ) -> BinaryResult:
        """Render HTML and optional CSS directly to an image."""
        return self._http.request_binary(
            "POST",
            self._url("tools", "html", "capture"),
            body=input,
            headers=processing_headers(idempotency_key, quote_id),
            timeout_ms=PDF_TIMEOUT_MS,
        )
