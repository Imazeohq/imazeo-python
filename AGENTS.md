# Imazeo Python SDK maintenance

This repository ships the independent [imazeo package](https://pypi.org/project/imazeo/). Keep it scoped to project API keys on API v1. Customer sessions and administrative endpoints are outside the client.

- Review the [contract](openapi/README.md), controllers and validators together. Preserve Python 3.10 compatibility, existing method signatures, snake_case keyword arguments and API field names in dictionaries.
- Keep credentials and uploaded contents out of URLs and error output. Use HTTPX mock transports for tests. Check multipart field names, order, counts and file bytes.
- Update the [integration guide](GUIDE.md), examples, public type exports and tests alongside behavior changes. Run the [package checks](RELEASE.md#verification).
- Keep [release history](CHANGELOG.md) tied to published PyPI distributions. Obtain maintainer approval before tagging or publishing. Keep registry credentials out of the repository.
