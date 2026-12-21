"""Render a printable inventory report using embedded HTML and CSS."""

from pathlib import Path

from imazeo import BinaryResult, Imazeo
from _common import run


def generate(client: Imazeo, source: Path | None) -> dict[str, bytes]:
    """Create an A4 PDF from an HTML table."""
    report = client.pdf.from_html({
        "paperSize": "A4",
        "marginTop": 18,
        "html": """<!doctype html>
        <html lang="en">
        <head><meta charset="utf-8"><title>Print stock</title></head>
        <body>
          <h1>Print stock</h1>
          <table>
            <thead><tr><th>Paper</th><th>Sheets on hand</th></tr></thead>
            <tbody>
              <tr><td>A4 matte</td><td>320</td></tr>
              <tr><td>A3 gloss</td><td>150</td></tr>
            </tbody>
          </table>
        </body>
        </html>""",
        "css": """
        body { font: 12pt sans-serif; color: #152746; }
        table { width: 100%; border-collapse: collapse; }
        th, td { text-align: left; padding: 8pt; border-bottom: 1pt solid #b9c7da; }
        th:last-child, td:last-child { text-align: right; }
        """,
    })
    if not isinstance(report, BinaryResult):
        raise ValueError("Expected PDF bytes.")
    return {"inventory.pdf": report.data}


if __name__ == "__main__":
    run(generate, ("inventory.pdf",))
