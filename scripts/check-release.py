"""Validate the SDK's independent SemVer, version constants and release metadata."""
import hashlib
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'pyproject.toml'
MANIFEST_PATTERN = '^version\\s*=\\s*"([^"]+)"'
CONSTANT = 'src/imazeo/version.py'
CONSTANT_PATTERN = 'SDK_VERSION[^=]*=\\s*"([^"]+)"'

version = re.search(MANIFEST_PATTERN, (ROOT / MANIFEST).read_text(), re.MULTILINE).group(1)
constant = re.search(CONSTANT_PATTERN, (ROOT / CONSTANT).read_text()).group(1)
assert re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?", version), "Invalid SemVer"
assert version == constant, "Package metadata and SDK User-Agent version disagree"
pkg_path = ROOT / "package.json"
if pkg_path.is_file():
    pkg_version = re.search(r'"version"\s*:\s*"([^"]+)"', pkg_path.read_text()).group(1)
    assert pkg_version == version, "package.json version and pyproject.toml version disagree"
meta = json.loads((ROOT / "openapi/contract-meta.json").read_text(encoding="utf-8"))
snapshot = (ROOT / "openapi/backend.json").read_text(encoding="utf-8").encode("utf-8")
assert meta["sdkVersion"] == version, "Contract metadata and SDK version disagree"
assert meta["generatedFromBackend"]["sha256"] == hashlib.sha256(snapshot).hexdigest(), "Contract hash mismatch"
assert meta["supportedApiVersions"] == [meta["defaultApiVersion"]] == ["v1"], "Review API compatibility"
if os.environ.get("GITHUB_REF_TYPE") == "tag":
    assert os.environ.get("GITHUB_REF_NAME") == "v" + version, "Tag and SDK version disagree"
for required in ("LICENSE", "README.md", "GUIDE.md", "CHANGELOG.md", "src/imazeo/py.typed"):
    assert (ROOT / required).is_file(), "Missing package document: " + required
assert "MIT License" in (ROOT / "LICENSE").read_text(), "Review SDK licensing"
print("SDK release metadata valid:", version)
