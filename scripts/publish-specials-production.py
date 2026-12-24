"""Publish reviewed 34 Specials candidate WebPs without rerendering; verify config integrity."""
import collections, copy, hashlib, json, shutil
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
CAND=ROOT/"docs/specials-final-candidates";DOC=ROOT/"docs/specials-production";OUT=ROOT/"covers/v2/epocas-paises-autores"
DOC.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
PREFIX="https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/"
def read(p):return json.loads((ROOT/p).read_text())
def write(p,d):(ROOT/p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
manifest=read("docs/specials-final-candidates/artwork.json")
assert len(manifest)==34 and len({r["id"] for r in manifest})==34
assert collections.Counter(r["layout"] for r in manifest)=={"central-decade-numerals":9,"national-flag-atlas":9,"regional-real-flags":7,"editorial-cutout-portraits":8,"awards-laurel":1}
cfg=read("config/collections-v2.json");before=copy.deepcopy(cfg);status=read("config/collections-v2-cover-status.json")
hub=next(h for h in cfg if h["id"]=="hub-specials");by_id={r["id"]:r for r in manifest}
assert {f["id"] for f in hub["folders"]}==set(by_id)
for f in hub["folders"]:
 r=by_id[f["id"]];assert f["title"]==r["title"]
 src=ROOT/r["candidate_path"];assert hashlib.sha256(src.read_bytes()).hexdigest()==r["sha256"]
 with Image.open(src) as im:assert im.size==(1280,720) and im.format=="WEBP"
 dest=OUT/f"{f['id']}-v2-{r['layout']}.webp";shutil.copyfile(src,dest);r["path"]=str(dest.relative_to(ROOT))
 r["reviewed_candidate_sha256"]=r["sha256"];del r["candidate_path"]
 f["coverImageUrl"]=PREFIX+r["path"];f["hideTitle"]=True
 row=next(x for x in status if x["folder_id"]==f["id"]);assert row["title"]==f["title"];row.update(status="approved",url=f["coverImageUrl"])
def strip(data):
 data=copy.deepcopy(data)
 for h in data:
  for f in h["folders"]:
   f.pop("coverImageUrl",None);f.pop("hideTitle",None)
 return data
assert strip(cfg)==strip(before)
summary={"total":len(status),"counts":dict(collections.Counter(r["status"] for r in status)),"sections":[{"id":h["id"],"title":h["title"],"counts":dict(collections.Counter(r["status"] for r in status if r["section_id"]==h["id"]))} for h in cfg]}
assert summary["total"]==337 and summary["counts"]=={"approved":337}
write("config/collections-v2.json",cfg);write("config/collections-v2-cover-status.json",status);write("config/collections-v2-cover-summary.json",summary)
write("docs/specials-production/artwork.json",manifest)
for p in CAND.glob("*.jpg"):shutil.copyfile(p,DOC/p.name)
(DOC/"README.md").write_text("# Épocas, Países e Autores — produção aprovada\n\n34 capas finais: 9 décadas sem título adicional, números centralizados preenchidos por arte real; 9 países com bandeiras autênticas recortadas no contorno Natural Earth, 7 regiões com bandeiras reais dos países efetivamente catalogados; 8 grupos com 24 retratos reais recortados por segmentação, posicionados até a margem inferior direita; 1 premiação em louros. Imagens revisadas internamente, fontes e hashes registrados. Tipografia 68 px nos títulos convencionais. Todas as 337 capas da V2 aprovadas. Taxonomia e consultas intactas.\n")
