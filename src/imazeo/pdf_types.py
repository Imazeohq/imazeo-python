"""Typed PDF tools, direct conversion inputs and preview results."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, TypedDict

from imazeo.api_types import PdfCaptureSelection
from imazeo.types import ImagePdfTransform


@dataclass(frozen=True, slots=True)
class PdfPreview:
    """Decoded PDF bytes and an optional PNG of the previewed page."""

    pdf: bytes
    page_count: int
    first_page: bytes | None
    request_id: str
    preview_page_number: int | None = None


class PdfMetadata(TypedDict):
    title: str
    author: str
    subject: str
    keywords: str
    signed: bool
    encrypted: bool


class PdfFormChange(TypedDict):
    name: str
    value: str | bool | list[str] | None


class PdfFormOption(TypedDict):
    value: str
    label: str


class _Field(PdfFormChange):
    type: Literal["text", "checkbox", "radio", "dropdown", "list", "signature", "button", "other"]
    editable: bool


class PdfFormField(_Field, total=False):
    label: str
    reason: str
    multiline: bool
    maxLength: int
    multiple: bool
    options: list[PdfFormOption]


class PdfFormSource(TypedDict):
    fields: list[PdfFormField]
    signed: bool
    xfa: bool


class PdfPageSource(TypedDict):
    pageNumber: int
    pageCount: int
    png: str


class PdfThumbnails(TypedDict):
    maxPages: int
    thumbnails: list[str | None]


class PdfExtractedImage(TypedDict):
    page: int
    width: int
    height: int
    png: str


class PdfImages(TypedDict):
    images: list[PdfExtractedImage]


class PdfSplitPart(TypedDict):
    start: int
    end: int
    pdf: str


class PdfSplit(TypedDict):
    parts: list[PdfSplitPart]


class _PageEdit(TypedDict):
    page: int
    rotation: Literal[0, 90, 180, 270]


class PdfPageEdit(_PageEdit, total=False):
    source: int


class PdfBox(TypedDict):
    """Integer edges in thousandths of the displayed page, from its top left."""

    left: int
    top: int
    right: int
    bottom: int


class PdfRedactionBox(PdfBox):
    page: int


PdfFont = Literal[
    "helvetica", "helvetica-bold", "times-roman", "times-bold", "courier", "courier-bold"
]
PdfPosition = Literal[
    "top-left", "top-center", "top-right", "bottom-left", "bottom-center", "bottom-right"
]


class PdfLayout(TypedDict, total=False):
    paperSize: Literal["A4", "Letter", "Legal", "A3", "A5"]
    orientation: Literal["portrait", "landscape"]
    marginTop: float
    marginRight: float
    marginBottom: float
    marginLeft: float
    password: str
    preview: bool


class _WebPdf(PdfLayout, total=False):
    scale: float
    cssMedia: Literal["print", "screen"]
    printBackground: bool
    capture: PdfCaptureSelection


class _Html(TypedDict):
    html: str


class HtmlPdfInput(_WebPdf, _Html, total=False):
    css: str


class _Website(TypedDict):
    url: str


class WebsitePdfInput(_WebPdf, _Website, total=False):
    device: Literal["desktop", "tablet", "mobile"]
    colorScheme: Literal["light", "dark"]
    javascriptEnabled: bool


class ImagePdfInput(PdfLayout, total=False):
    imageId: str
    url: str
    maxOutputBytes: int
    transform: ImagePdfTransform


class HtmlCaptureInput(_Html, total=False):
    css: str
    scale: float
    format: Literal["png", "jpeg", "webp"]
    quality: int
    mode: Literal["viewport", "fullPage", "element", "clip"]
    width: int
    height: int
    selector: str
    clipX: int
    clipY: int
    clipWidth: int
    clipHeight: int
    freezeAnimations: bool
    omitBackground: bool
    colorScheme: Literal["light", "dark"]
    reducedMotion: bool
