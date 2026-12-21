"""Run public examples and documentation without credentials or network access."""

import base64
import json
import re
import runpy
import sys
from pathlib import Path

import httpx
import pytest

import imazeo

ROOT = Path(__file__).resolve().parents[1]
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY"
    "42YAAAAASUVORK5CYII="
)
PDF = b"%PDF-1.7"
KEY = "b865cd8a-45ff-4ce5-9a43-096cfad32177"


def success(data):
    return httpx.Response(200, json={"success": True, "data": data, "meta": {"requestId": "r"}})


def offline(request):
    path = request.url.path
    assert request.headers["X-API-Key"] == "test"
    if path == "/v1/api-key/context":
        return success({"projectId": "project", "keyId": "key"})
    assert path.startswith("/v1/projects/project/")
    route = path.removeprefix("/v1/projects/project/")
    if route == "images":
        if request.method == "GET":
            return success([])
        assert b'filename="cover.png"' in request.content and PNG in request.content
        return success({"_id": "original"})
    if route == "transforms":
        body = json.loads(request.content)
        assert body["mode"] == "EPHEMERAL" and body["imageId"] == "original"
        return httpx.Response(200, content=b"webp", headers={"content-type": "image/webp"})
    if route == "tools/qr":
        assert json.loads(request.content)["content"] == "https://imazeo.com/docs/"
        return httpx.Response(200, content=PNG, headers={"content-type": "image/png"})
    if route == "credits/quote":
        assert json.loads(request.content) == {"kind": "website.capture", "units": 1}
        return success({"id": "quote"})
    if route == "conversions/website":
        assert request.headers["Idempotency-Key"] == KEY
        assert request.headers["X-Quote-ID"] == "quote"
        return success({"id": "job", "status": "queued"})
    if route == "tools/pdf/html-to-pdf":
        body = json.loads(request.content)
        assert "Print stock" in body["html"]
        if not body.get("preview"):
            return httpx.Response(200, content=PDF, headers={"content-type": "application/pdf"})
    elif route == "tools/pdf/page-numbers":
        assert request.url.params["preview"] == "true"
        assert PDF in request.content
    else:
        pytest.fail(f"Unexpected example route {route}")
    return success({
        "pdf": base64.b64encode(PDF).decode(),
        "firstPage": base64.b64encode(PNG).decode(),
        "pageCount": 2,
    })


@pytest.fixture
def example_dir(monkeypatch, tmp_path):
    client = imazeo.Imazeo

    def build(**options):
        return client(**options, transport=httpx.MockTransport(offline))

    monkeypatch.setattr(imazeo, "Imazeo", build)
    monkeypatch.syspath_prepend(str(ROOT / "examples"))
    monkeypatch.setenv("IMAZEO_API_KEY", "test")
    monkeypatch.setenv("IMAZEO_JOB_KEY", KEY)
    monkeypatch.delenv("IMAZEO_PROJECT_ID", raising=False)
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.mark.parametrize("script,args,outputs", [
    ("qr.py", [], {"docs.png": PNG}),
    ("upload_transform.py", ["cover.png"], {"cover.webp": b"webp"}),
    ("pdf_pages.py", ["input.pdf"], {"numbered.pdf": PDF, "preview.png": PNG}),
    ("html_report.py", [], {"inventory.pdf": PDF}),
])
def test_examples(example_dir, monkeypatch, script, args, outputs):
    (example_dir / "cover.png").write_bytes(PNG)
    (example_dir / "input.pdf").write_bytes(PDF)
    monkeypatch.setattr(sys, "argv", [script, *args])
    runpy.run_path(str(ROOT / "examples" / script), run_name="__main__")
    for name, expected in outputs.items():
        assert (example_dir / name).read_bytes() == expected
    with pytest.raises(SystemExit):
        runpy.run_path(str(ROOT / "examples" / script), run_name="__main__")


@pytest.mark.parametrize("name", ["README.md", "GUIDE.md"])
def test_snippets(example_dir, name):
    document = (ROOT / name).read_text(encoding="utf-8")
    snippets = re.findall(r"```python\n(.*?)```", document, flags=re.S)
    assert snippets
    for code in snippets:
        exec(compile(code, name, "exec"), {})
