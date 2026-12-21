"""Add page numbers and save the optional preview image."""

from pathlib import Path

from imazeo import Imazeo, PdfPreview
from _common import run


def generate(client: Imazeo, source: Path | None) -> dict[str, bytes]:
    """Number PDF pages and write the complete PDF and its preview."""
    if source is None:
        raise ValueError("Provide a PDF file.")
    result = client.pdf.page_numbers(
        source.read_bytes(), number_format="page-of-total", position="bottom-center", preview=True
    )
    if not isinstance(result, PdfPreview):
        raise ValueError("Expected a PDF preview.")
    files = {"numbered.pdf": result.pdf}
    if result.first_page is not None:
        files["preview.png"] = result.first_page
    return files


if __name__ == "__main__":
    run(generate, ("numbered.pdf", "preview.png"), "PDF document")
