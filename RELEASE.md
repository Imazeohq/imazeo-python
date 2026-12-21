# Publishing imazeo

The [Python repository](https://github.com/Imazeohq/imazeo-python) publishes [imazeo on PyPI](https://pypi.org/project/imazeo/). Node.js is used for release automation. The library uses Python and HTTPX at runtime.

## Verification

Review the public endpoint availability, [guide](GUIDE.md), examples, [contract snapshot](openapi/README.md) and [release history](CHANGELOG.md). In a clean checkout with development and build dependencies available, run the following checks.

```sh
python scripts/check-release.py
python -m pytest
python -m build
python scripts/check-dist.py
python -m twine check --strict dist/*
```

The distribution check verifies the wheel and source archive against the current package version. Inspect the file list and README rendering. Confirm [CI](.github/workflows/ci.yml) passes across the supported Python versions.

## Trusted Publishing

The PyPI publisher for `imazeo` uses owner `Imazeohq`, repository `imazeo-python` and workflow `publish.yml` with no GitHub environment. The workflow uses OIDC. Keep tokens out of the repository.

## Approved release

Use a clean, current `main` checkout with its upstream configured, release dependencies available and GitHub authentication set up. The following command starts an interactive release and can commit, tag, push and create a GitHub release.

```powershell
$env:RELEASE_MODE = "true"
npm run release
```

Review the SemVer choice before confirming. The version hook synchronizes `package.json`, `pyproject.toml`, `src/imazeo/version.py` and `openapi/contract-meta.json`. A `v`-prefixed version tag runs the [publication workflow](.github/workflows/publish.yml), which verifies metadata, tests the SDK, builds the distributions and uploads them to PyPI.

## Confirm publication

Match the PyPI version and distribution files to the Git tag. If a workflow fails, check which files already exist before retrying. Preserve published versions and use a new version for corrections.
