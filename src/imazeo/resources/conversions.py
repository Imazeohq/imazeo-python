"""Asynchronous Office and website image jobs."""

from __future__ import annotations

from collections.abc import Mapping

from imazeo.api_types import (
    ConversionCapabilities, ConversionJob, DocxOptions, PptxOptions,
    ToolArtifact, WebsiteOptions, XlsxOptions,
)
from imazeo.types import BinaryResult, UploadSource
from imazeo._http import prepare_upload
from imazeo.resources.project import ProjectResource, processing_headers


def _controls(options: Mapping[str, object] | None, model: type) -> Mapping[str, object] | None:
    if options and options.keys() - model.__annotations__.keys():
        raise ValueError("Unsupported conversion option")
    return options


class ConversionsResource(ProjectResource):
    def capabilities(self) -> ConversionCapabilities:
        return self._http.request_json('GET', self._url('conversions', 'capabilities')).data

    def list(self, engine: str = 'docx') -> list[ConversionJob]:
        return self._http.request_json('GET', self._url('conversions', query={'engine': engine})).data

    def get(self, id: str) -> ConversionJob:
        return self._http.request_json('GET', self._url('conversions', id)).data

    def lookup(self, key: str) -> ConversionJob:
        return self._http.request_json('GET', self._url('conversions', 'lookup', query={'key': key})).data

    def cancel(self, id: str) -> ConversionJob:
        return self._http.request_json('POST', self._url('conversions', id, 'cancel')).data

    def save(self, id: str) -> ToolArtifact:
        return self._http.request_json('POST', self._url('conversions', id, 'save')).data

    def download(self, id: str) -> BinaryResult:
        return self._http.request_binary('GET', self._url('conversions', id, 'download'))

    def website(self, url: str, options: WebsiteOptions | None = None, *, idempotency_key: str, quote_id: str) -> ConversionJob:
        query = _controls(options, WebsiteOptions)
        return self._http.request_json(
            "POST", self._url("conversions", "website", query=query), body={"url": url},
            headers=processing_headers(idempotency_key, quote_id),
        ).data

    def _upload(self, engine: str, source: UploadSource, options: Mapping[str, object] | None, idempotency_key: str, quote_id: str) -> ConversionJob:
        prepared = prepare_upload(source, filename='document.' + engine)
        model = {"docx": DocxOptions, "xlsx": XlsxOptions, "pptx": PptxOptions}[engine]
        return self._http.request_multipart_json(
            "POST", self._url("conversions", engine, query=_controls(options, model)),
            files=[("file", (prepared.filename, prepared.data, prepared.content_type))],
            upload_length=prepared.byte_length,
            headers=processing_headers(idempotency_key, quote_id),
        ).data

    def docx(self, source: UploadSource, options: DocxOptions | None = None, *, idempotency_key: str, quote_id: str) -> ConversionJob:
        return self._upload('docx', source, options, idempotency_key, quote_id)

    def xlsx(self, source: UploadSource, options: XlsxOptions | None = None, *, idempotency_key: str, quote_id: str) -> ConversionJob:
        return self._upload('xlsx', source, options, idempotency_key, quote_id)

    def pptx(self, source: UploadSource, options: PptxOptions | None = None, *, idempotency_key: str, quote_id: str) -> ConversionJob:
        return self._upload('pptx', source, options, idempotency_key, quote_id)
