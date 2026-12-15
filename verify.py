"""Check that the distributable packages match the visible sources."""
from pathlib import Path
from zipfile import ZipFile
import json

root = Path(__file__).resolve().parent
packages = list(root.glob("mentors/*/chatgpt"))
assert packages, "No ChatGPT packages found"
for folder in packages:
    slug = folder.parent.name
    manifest = json.loads((folder / "plugin.json").read_text(encoding="utf-8"))
    archive = folder / (manifest["name"] + ".zip")
    files = {p.relative_to(folder).as_posix(): p.read_bytes()
             for p in folder.rglob("*") if p.is_file() and p != archive}
    assert f"skills/{slug}/SKILL.md" in files
    with ZipFile(archive) as z:
        assert z.testzip() is None
        assert sorted(z.namelist()) == sorted(files), archive
        for name, content in files.items():
            assert z.read(name) == content, name
    print("OK", slug, manifest["version"])
