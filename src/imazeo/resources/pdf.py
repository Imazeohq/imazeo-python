"""PDF inspection, page tools, document editing and direct PDF conversion."""

from __future__ import annotations

import base64
import binascii
import json
from collections.abc import Mapping, Sequence
from typing import Any, Literal

from imazeo._http import JsonSuccess, prepare_upload
from imazeo.api_types import DocxPdfOptions, PptxPdfOptions, XlsxPdfOptions
from imazeo.errors import NetworkError
from imazeo.pdf_types import (
    HtmlPdfInput, ImagePdfInput, PdfBox, PdfFont, PdfFormChange, PdfFormSource,
    PdfImages, PdfLayout, PdfMetadata, PdfPageEdit, PdfPageSource, PdfPosition,
    PdfPreview, PdfRedactionBox, PdfSplit, PdfThumbnails, WebsitePdfInput,
)
from imazeo.resources.project import ProjectResource, processing_headers
from imazeo.types import (
    BinaryResult, PdfExtractOptions, PdfInfo, PdfMultiPageResult, PdfRenderOptions, UploadSource,
)
from imazeo.version import PDF_TIMEOUT_MS


_Media = BinaryResult | JsonSuccess
_Document = BinaryResult | PdfPreview
_OFFICE = {"docx": DocxPdfOptions, "xlsx": XlsxPdfOptions, "pptx": PptxPdfOptions}


def _data(result: _Media) -> Any:
    if isinstance(result, BinaryResult):
        raise NetworkError("Expected a JSON object", request_id=result.request_id)
    if not isinstance(result.data, dict):
        raise NetworkError("Invalid response data", request_id=result.meta["requestId"])
    return result.data


def _binary(result: _Media) -> BinaryResult:
    if isinstance(result, JsonSuccess):
        raise NetworkError("Expected a file response", request_id=result.meta["requestId"])
    return result


def _document(result: _Media, preview: bool) -> _Document:
    if not preview:
        return _binary(result)
    if isinstance(result, BinaryResult):
        raise NetworkError("Expected a PDF preview", request_id=result.request_id)
    data = _data(result)
    request_id = result.meta["requestId"]
    try:
        count = data["pageCount"]
        number = data.get("previewPageNumber")
        if type(count) is not int or count < 1:
            raise ValueError("Invalid page count")
        if number is not None and (type(number) is not int or not 1 <= number <= count):
            raise ValueError("Invalid preview page")
        pdf = base64.b64decode(data["pdf"], validate=True)
        image = data["firstPage"]
        if not pdf or image == "":
            raise ValueError("Empty preview data")
        return PdfPreview(
            pdf=pdf,
            page_count=count,
            first_page=base64.b64decode(image, validate=True) if image is not None else None,
            request_id=request_id,
            preview_page_number=number,
        )
    except (KeyError, TypeError, ValueError, binascii.Error) as exc:
        raise NetworkError("Invalid PDF preview", request_id=request_id, cause=exc) from exc


def _edges(box: PdfBox) -> tuple[int, int, int, int]:
    edges = (box["left"], box["top"], box["right"], box["bottom"])
    if any(type(v) is not int or not 0 <= v <= 1000 for v in edges):
        raise ValueError("Box edges must be integers between 0 and 1000")
    if edges[0] >= edges[2] or edges[1] >= edges[3]:
        raise ValueError("Box must have positive width and height")
    return edges


class PdfResource(ProjectResource):
    def _upload(
        self,
        route: str,
        sources: Sequence[UploadSource],
        *,
        filename: str | None = None,
        query: Mapping[str, object] | None = None,
        fields: Mapping[str, str | None] | None = None,
        image: UploadSource | None = None,
        extension: str = "pdf",
        idempotency_key: str | None = None,
        quote_id: str | None = None,
    ) -> _Media:
        if isinstance(sources, (bytes, bytearray, memoryview, str)) or not 1 <= len(sources) <= 10:
            raise ValueError("Provide a sequence of one to ten documents")
        files: list[tuple[str, tuple[str | None, bytes, str]]] = [
            (key, (None, value.encode(), "text/plain"))
            for key, value in (fields or {}).items() if value is not None
        ]
        for i, source in enumerate(sources, start=1):
            name = "document" if len(sources) == 1 else f"file-{i}"
            upload = prepare_upload(
                source, filename=filename or f"{name}.{extension}",
                content_type="application/pdf" if extension == "pdf" else None,
            )
            files.append(("file", (upload.filename, upload.data, upload.content_type)))
        if image is not None:
            mark = prepare_upload(image, filename="watermark")
            files.append(("image", (mark.filename, mark.data, mark.content_type)))
        return self._http.request_multipart_binary(
            "POST", self._url("tools", "pdf", *route.split("/"), query=query),
            files=files, headers=processing_headers(idempotency_key, quote_id),
            timeout_ms=PDF_TIMEOUT_MS,
        )

    def _edit(
        self,
        route: str,
        source: UploadSource,
        *,
        filename: str | None,
        idempotency_key: str | None,
        quote_id: str | None,
        preview: bool,
        query: Mapping[str, object] | None = None,
        fields: Mapping[str, str | None] | None = None,
        image: UploadSource | None = None,
    ) -> _Document:
        params = dict(query or {})
        if preview:
            params["preview"] = True
        result = self._upload(
            route, [source], filename=filename, query=params, fields=fields, image=image,
            idempotency_key=idempotency_key, quote_id=quote_id,
        )
        return _document(result, preview)

    def info(
        self, source: UploadSource, *, filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> PdfInfo:
        return _data(self._upload(
            "info", [source], filename=filename, idempotency_key=idempotency_key, quote_id=quote_id,
        ))

    def render(
        self, source: UploadSource, options: PdfRenderOptions | None = None, *,
        filename: str | None = None, idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> BinaryResult | PdfMultiPageResult:
        if options and options.keys() - PdfRenderOptions.__annotations__.keys():
            raise ValueError("Unsupported PDF render option")
        result = self._upload(
            "render", [source], filename=filename, query=options,
            idempotency_key=idempotency_key, quote_id=quote_id,
        )
        if isinstance(result, BinaryResult):
            return result
        pages = _data(result).get("pages")
        if not isinstance(pages, list):
            raise NetworkError("Expected rendered pages", request_id=result.meta["requestId"])
        return PdfMultiPageResult(pages=pages, request_id=result.meta["requestId"])

    def merge(
        self, sources: Sequence[UploadSource], *,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> BinaryResult:
        return _binary(self._upload(
            "merge", sources, idempotency_key=idempotency_key, quote_id=quote_id,
        ))

    def extract(
        self, source: UploadSource, options: PdfExtractOptions, *,
        filename: str | None = None, idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> BinaryResult:
        if options.keys() - PdfExtractOptions.__annotations__.keys():
            raise ValueError("Unsupported PDF extract option")
        return _binary(self._upload(
            "extract", [source], filename=filename, query=options,
            idempotency_key=idempotency_key, quote_id=quote_id,
        ))

    def metadata_source(self, source: UploadSource, *, filename: str | None = None) -> PdfMetadata:
        return _data(self._upload("metadata/source", [source], filename=filename))

    def form_fields_source(self, source: UploadSource, *, filename: str | None = None) -> PdfFormSource:
        return _data(self._upload("form-fields/source", [source], filename=filename))

    def thumbnails(self, source: UploadSource, *, filename: str | None = None) -> PdfThumbnails:
        return _data(self._upload("organize/thumbnails", [source], filename=filename))

    def crop_source(
        self, source: UploadSource, *, page: int | None = None, filename: str | None = None,
    ) -> PdfPageSource:
        return _data(self._upload("crop/source", [source], filename=filename, query={"page": page}))

    def redact_source(
        self, source: UploadSource, *, page: int | None = None, filename: str | None = None,
    ) -> PdfPageSource:
        return _data(self._upload("redact/source", [source], filename=filename, query={"page": page}))

    def organize(
        self, sources: Sequence[UploadSource], layout: Sequence[PdfPageEdit], *,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> BinaryResult:
        """Arrange pages in output order. Source and page numbers start at one."""
        if not layout:
            raise ValueError("Select at least one page")
        entries = []
        for item in layout:
            index, page, rotation = item.get("source", 1), item["page"], item["rotation"]
            if (type(index) is not int or not 1 <= index <= len(sources)
                    or type(page) is not int or page < 1 or type(rotation) is not int
                    or rotation not in (0, 90, 180, 270)):
                raise ValueError("Invalid source, page or rotation")
            prefix = "" if index == 1 else f"{index}/"
            entries.append(f"{prefix}{page}:{rotation}")
        return _binary(self._upload(
            "organize", sources, query={"layout": ",".join(entries)},
            idempotency_key=idempotency_key, quote_id=quote_id,
        ))

    def metadata(
        self, source: UploadSource, *,
        title: str | None = None, author: str | None = None,
        subject: str | None = None, keywords: str | None = None,
        preview: bool = False, filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        """Omit unchanged properties and use an empty string to clear a value."""
        return self._edit(
            "metadata", source, preview=preview, filename=filename,
            fields={"title": title, "author": author, "subject": subject, "keywords": keywords},
            idempotency_key=idempotency_key, quote_id=quote_id,
        )

    def form_fields(
        self, source: UploadSource, values: Sequence[PdfFormChange], *,
        preview: bool = False, filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        if not values:
            raise ValueError("Provide at least one form change")
        return self._edit(
            "form-fields", source, preview=preview, filename=filename,
            fields={"values": json.dumps(list(values), ensure_ascii=False)},
            idempotency_key=idempotency_key, quote_id=quote_id,
        )

    def text(
        self, source: UploadSource, *,
        ranges: str | None = None,
        filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> BinaryResult:
        return _binary(self._upload(
            "text", [source], filename=filename,
            query={"ranges": ranges},
            idempotency_key=idempotency_key, quote_id=quote_id,
        ))

    def images(
        self, source: UploadSource, *,
        ranges: str | None = None,
        filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> PdfImages:
        return _data(self._upload(
            "images", [source], filename=filename,
            query={"ranges": ranges},
            idempotency_key=idempotency_key, quote_id=quote_id,
        ))

    def ocr(
        self, source: UploadSource, *,
        language: Literal["eng", "spa", "fra"] | None = None,
        recognition_quality: Literal["standard", "high"] | None = None,
        ranges: str | None = None,
        preview: bool = False, filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        return self._edit(
            "ocr", source, preview=preview, filename=filename,
            query={"language": language, "recognitionQuality": recognition_quality, "ranges": ranges},
            idempotency_key=idempotency_key, quote_id=quote_id,
        )

    def pdfa(
        self, source: UploadSource, *,
        part: Literal[1, 2, 3] | None = None,
        preview: bool = False, filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        return self._edit(
            "pdfa", source, preview=preview, filename=filename,
            query={"part": part},
            idempotency_key=idempotency_key, quote_id=quote_id,
        )

    def compress(
        self, source: UploadSource, *,
        level: Literal["lossless", "balanced", "strong"] | None = None,
        filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> BinaryResult:
        return _binary(self._upload(
            "compress", [source], filename=filename,
            query={"level": level},
            idempotency_key=idempotency_key, quote_id=quote_id,
        ))

    def flatten(
        self, source: UploadSource, *,
        target: Literal["both", "forms", "annotations"] | None = None,
        preview: bool = False, filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        return self._edit(
            "flatten", source, preview=preview, filename=filename,
            query={"target": target},
            idempotency_key=idempotency_key, quote_id=quote_id,
        )

    def repair(
        self, source: UploadSource, *,
        preview: bool = False, filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        return self._edit(
            "repair", source, preview=preview, filename=filename,
            idempotency_key=idempotency_key, quote_id=quote_id,
        )

    def watermark(
        self, source: UploadSource, *,
        text: str | None = None, image: UploadSource | None = None,
        position: PdfPosition | Literal["middle-left", "center", "middle-right"] | None = None,
        opacity: int | None = None, rotation: int | None = None, ranges: str | None = None,
        font: PdfFont | None = None, font_size: int | None = None,
        color: str | None = None, size: int | None = None,
        preview: bool = False, filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        """Pass exactly one of text or image. Opacity is a percentage."""
        if (text is None) == (image is None):
            raise ValueError("Provide exactly one watermark text or image")
        if image is not None and any(value is not None for value in (font, font_size, color)):
            raise ValueError("Font and color apply only to text watermarks")
        if text is not None and size is not None:
            raise ValueError("Use font_size for text watermarks")
        query = {
            "type": "image" if image is not None else "text",
            "position": position, "opacity": opacity, "rotation": rotation, "ranges": ranges,
            "font": font, "fontSize": font_size, "color": color, "size": size,
        }
        return self._edit(
            "watermark", source, preview=preview, filename=filename,
            query=query, fields={"text": text}, image=image,
            idempotency_key=idempotency_key, quote_id=quote_id,
        )

    def page_numbers(
        self, source: UploadSource, *,
        number_format: Literal["number", "page", "page-of-total"] | None = None,
        position: PdfPosition | None = None, start_number: int | None = None,
        font: PdfFont | None = None, font_size: int | None = None,
        color: str | None = None, ranges: str | None = None,
        preview: bool = False, filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        query = {
            "numberFormat": number_format, "position": position, "startNumber": start_number,
            "font": font, "fontSize": font_size, "color": color, "ranges": ranges,
        }
        return self._edit(
            "page-numbers", source, preview=preview, filename=filename,
            query=query,
            idempotency_key=idempotency_key, quote_id=quote_id,
        )

    def split(
        self, source: UploadSource, *,
        ranges: str | None = None,
        filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> PdfSplit:
        """Split into individual pages, or pass grouped ranges such as '1-3,5'."""
        if ranges is not None and not ranges.strip():
            raise ValueError("Expected nonempty ranges")
        return _data(self._upload(
            "split", [source], filename=filename,
            query={"splitMode": "ranges" if ranges else "pages", "ranges": ranges},
            idempotency_key=idempotency_key, quote_id=quote_id,
        ))

    def protect(
        self, source: UploadSource, password: str, *,
        filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> BinaryResult:
        if not password:
            raise ValueError("A PDF password is required")
        return _binary(self._upload(
            "protect", [source], filename=filename,
            fields={"password": password},
            idempotency_key=idempotency_key, quote_id=quote_id,
        ))

    def unlock(
        self, source: UploadSource, password: str, *,
        filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> BinaryResult:
        if not password:
            raise ValueError("A PDF password is required")
        return _binary(self._upload(
            "unlock", [source], filename=filename,
            fields={"password": password},
            idempotency_key=idempotency_key, quote_id=quote_id,
        ))

    def redact(
        self, source: UploadSource, boxes: Sequence[PdfRedactionBox], *,
        preview: bool = False, filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        if not boxes:
            raise ValueError("Provide at least one redaction box")
        for box in boxes:
            _edges(box)
            if type(box["page"]) is not int or box["page"] < 1:
                raise ValueError("Page numbers start at one")
        return self._edit(
            "redact", source, preview=preview, filename=filename,
            fields={"boxes": json.dumps(list(boxes))},
            idempotency_key=idempotency_key, quote_id=quote_id,
        )

    def crop(
        self, source: UploadSource, crop_box: PdfBox, *,
        ranges: str | None = None,
        preview: bool = False, filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        return self._edit(
            "crop", source, preview=preview, filename=filename,
            query={"cropBox": ",".join(map(str, _edges(crop_box))), "ranges": ranges},
            idempotency_key=idempotency_key, quote_id=quote_id,
        )

    def resize(
        self, source: UploadSource, *,
        page_size: Literal["A4", "Letter", "custom"],
        orientation: Literal["portrait", "landscape"] | None = None,
        scaling: Literal["fit", "fill", "stretch"] | None = None,
        width_mm: float | None = None, height_mm: float | None = None, ranges: str | None = None,
        preview: bool = False, filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        if page_size == "custom":
            if width_mm is None or height_mm is None or orientation is not None:
                raise ValueError("Custom dimensions require width_mm and height_mm without orientation")
        elif page_size not in ("A4", "Letter") or width_mm is not None or height_mm is not None:
            raise ValueError("Choose A4 or Letter, or use custom for explicit dimensions")
        query = {
            "pageSize": page_size, "orientation": orientation, "scaling": scaling,
            "widthMm": width_mm, "heightMm": height_mm, "ranges": ranges,
        }
        return self._edit(
            "resize", source, preview=preview, filename=filename,
            query=query,
            idempotency_key=idempotency_key, quote_id=quote_id,
        )

    def _convert(
        self, path: tuple[str, ...], input: HtmlPdfInput | WebsitePdfInput | ImagePdfInput,
        idempotency_key: str | None, quote_id: str | None,
    ) -> _Document:
        result = self._http.request_media(
            "POST", self._url(*path), body=input,
            headers=processing_headers(idempotency_key, quote_id), timeout_ms=PDF_TIMEOUT_MS,
        )
        return _document(result, input.get("preview", False))

    def from_html(
        self, input: HtmlPdfInput, *,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        return self._convert(("tools", "pdf", "html-to-pdf"), input, idempotency_key, quote_id)

    def from_website(
        self, input: WebsitePdfInput, *,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        return self._convert(("tools", "pdf", "website-to-pdf"), input, idempotency_key, quote_id)

    def from_image(
        self, input: ImagePdfInput, *,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        if bool(input.get("imageId")) == bool(input.get("url")):
            raise ValueError("Provide exactly one of imageId or url")
        if "mode" in input or {"format", "quality"}.intersection(input.get("transform", {})):
            raise ValueError("Image PDF requests do not accept mode, format or quality")
        return self._convert(("transforms", "pdf"), input, idempotency_key, quote_id)

    def from_office(
        self, engine: Literal["docx", "xlsx", "pptx"], source: UploadSource, *,
        source_options: DocxPdfOptions | XlsxPdfOptions | PptxPdfOptions | None = None,
        pdf: PdfLayout | None = None, filename: str | None = None,
        idempotency_key: str | None = None, quote_id: str | None = None,
    ) -> _Document:
        """Keep source rendering controls separate from output layout and password."""
        if engine not in _OFFICE:
            raise ValueError("Expected docx, xlsx or pptx")
        if source_options and source_options.keys() - _OFFICE[engine].__annotations__.keys():
            raise ValueError("Unsupported Office source option")
        result = self._upload(
            f"{engine}-to-pdf", [source], filename=filename, extension=engine,
            query=source_options, fields={"pdf": json.dumps(pdf, allow_nan=False)} if pdf else None,
            idempotency_key=idempotency_key, quote_id=quote_id,
        )
        return _document(result, pdf.get("preview", False) if pdf else False)
