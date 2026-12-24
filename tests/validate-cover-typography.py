from pathlib import Path
import json
from PIL import Image

root = Path(__file__).resolve().parents[1]
def read(path):
    return json.loads((root / path).read_text(encoding="utf-8"))

current = read("config/cover-preview-current.json")
manifest = read(current["manifest"])
previous = {r["id"]:r for r in read("config/cover-production-manifest.json")}
assert current["typography"] == {"family":"DejaVu Sans Bold","basePx":68}
assert len(manifest) == current["completed"] == 166
assert len({r["id"] for r in manifest}) == len({r["path"] for r in manifest}) == 166
assert sum(r["typography_render"] for r in manifest) == 110
assert all(r["font_px"] == 68 for r in manifest)
prefix = "https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/"
for section in current["sections"]:
    records = [r for r in manifest if r["k"] == section["kind"]]
    folders = [f for hub in read(section["config"]) for f in hub["folders"]]
    assert len(records) == len(folders) == section["count"]
    assert {f["id"]:f["coverImageUrl"] for f in folders} == {r["id"]:prefix+r["path"] for r in records}
    for r in records:
        prior=previous[r["id"]]
        assert r["previous_path"] == prior["path"]
        assert r["title"] == prior["title"] and r["accent"] == prior["accent"] and r["k"] == prior["k"]
        assert (root/r["previous_path"]).is_file()
        if r["typography_render"]:
            assert r["path"] == r["previous_path"].removesuffix(".webp")+"-type68.webp"
        else:
            assert r["path"] == r["previous_path"]
        with Image.open(root/r["path"]) as im:
            assert im.size==(1280,720) and im.format=="WEBP",r["path"]
            im.verify()
print("166 current covers: 110 standardized renders, 56 original 68px covers. All seven sections validated.")
