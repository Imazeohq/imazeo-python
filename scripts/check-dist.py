"""Verify the wheel and source archive without installing the package."""

import json
import tarfile
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
version = json.loads((root / "package.json").read_text(encoding="utf-8"))["version"]
stem = f"imazeo-{version}"
dist = root / "dist"
shared = {
    "GUIDE.md": root / "GUIDE.md",
    **{f"examples/{p.name}": p for p in (root / "examples").glob("*.py")},
    "openapi/backend.json": root / "openapi/backend.json",
    "openapi/contract-meta.json": root / "openapi/contract-meta.json",
}
package = root / "src/imazeo"
sources = {p.relative_to(package).as_posix(): p for p in package.rglob("*.py")}
sources["py.typed"] = package / "py.typed"

with zipfile.ZipFile(dist / f"{stem}-py3-none-any.whl") as wheel:
    for name, source in {**sources, **shared}.items():
        assert wheel.read(f"imazeo/{name}") == source.read_bytes(), name
    assert wheel.read(f"{stem}.dist-info/licenses/LICENSE") == (root / "LICENSE").read_bytes()
    for path in wheel.namelist():
        assert path.startswith(("imazeo/", f"{stem}.dist-info/")), path
        assert not path.endswith((".pyc", ".env", ".pypirc")), path

with tarfile.open(dist / f"{stem}.tar.gz") as archive:
    paths = set(archive.getnames())
    for name in [*shared, "pyproject.toml", "README.md", "LICENSE", "CHANGELOG.md"]:
        assert f"{stem}/{name}" in paths, name
    for name in sources:
        assert f"{stem}/src/imazeo/{name}" in paths, name
    for folder in ["examples", "tests"]:
        for path in (root / folder).glob("*.py"):
            assert f"{stem}/{folder}/{path.name}" in paths, path

print("Verified wheel and source archive for", stem)
