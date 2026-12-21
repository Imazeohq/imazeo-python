"""Upload an original image and return a WebP copy."""

from pathlib import Path

from imazeo import Imazeo
from _common import run


def generate(client: Imazeo, source: Path | None) -> dict[str, bytes]:
    """Store the original in the project and save the transformed image locally."""
    if source is None:
        raise ValueError("Provide an image file.")
    data = source.read_bytes()
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        mime = "image/png"
    elif data.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    else:
        raise ValueError("Choose a PNG or JPEG file.")
    image = client.images.upload(data, filename=source.name, content_type=mime)
    result = client.transforms.create({
        "imageId": image["_id"],
        "mode": "EPHEMERAL",
        "transform": {"width": 800, "format": "webp", "quality": 80},
    })
    return {"cover.webp": result.data}


if __name__ == "__main__":
    run(generate, ("cover.webp",), "PNG or JPEG image")
