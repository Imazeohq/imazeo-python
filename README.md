# Imazeo Python SDK

[![PyPI version](https://img.shields.io/pypi/v/imazeo)](https://pypi.org/project/imazeo/)
[![Python versions on PyPI](https://img.shields.io/pypi/pyversions/imazeo)](https://pypi.org/project/imazeo/)
[![SDK verification](https://github.com/Imazeohq/imazeo-python/actions/workflows/ci.yml/badge.svg)](https://github.com/Imazeohq/imazeo-python/actions/workflows/ci.yml)
[![License](https://img.shields.io/pypi/l/imazeo)](https://github.com/Imazeohq/imazeo-python/blob/main/LICENSE)

Use Imazeo from a Python server to transform images, process PDFs, convert documents, capture websites, generate QR codes and barcodes, and manage saved files.

[SDK documentation](https://imazeo.com/docs/sdks/) · [Integration guide](https://github.com/Imazeohq/imazeo-python/blob/main/GUIDE.md) · [API reference](https://imazeo.com/docs/api-reference/) · [Source and examples](https://github.com/Imazeohq/imazeo-python)

## Install

Use Python 3.10 or later.

```sh
python -m pip install imazeo
```

Create a [project API key](https://imazeo.com/docs/authentication/) and store it in your server environment as `IMAZEO_API_KEY`. Keep keys out of client applications, source control and logs.

## Create a QR code

This script writes a PNG to the current directory. Use an unused output name before running it. Processing can consume project credits.

```python
import os
from pathlib import Path

from imazeo import Imazeo

output = Path("docs.png")
if output.exists():
    raise FileExistsError(output)

with Imazeo(api_key=os.environ["IMAZEO_API_KEY"]) as client:
    qr = client.qr.generate({
        "content": "https://imazeo.com/docs/",
        "format": "png",
        "size": 384,
    })

with output.open("xb") as stream:
    stream.write(qr.data)
```

The synchronous client uses HTTPX and sends `X-API-Key` to `https://api.imazeo.com` over API `v1`. It resolves the key's project on first use and caches the ID for that client. Supply `project_id` if you already know it.

## Choose a resource

| Goal | Client resource |
| --- | --- |
| Upload originals, resize images and retrieve cached results | `images`, `transforms` |
| Inspect documents, work with pages and create PDFs | `pdf` |
| Generate static codes and manage editable QR destinations | `qr`, `barcodes`, `dynamic_codes` |
| Run Office or website image jobs | `conversions` |
| Estimate costs and recover interrupted operations | `credits`, `operations` |
| Save and retrieve generated files | `artifacts`, `outputs` |

For version-specific methods and examples, use the `GUIDE.md` bundled with your installed package. To print it from Python, run `from importlib.resources import files` followed by `print(files("imazeo").joinpath("GUIDE.md").read_text(encoding="utf-8"))`.

## Handling failures

Catch `imazeo.ImazeoError` to inspect `status`, `code` and `request_id`. Network failures may lack an HTTP status. Include the request ID when reporting a failure and omit credentials, customer data and private URLs. See [API errors](https://imazeo.com/docs/errors/).

## License

[MIT](https://github.com/Imazeohq/imazeo-python/blob/main/LICENSE)
