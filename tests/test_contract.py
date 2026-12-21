"""Verify actual HTTPX requests against the bundled project API contract."""

from __future__ import annotations

import json
from email import policy
from email.parser import BytesParser
from pathlib import Path
from typing import get_args

import httpx

import imazeo

CONTRACT = json.loads(
    (Path(__file__).parents[1] / "openapi/backend.json").read_text(encoding="utf-8")
)
SCHEMAS = CONTRACT["components"]["schemas"]
KEY = "a8168116-2460-4bbd-a920-7febe409b552"
QUOTE = "0d71c7ca-7fe4-438b-b543-6859163dacb2"
PROCESSING = {"quote_id": QUOTE, "idempotency_key": KEY}
URL = "https://imazeo.com/docs/"


def parts(request):
    content_type = request.headers["content-type"]
    message = BytesParser(policy=policy.default).parsebytes(
        f"Content-Type: {content_type}\r\n\r\n".encode() + request.content
    )
    return [
        (part.get_param("name", header="content-disposition"), part.get_filename(),
         part.get_payload(decode=True))
        for part in message.iter_parts()
    ]


def test_public_models():
    for name in imazeo.__all__:
        assert hasattr(imazeo, name)
    for model, schema in [
        (imazeo.QuoteKind, "CreditQuoteInputDto"),
        (imazeo.ArtifactKind, "ToolArtifactResponseDto"),
    ]:
        assert set(get_args(model)) == set(SCHEMAS[schema]["properties"]["kind"]["enum"])
    kinds = {v for variant in get_args(imazeo.ProcessingKind) for v in get_args(variant)}
    for name in ("ProcessingLookupDto", "ProcessingStatusDto", "CreditQuoteDto"):
        assert kinds == set(SCHEMAS[name]["properties"]["kind"]["enum"])

    models = {
        "PdfInfoResponse": imazeo.PdfInfo, "PdfFormFieldsSource": imazeo.PdfFormSource,
        "PdfMetadataSource": imazeo.PdfMetadata, "PdfImagesResponse": imazeo.PdfImages,
        "PdfSplitResponse": imazeo.PdfSplit, "PdfCropSource": imazeo.PdfPageSource,
        "PdfRedactSource": imazeo.PdfPageSource, "ToolArtifactResponse": imazeo.ToolArtifact,
        "HtmlPdfRequest": imazeo.HtmlPdfInput, "ImagePdfRequest": imazeo.ImagePdfInput,
        "WebsitePdfRequest": imazeo.WebsitePdfInput, "HtmlCaptureRequest": imazeo.HtmlCaptureInput,
        "ConversionInput": imazeo.DocxOptions, "XlsxInput": imazeo.XlsxOptions,
        "PptxInput": imazeo.PptxOptions, "WebsiteOptions": imazeo.WebsiteOptions,
    }
    for schema, spec in SCHEMAS.items():
        name = schema.removesuffix("Dto")
        model = models.get(name, getattr(imazeo, name, None))
        if model is not None and hasattr(model, "__required_keys__"):
            assert set(model.__annotations__) == set(spec["properties"]), name
            assert model.__required_keys__ == set(spec.get("required", [])), name


def test_every_project_operation():
    remaining = {
        (method.upper(), path): spec
        for path, methods in CONTRACT["paths"].items()
        for method, spec in methods.items()
    }
    binary = False

    def check(request):
        path = request.url.path.replace("/project/", "/{projectId}/").replace("/record", "/{id}")
        spec = remaining.pop((request.method, path))
        assert request.headers["X-API-Key"] == "test"
        assert "Authorization" not in request.headers
        parameters = spec.get("parameters", [])
        names = {p["name"] for p in parameters if p["in"] == "header"}
        for header in ("Idempotency-Key", "X-Quote-ID"):
            assert (header in request.headers) == (header in names), path
        for name in names:
            assert name in request.headers, (path, name)
        query = {p["name"]: p for p in parameters if p["in"] == "query"}
        assert request.url.params.keys() <= query.keys(), path
        for name, param in query.items():
            if param.get("required"):
                assert name in request.url.params
        if "requestBody" in spec:
            media = request.headers["content-type"].split(";")[0]
            schema = spec["requestBody"]["content"][media]["schema"]
            if "$ref" in schema:
                schema = SCHEMAS[schema["$ref"].split("/")[-1]]
            if media == "application/json":
                fields = set(json.loads(request.content))
            else:
                form = parts(request)
                fields = {name for name, _, _ in form}
                files = [(name, data) for name, filename, data in form if filename]
                if path.endswith("/artifacts"):
                    assert files == [("file", b"first")]
                    assert form[-1][0] == "file"
                    assert request.headers["x-upload-length"] == "5"
                    assert ("password", None, b"test-password") in form
                    assert "requestSnapshot" not in fields
                if path.endswith(("/merge", "/organize")):
                    assert files == [("file", b"first"), ("file", b"second")]
                if path.endswith("/organize"):
                    assert request.url.params["layout"] == "3:0,2/1:90"
            assert set(schema.get("required", [])) <= fields <= schema["properties"].keys(), path
        else:
            assert not request.content
        if binary:
            return httpx.Response(200, content=b"output", headers={"content-type": "application/pdf"})
        return httpx.Response(200, json={"success": True, "data": {"pages": []}, "meta": {"requestId": "r"}})

    with imazeo.Imazeo(api_key="test", project_id="project", transport=httpx.MockTransport(check)) as client:
        client.context.get()
        client.credits.quote({"kind": "pdf.info", "units": 1})
        client.operations.lookup({"kind": "pdf.info", "key": KEY})
        client.operations.get("record")
        client.operations.result("record")
        client.images.upload(b"first")
        client.images.list(imazeo.PageParams(q="cover"))
        client.images.get("record")
        client.images.download("record")
        client.images.delete("record")
        client.transforms.create({"imageId": "record", "mode": "EPHEMERAL"}, **PROCESSING)
        client.transforms.list()
        client.transforms.get("record")
        client.transforms.download("record", if_none_match='"v1"')
        client.transforms.delete("record")
        client.qr.generate({"content": URL}, **PROCESSING)
        client.barcodes.generate({"type": "code128", "content": "SKU-123"}, **PROCESSING)
        codes = client.dynamic_codes
        codes.capabilities()
        codes.list()
        codes.get("record")
        codes.create({"name": "Docs", "destination": URL}, idempotency_key=KEY)
        codes.update("record", {"expectedRevision": 1, "analyticsEnabled": False}, idempotency_key=KEY)
        codes.analytics("record", {"days": 7})
        codes.export_analytics("record", {"days": 7})
        client.artifacts.list()
        client.artifacts.save(
            b"first", {"kind": "pdf_protect", "displayName": "Report", "contentType": "application/pdf"},
            password="test-password",
        )
        client.artifacts.get("record")
        client.artifacts.download("record")
        client.artifacts.delete("record")
        client.outputs.summary("generated")
        client.outputs.list({"scope": "generated"})
        jobs = client.conversions
        jobs.capabilities()
        jobs.list("website")
        jobs.lookup(KEY)
        jobs.get("record")
        jobs.cancel("record")
        jobs.save("record")
        jobs.download("record")
        jobs.docx(b"first", {"renderHeaders": False}, **PROCESSING)
        jobs.xlsx(b"first", {"showGridLines": False}, **PROCESSING)
        jobs.pptx(b"first", {"page": 1}, **PROCESSING)
        jobs.website(URL, {"mode": "viewport"}, **PROCESSING)
        client.html.capture({"html": "<h1>Print stock</h1>"}, **PROCESSING)

        pdf = client.pdf
        file = b"first"
        pdf.info(file, **PROCESSING)
        pdf.metadata_source(file)
        pdf.form_fields_source(file)
        pdf.render(file, {"all": True}, **PROCESSING)
        pdf.images(file, ranges="1", **PROCESSING)
        pdf.thumbnails(file)
        pdf.split(file, ranges="1-2,3", **PROCESSING)
        pdf.redact_source(file, page=1)
        pdf.crop_source(file, page=2)

        binary = True
        box = {"left": 0, "top": 15, "right": 950, "bottom": 1000}
        pdf.metadata(file, title="Report", **PROCESSING)
        pdf.form_fields(file, [{"name": "accept", "value": False}], **PROCESSING)
        pdf.text(file, ranges="1-2", **PROCESSING)
        pdf.ocr(file, language="eng", recognition_quality="high", **PROCESSING)
        pdf.pdfa(file, part=2, **PROCESSING)
        pdf.merge([file, b"second"], **PROCESSING)
        pdf.extract(file, {"pages": "2"}, **PROCESSING)
        pdf.organize([file, b"second"], [
            {"page": 3, "rotation": 0}, {"source": 2, "page": 1, "rotation": 90},
        ], **PROCESSING)
        pdf.compress(file, level="lossless", **PROCESSING)
        pdf.flatten(file, target="both", **PROCESSING)
        pdf.repair(file, **PROCESSING)
        pdf.watermark(file, text="Private", **PROCESSING)
        pdf.page_numbers(file, number_format="page-of-total", **PROCESSING)
        pdf.protect(file, "test-password", **PROCESSING)
        pdf.unlock(file, "test-password", **PROCESSING)
        pdf.redact(file, [{"page": 1, **box}], **PROCESSING)
        pdf.crop(file, box, **PROCESSING)
        pdf.resize(file, page_size="A4", scaling="fit", **PROCESSING)
        pdf.from_html({"html": "<h1>Stock</h1>"}, **PROCESSING)
        pdf.from_website({"url": URL, "javascriptEnabled": False}, **PROCESSING)
        pdf.from_image({"imageId": "record"}, **PROCESSING)
        for engine in ("docx", "xlsx", "pptx"):
            pdf.from_office(engine, file, source_options={"page": 1}, pdf={"paperSize": "A4"}, **PROCESSING)
    assert not remaining
