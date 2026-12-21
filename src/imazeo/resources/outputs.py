from __future__ import annotations

from typing import Literal
from imazeo.api_types import OutputRow, OutputsSummary
from imazeo.types import Page
from imazeo.resources.project import ProjectResource


class OutputsResource(ProjectResource):
    def summary(self, scope: Literal['all', 'generated'] | None = None) -> OutputsSummary:
        url = self._url('outputs', 'summary', query={'scope': scope} if scope is not None else None)
        return self._http.request_json('GET', url).data

    def list(self, params: dict[str, object] | None = None) -> Page[OutputRow]:
        return self._page(('outputs',), params)
