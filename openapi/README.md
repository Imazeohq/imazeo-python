# Project API contract

[backend.json](backend.json) contains the project API-key operations exposed by the Python client, including key context discovery, the referenced schemas and the `X-API-Key` security scheme. See the [API reference](https://imazeo.com/docs/api-reference/) for endpoint behavior.

[contract-meta.json](contract-meta.json) records the SDK version, API compatibility, review date and SHA-256 of the UTF-8 snapshot with LF line endings.

## Refresh the snapshot

In a source checkout, run `node scripts/sync-contract.mjs` with the reviewed OpenAPI document path and its review date in `YYYY-MM-DD` format. Inspect the resulting diff for project scope, parameters, request fields, examples and media types. Verify the underlying controllers and validators before updating the public models and methods.

Run `python scripts/check-release.py` to check versions and the digest. Use `python -m pytest` to exercise requests against the snapshot, verify the declared kinds and check binary and JSON handling.
