from pathlib import Path
import json
from PIL import Image

root = Path(__file__).resolve().parents[1]
def read(path):
    return json.loads((root / path).read_text(encoding="utf-8"))

manifest = read("config/cover-production-manifest.json")
current = read("config/cover-preview-refinement-2026-12-24.json")
assert len(manifest) == current["completed"] == 166
assert len({r["id"] for r in manifest}) == len({r["path"] for r in manifest}) == 166
assert sum(r["render"] for r in manifest) == 71
prefix = "https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/"
for section in current["sections"]:
    records = [r for r in manifest if r["k"] == section["kind"]]
    folders = [f for hub in read(section["config"]) for f in hub["folders"]]
    assert len(records) == len(folders) == section["count"]
    assert {f["id"]: f["coverImageUrl"] for f in folders} == {r["id"]: prefix + r["path"] for r in records}
    if section["kind"] in ("movies", "series", "asia"):
        assert len({r["accent"] for r in records}) == len(records)
    for r in records:
        p = root / r["path"]
        with Image.open(p) as im:
            assert im.size == (1280, 720) and im.format == "WEBP", r["path"]
            im.verify()
        if not r["render"]:
            assert r["old"].startswith(prefix)
            assert p.read_bytes() == (root / r["old"][len(prefix):]).read_bytes(), r["path"]
print("166 covers, 7 sections, 71 new renders; all validated.")
