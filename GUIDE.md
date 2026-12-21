# Imazeo Python integration guide

Use this guide with the SDK in the same package or Git tag. Find the installed version with `python -m pip show imazeo`. The [API reference](https://imazeo.com/docs/api-reference/) gives endpoint limits and the [authentication guide](https://imazeo.com/docs/authentication/) explains project keys.

## Client setup

Set `IMAZEO_API_KEY` in the server environment. Reuse a client across requests for the same key. A context manager closes the HTTP client the SDK creates. If you pass your own `http_client`, you retain ownership of it. Requests refuse redirects.

```python
import os

from imazeo import Imazeo, PageParams

with Imazeo(api_key=os.environ["IMAZEO_API_KEY"]) as client:
    page = client.images.list(PageParams(page=1, limit=10))
    print(page.total, "originals in this project")
```

Resource names and Python keyword arguments use snake case. Request and response dictionaries keep API keys such as `imageId` and `paperSize`. Pass bytes, a bytearray, a memoryview or `UploadFile(data, filename, content_type)` for uploads. Use `Path.read_bytes()` to load a file. The client buffers requests and responses in memory.

## Run the examples

Run these commands from the source checkout with the corresponding package available. The examples use `IMAZEO_API_KEY` and optionally `IMAZEO_PROJECT_ID`. Each sends real requests that can consume credits. Existing output files are preserved.

| Command | Input and result |
| --- | --- |
| [`python examples/qr.py`](examples/qr.py) | Save a QR code for the documentation as `docs.png`. |
| [`python examples/upload_transform.py field-notebook.png`](examples/upload_transform.py) | Use the [sample PNG](https://imazeo.com/examples/assets/field-notebook.png) or your own PNG or JPEG. The original remains stored in your project. Save the WebP copy as `cover.webp`. |
| [`python examples/pdf_pages.py delivery-note.pdf`](examples/pdf_pages.py) | Use the [two-page delivery note](https://imazeo.com/examples/assets/delivery-note.pdf) or your own PDF. Save `numbered.pdf` and, when available, `preview.png`. |
| [`python examples/html_report.py`](examples/html_report.py) | Render an HTML table with embedded CSS to `inventory.pdf`. |

## Images and codes

| Task | Methods and inputs |
| --- | --- |
| Manage originals | `images.upload` returns an image record. Use its `_id` with `images.get`, `download` or `delete`. Use `PageParams(q="cover")` for a filename prefix. |
| Transform | Supply `imageId` or a public `url` to `transforms.create`. Nest width, format and quality in `transform`. Mode `EPHEMERAL` returns bytes without a stored transformation. |
| Cache downloads | Pass the prior ETag as `if_none_match` to `transforms.download`. On HTTP 304, `not_modified` is true and `data` is empty. Reuse your cached bytes. |
| Generate codes | `qr.generate` accepts `content`. `barcodes.generate` requires `type` and `content`. Both support PNG and SVG. Barcode types include `code128`, `code39`, `ean13`, `ean8`, `upca` and `itf14`. |
| Create an editable QR code | Check `dynamic_codes.capabilities()`. Pass a name, destination and UUIDv4 `idempotency_key` to `dynamic_codes.create`. Encode the returned `redirectUrl` in the QR code. |
| Edit and measure | Call `dynamic_codes.update` with the code ID, current `expectedRevision` and changes, and a fresh UUIDv4. Saved `qrOptions.content` must encode the redirect URL. Keep `analytics` results and `export_analytics` CSV bytes private. |

## PDF tools

Call these methods on `client.pdf`. Page and source numbers start at one.

| Task | Methods | Controls and results |
| --- | --- | --- |
| Inspect | `info`, `metadata_source`, `form_fields_source` | Read dimensions, optional rotation and inspection details, metadata and form controls. Check each field's `editable` flag, reason and options. |
| Render and extract | `render`, `extract` | Pass an options dictionary with `pages` or both `rangeStart` and `rangeEnd`. Rendering defaults to the first page and also accepts `{"all": True}`. Extraction returns PDF bytes. |
| Rearrange | `merge`, `thumbnails`, `organize` | Pass files in order. Each entry in `layout` specifies a `page`, a `rotation` of 0, 90, 180 or 270 and an optional `source` defaulting to 1. Thumbnail entries can be null. |
| Split | `split` | Omit `ranges` for individual pages or pass a selection such as `"1-3,5"`. Each item in `parts` contains `start`, `end` and a base64 `pdf`. |
| Extract content | `text`, `images` | Optionally specify `ranges`. Decode `result.data` as UTF-8 for text. Each item in `images` includes page, dimensions and base64 `png`. |
| Edit metadata | `metadata` | Set `title`, `author`, `subject` or `keywords`. Omit unchanged properties or send empty strings to clear them. |
| Fill a form | `form_fields` | Pass a list of changes with `name` and `value`. Use strings, booleans or lists of export values as appropriate. Use `None` to clear a single dropdown or list choice. |
| Optimize | `compress`, `flatten`, `repair` | Compression `level` accepts `lossless`, `balanced` or `strong`. Flatten `target` accepts `forms`, `annotations` or `both`. |
| Recognize text or archive | `ocr`, `pdfa` | OCR accepts `language` of `eng`, `spa` or `fra`, `recognition_quality` of `standard` or `high` and optional `ranges`. Choose PDF/A `part` 1, 2 or 3. |
| Mark pages | `watermark`, `page_numbers` | Pass `text` or an `image` upload. Opacity is a percentage from 1 to 100. Page numbering accepts `number_format` of `number`, `page` or `page-of-total`. |
| Crop or resize | `crop_source`, `crop`, `resize` | Pass `crop_box` with four edges. Use `page_size` of `A4` or `Letter` with optional orientation, or `custom` with `width_mm` and `height_mm`. Choose `fit`, `fill` or `stretch` for `scaling`. |
| Redact | `redact_source`, `redact` | Inspect the selected page, then pass `boxes` with a `page` and four edges each. Review the exported PDF. |
| Manage passwords | `protect`, `unlock` | Pass the password as the second argument. Restricted PDFs require the owner password to unlock. |

For crop and redaction, inspect the desired `page` first. Measure `left`, `top`, `right` and `bottom` as integer thousandths of the displayed page from the top left. Cropping changes the visible area. Use redaction to remove sensitive content.

### Read rendered pages and previews

A single rendered page returns a `BinaryResult`. Multiple pages return `PdfMultiPageResult`. Iterate over `result.pages` and decode each image with `base64.b64decode(page["data"], validate=True)`.

For metadata, forms, OCR, PDF/A, flattening, repair, watermarking, numbering, cropping, resizing and redaction, set `preview=True` to get a `PdfPreview`. Its `pdf` contains the complete PDF bytes, and `first_page` contains PNG bytes or `None`. Inspect `page_count`, `request_id` and the optional `preview_page_number`. Without preview, use `BinaryResult.data`.

## Direct conversions

| Method | Input |
| --- | --- |
| `pdf.from_html` | Supply `html` and optional `css`. |
| `pdf.from_website` | Supply a public `url` and optional `device`, `colorScheme` and `javascriptEnabled`. |
| `pdf.from_image` | Supply `imageId` or `url`. Put edits in `transform`. Omit format, quality and storage mode. |
| `pdf.from_office` | Pass `"docx"`, `"xlsx"` or `"pptx"`, then the file. Keep rendering controls under `source_options` and output settings under `pdf`. |
| `html.capture` | Render `html` and optional `css` directly to image bytes. Choose a capture mode and image format. |

Direct PDF conversions accept `paperSize`, `orientation`, margins in millimeters, `password` and `preview`. For HTML, website and image conversions, pass these in the input dictionary. HTML and website PDF inputs also accept `cssMedia`, `printBackground` and a nested `capture` selection.

```python
import os
from imazeo import Imazeo, PdfPreview

with Imazeo(api_key=os.environ["IMAZEO_API_KEY"]) as client:
    result = client.pdf.from_html({
        "html": "<h1>Print stock</h1><p>320 sheets of A4 matte paper</p>",
        "paperSize": "A4",
        "preview": True,
    })
    if isinstance(result, PdfPreview):
        print(result.page_count, "pages,", len(result.pdf), "bytes")
```

## Quotes and recovery

Use `credits.quote` with a `QuoteKind` and one unit except for `pdf.render`, where units equal the selected page count. For URL inputs to `image.transform` or `image.to-pdf`, set `remote` to true. Review `credits` and `expiresAt` on the quote before submission.

For priced requests, the keyword arguments `idempotency_key` and `quote_id` become `Idempotency-Key` and `X-Quote-ID`. Persist a UUIDv4 with the intended work and use a fresh key for changed input. The client does not automatically retry mutations.

If `replayEnabled` is true, recover interrupted processing through `operations.lookup` with the original `kind` and `key`. Check `operations.get` for availability and expiry. `operations.result` returns a `BinaryResult` or the unwrapped JSON data.

## Conversion jobs

Check `conversions.capabilities()` for available engines and limits. Office and website image jobs require a matching quote and UUIDv4. Use `docx.render`, `xlsx.render`, `pptx.render` or `website.capture` as appropriate.

The following example submits one website capture. It reads a UUIDv4 saved by your application in `IMAZEO_JOB_KEY` for this request.

```python
import os

from imazeo import Imazeo

job_key = os.environ["IMAZEO_JOB_KEY"]
with Imazeo(api_key=os.environ["IMAZEO_API_KEY"]) as client:
    quote = client.credits.quote({"kind": "website.capture", "units": 1})
    job = client.conversions.website(
        "https://imazeo.com/",
        {"mode": "viewport", "width": 1440, "height": 900, "format": "png"},
        idempotency_key=job_key,
        quote_id=quote["id"],
    )
    print(job["id"], job["status"])
```

Recover interrupted submissions through `conversions.lookup(job_key)`. Poll `conversions.get(job["id"])` with bounded backoff until `completed`, `failed` or `cancelled`. Use `cancel` to request cancellation. Call `download` for completed bytes or `save` to retain an artifact before expiry.

## Files and pagination

- Image, transform, dynamic code, output and artifact lists return a `Page` with `items`, `page`, `limit`, `total`, `pages` and `request_id`. Request each page explicitly. `conversions.list` returns a list of jobs.
- Use `outputs.summary("generated")` or `outputs.list({"scope": "generated"})` to filter generated files.
- To retain a result, pass its bytes and a dictionary containing `kind`, `displayName` and `contentType` to `artifacts.save`. Use the matching `ArtifactKind`. Save split PDFs individually as `pdf_split`, extracted PNGs as `pdf_images` and extracted text as `pdf_text` with `text/plain`.
- For `pdf_protect` and password-protected generated PDFs, pass `password` separately as a keyword argument. Keep secrets and file contents out of `request_snapshot`.
- Catch `ImazeoError` and inspect `status`, `code` and `request_id`. Correct validation, permission or credit issues before resubmitting. See [API errors](https://imazeo.com/docs/errors/).
