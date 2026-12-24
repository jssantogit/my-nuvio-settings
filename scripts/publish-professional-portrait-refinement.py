"""Publish eight reviewed professional portrait refinements without changing the collection structure."""
import copy, hashlib, json, shutil
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
PREF="https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/"
OUT=ROOT/"covers/v2/epocas-paises-autores";DOC=ROOT/"docs/specials-production";REVIEW=ROOT/"docs/professional-portrait-refinement"
def read(path):return json.loads((ROOT/path).read_text())
def write(path,d):(ROOT/path).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
new=read("docs/professional-portrait-refinement/artwork.json");old=read("docs/specials-production/artwork.json")
new_map={r["id"]:r for r in new};assert len(new_map)==8 and set(new_map)=={r["id"] for r in old if r["layout"]=="editorial-cutout-portraits"}
cfg=read("config/collections-v2.json");before=copy.deepcopy(cfg);status=read("config/collections-v2-cover-status.json")
hub=next(h for h in cfg if h["id"]=="hub-specials")
for f in hub["folders"]:
 if f["id"] not in new_map:continue
 r=new_map[f["id"]];assert r["title"]==f["title"] and r["display_title"]==f["title"].replace(" ·","")
 assert r["title_separator"] is False and len(r["sources"])==r["portrait_count"]==2
 src=ROOT/r.pop("candidate_path");assert hashlib.sha256(src.read_bytes()).hexdigest()==r["sha256"]
 with Image.open(src) as im:assert im.format=="WEBP" and im.size==(1280,720)
 dest=OUT/(f["id"]+"-v3-editorial-cutout-portraits.webp");shutil.copyfile(src,dest)
 r["path"]=str(dest.relative_to(ROOT));r["reviewed_candidate_sha256"]=r["sha256"]
 f["coverImageUrl"]=PREF+r["path"]
 row=next(c for c in status if c["folder_id"]==f["id"]);assert row["status"]=="approved";row["url"]=f["coverImageUrl"]
changed=[]
for h1,h2 in zip(before,cfg):
 for f1,f2 in zip(h1["folders"],h2["folders"]):
  if f1!=f2:
   changed.append(f2["id"]);assert dict(f1,coverImageUrl=f2["coverImageUrl"])==f2
assert set(changed)==set(new_map)
write("config/collections-v2.json",cfg);write("config/collections-v2-cover-status.json",status)
write("docs/specials-production/artwork.json",[new_map.get(r["id"],r) for r in old])
for i in (1,2):shutil.copyfile(REVIEW/f"contact-{i}.jpg",DOC/f"autores-{i}.jpg")
p=DOC/"README.md";p.write_text(p.read_text().replace("8 grupos com 24 retratos reais recortados por segmentação","8 grupos com 16 retratos reais recortados por segmentação")+"\nRefinamento V3: oito capas de profissionais sem pontos separadores no texto renderizado, dois retratos maiores com espaço entre os rostos, fontes reais alternativas e matting de cabelo/roupa revisado em tamanho ampliado. Os títulos e consultas da configuração continuam originais.\n")
