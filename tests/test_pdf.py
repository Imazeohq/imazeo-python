import base64
import json

import httpx
import pytest

from imazeo import ApiError, Imazeo, NetworkError, PdfPreview, UploadFile, ValidationError
from test_contract import KEY, PROCESSING, QUOTE, parts


def success(data):
    return httpx.Response(200, json={"success": True, "data": data}, headers={"x-request-id": "r"})


def preview(image=None):
    return success({
        "pdf": base64.b64encode(b"%PDF").decode(),
        "firstPage": image, "pageCount": 3, "previewPageNumber": 2,
    })


@pytest.fixture
def calls():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, content=b"file", headers={"content-type": "application/pdf"})

    with Imazeo(api_key="test", project_id="project", transport=httpx.MockTransport(handler)) as client:
        yield client, requests


def test_fields_are_distinct_from_query(calls):
    client, requests = calls
    client.pdf.metadata(b"source", title="", author="Émilie", **PROCESSING)
    changes = [
        {"name": "active", "value": False},
        {"name": "choice", "value": None},
        {"name": "topics", "value": ["A", "B"]},
    ]
    client.pdf.form_fields(b"source", changes)
    client.pdf.protect(b"source", "private")
    metadata, form, protected = requests
    assert not any(r.url.query for r in requests)
    assert metadata.headers["X-Quote-ID"] == QUOTE
    assert metadata.headers["Idempotency-Key"] == KEY
    assert metadata.extensions["timeout"]["read"] == 120
    assert parts(metadata) == [
        ("title", None, b""), ("author", None, "Émilie".encode()), ("file", "document.pdf", b"source")
    ]
    assert json.loads(parts(form)[0][2]) == changes
    assert ("password", None, b"private") in parts(protected)


def test_mark_and_box_options(calls):
    client, requests = calls
    client.pdf.watermark(b"pdf", text="Private", rotation=0, opacity=50)
    client.pdf.watermark(b"pdf", image=UploadFile(b"logo", "mark.png", "image/png"), size=20)
    box = {"right": 950, "top": 10, "left": 0, "bottom": 1000}
    client.pdf.crop(b"pdf", box, ranges="1-2")
    client.pdf.redact(b"pdf", [{"page": 2, **box}])
    client.pdf.resize(b"pdf", page_size="custom", width_mm=149.5, height_mm=200)
    text, image, crop, redact, resize = requests
    assert dict(text.url.params) == {"type": "text", "opacity": "50", "rotation": "0"}
    assert ("text", None, b"Private") in parts(text)
    assert parts(image) == [("file", "document.pdf", b"pdf"), ("image", "mark.png", b"logo")]
    assert crop.url.params["cropBox"] == "0,10,950,1000"
    assert json.loads(parts(redact)[0][2]) == [{"page": 2, **box}]
    assert dict(resize.url.params) == {"pageSize": "custom", "widthMm": "149.5", "heightMm": "200"}


def test_preview_and_office_settings():
    requests = []

    def handler(request):
        requests.append(request)
        return preview("cG5n" if len(requests) == 1 else None)

    with Imazeo(api_key="test", project_id="project", transport=httpx.MockTransport(handler)) as client:
        result = client.pdf.page_numbers(b"pdf", preview=True, ranges="2-3")
        assert result == PdfPreview(b"%PDF", 3, b"png", "r", 2)
        layout = {"paperSize": "Letter", "password": "private", "preview": True}
        result = client.pdf.from_office(
            "xlsx", b"sheet", pdf=layout, source_options={"showGridLines": False, "paperSize": "A4"},
        )
        assert result.first_page is None
        body = {"html": "<p>Stock</p>", "printBackground": False,
                "capture": {"mode": "viewport"}, "preview": True}
        assert client.pdf.from_html(body, **PROCESSING).pdf == b"%PDF"
    numbered, office, html = requests
    assert dict(numbered.url.params) == {"preview": "true", "ranges": "2-3"}
    assert dict(office.url.params) == {"showGridLines": "false", "paperSize": "A4"}
    assert json.loads(parts(office)[0][2]) == layout
    assert parts(office)[1] == ("file", "document.xlsx", b"sheet")
    assert not html.url.query and json.loads(html.content) == body
    assert html.headers["X-Quote-ID"] == QUOTE


def test_source_calls_and_recovered_results():
    def handler(request):
        assert "X-Quote-ID" not in request.headers
        assert "Idempotency-Key" not in request.headers
        if request.url.path.endswith("thumbnails"):
            return success({"maxPages": 50, "thumbnails": [None, "cG5n"]})
        if request.url.path.endswith("text/result"):
            return httpx.Response(200, content=b"Stock", headers={"content-type": "text/plain"})
        return success({"parts": [{"start": 1, "end": 1, "pdf": "cGRm"}]})

    with Imazeo(api_key="test", project_id="project", transport=httpx.MockTransport(handler)) as client:
        assert client.pdf.thumbnails(b"pdf")["thumbnails"] == [None, "cG5n"]
        assert client.operations.result("text").data == b"Stock"
        assert client.operations.result("split")["parts"][0]["pdf"] == "cGRm"


@pytest.mark.parametrize("invalid", [
    lambda c: c.pdf.from_image({"imageId": "id", "url": "https://imazeo.com/"}),
    lambda c: c.pdf.from_image({"imageId": "id", "transform": {"quality": 80}}),
    lambda c: c.pdf.from_office("xlsx", b"sheet", source_options={"password": "private"}),
    lambda c: c.conversions.website("https://imazeo.com/", {"password": "private"}, **PROCESSING),
    lambda c: c.pdf.resize(b"pdf", page_size="custom", width_mm=55),
    lambda c: c.pdf.watermark(b"pdf", text="Draft", image=b"png"),
    lambda c: c.pdf.organize([b"pdf"], [{"source": 2, "page": 1, "rotation": 0}]),
    lambda c: c.pdf.repair(b"pdf", quote_id="quote\r\nInjected: value"),
    lambda c: c.pdf.repair(UploadFile(b"pdf", content_type="application/pdf\r\nInjected: value")),
    lambda c: c.artifacts.save(b"pdf", {"kind": "pdf_protect", "displayName": "Report", "contentType": "application/pdf"}),
    lambda c: c.artifacts.save(b"pdf", {"kind": "pdf_html", "displayName": "Report", "contentType": "application/pdf"},
                               request_snapshot={"pdf": {"password": "private"}}),
])
def test_reject_invalid_inputs_before_sending(calls, invalid):
    client, requests = calls
    with pytest.raises(ValueError):
        invalid(client)
    assert not requests


@pytest.mark.parametrize("bad", [
    {"pageCount": 1}, {"pdf": "!", "pageCount": 1, "firstPage": None},
    {"pdf": "cGRm", "pageCount": True, "firstPage": None},
])
def test_invalid_preview(bad):
    with Imazeo(api_key="test", project_id="project", transport=httpx.MockTransport(lambda r: success(bad))) as client:
        with pytest.raises(NetworkError) as error:
            client.pdf.repair(b"pdf", preview=True)
        assert error.value.request_id == "r"


def test_http_error_mapping_and_redirect_refusal():
    requests = []

    def handler(request):
        requests.append(request)
        if len(requests) == 1:
            return httpx.Response(400, json={"error": {"code": "TOOL_INVALID", "message": "Invalid input"}})
        return httpx.Response(307, headers={"location": "https://imazeo.com/docs/"})

    with httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True) as http:
        with Imazeo(api_key="test", project_id="project", http_client=http) as client:
            with pytest.raises(ValidationError) as error:
                client.pdf.from_html({"html": ""})
            assert error.value.code == "TOOL_INVALID"
            with pytest.raises(ApiError) as redirect:
                client.pdf.repair(b"pdf")
            assert redirect.value.status == 307
        assert not http.is_closed
    assert len(requests) == 2
