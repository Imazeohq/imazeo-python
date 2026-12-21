"""Generate a QR code for the Imazeo documentation."""

from pathlib import Path

from imazeo import Imazeo
from _common import run


def generate(client: Imazeo, source: Path | None) -> dict[str, bytes]:
    """Generate a PNG QR code."""
    qr = client.qr.generate({"content": "https://imazeo.com/docs/", "size": 384, "format": "png"})
    return {"docs.png": qr.data}


if __name__ == "__main__":
    run(generate, ("docs.png",))
