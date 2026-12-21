"""Store and retrieve generated files."""

from __future__ import annotations

import json

from imazeo._http import prepare_upload
from imazeo.api_types import ArtifactSaveInput, ToolArtifact
from imazeo.resources.project import ProjectResource
from imazeo.types import BinaryResult, Page, UploadSource


def _check_snapshot(value: object) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).casefold() == "password":
                raise ValueError("Pass password separately from request_snapshot")
            _check_snapshot(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _check_snapshot(item)


class ArtifactsResource(ProjectResource):
    def list(self, params: dict[str, object] | None = None) -> Page[ToolArtifact]:
        return self._page(("tools", "artifacts"), params)

    def get(self, id: str) -> ToolArtifact:
        return self._http.request_json("GET", self._url("tools", "artifacts", id)).data

    def delete(self, id: str) -> dict[str, str]:
        return self._http.request_json("DELETE", self._url("tools", "artifacts", id)).data

    def download(self, id: str) -> BinaryResult:
        return self._http.request_binary("GET", self._url("tools", "artifacts", id, "content"))

    def save(
        self,
        source: UploadSource,
        input: ArtifactSaveInput,
        *,
        request_snapshot: dict[str, object] | None = None,
        source_image_id: str | None = None,
        password: str | None = None,
    ) -> ToolArtifact:
        """Supply a protected PDF's verification password outside the saved snapshot."""
        kind = input["kind"]
        if kind == "pdf_protect" and not password:
            raise ValueError("A protected PDF requires its password")
        if password is not None and kind not in {
            "pdf_protect", "pdf_html", "pdf_website", "pdf_image", "pdf_docx", "pdf_xlsx", "pdf_pptx"
        }:
            raise ValueError("Only protected or generated PDFs accept a password")
        fields: dict[str, str] = {
            "kind": kind,
            "displayName": input["displayName"],
            "contentType": input["contentType"],
        }
        if request_snapshot is not None:
            _check_snapshot(request_snapshot)
            fields["requestSnapshot"] = json.dumps(request_snapshot, allow_nan=False)
        if source_image_id is not None:
            fields["sourceImageId"] = source_image_id
        if password is not None:
            fields["password"] = password

        prepared = prepare_upload(source, content_type=input["contentType"])
        files: list[tuple[str, tuple[str | None, bytes, str]]] = [
            (key, (None, value.encode(), "text/plain")) for key, value in fields.items()
        ]
        files.append(("file", (prepared.filename, prepared.data, prepared.content_type)))
        return self._http.request_multipart_json(
            "POST", self._url("tools", "artifacts"), files=files, upload_length=prepared.byte_length
        ).data
