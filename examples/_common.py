"""Shared setup for the command-line examples."""

from __future__ import annotations

import argparse
import os
from collections.abc import Callable
from pathlib import Path

from imazeo import Imazeo, ImazeoError


def run(
    generate: Callable[[Imazeo, Path | None], dict[str, bytes]],
    outputs: tuple[str, ...],
    input_help: str | None = None,
) -> None:
    parser = argparse.ArgumentParser(description=generate.__doc__)
    if input_help:
        parser.add_argument("source", type=Path, help=input_help)
    args = parser.parse_args()
    key = os.environ.get("IMAZEO_API_KEY", "").strip()
    if not key:
        parser.error("Set IMAZEO_API_KEY in the server environment.")
    for name in outputs:
        if Path(name).exists():
            parser.error(f"Move {name} before running this example.")

    try:
        with Imazeo(api_key=key, project_id=os.environ.get("IMAZEO_PROJECT_ID")) as client:
            files = generate(client, getattr(args, "source", None))
        for name, data in files.items():
            with Path(name).open("xb") as output:
                output.write(data)
            print("Saved", name)
    except ImazeoError as error:
        raise SystemExit(
            f"Imazeo request failed ({error.code or error.status or 'network'}), "
            f"request ID {error.request_id or 'unavailable'}"
        ) from None
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from None
