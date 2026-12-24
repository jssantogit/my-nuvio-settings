"""Publish the manually inspected alternative stills; preserve all other cover bytes."""
import hashlib,json,math,shutil
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/"docs/collections-v2-editorial";CAND=DOC/"refinement-candidates"
read=lambda p:json.loads(p.read_text())
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n")
selection=read(DOC/"selected-refinements.json")
candidates={(r["id"],r["candidate"]):r for r in read(CAND/"manifest.json")}
manifest=read(DOC/"artwork.json");before={r["id"]:r["sha256"] for r in manifest}
for i,r in enumerate(manifest):
 id=r["id"];dest=ROOT/r["path"]
 assert hashlib.sha256(dest.read_bytes()).hexdigest()==r["sha256"]
 if id not in selection:continue
 c=candidates[(id,selection[id])];src=ROOT/c["path"]
 assert hashlib.sha256(src.read_bytes()).hexdigest()==c["sha256"] and c["title"]==r["title"]
 with Image.open(src) as im:assert im.size==(1280,720) and im.format=="WEBP";im.verify()
 shutil.copyfile(src,dest)
 manifest[i]={k:v for k,v in c.items() if k not in ("candidate","face_score")} | {"path":r["path"],"visual_review":{"candidate":selection[id],"candidate_asset":c["path"],"previous_sha256":r["sha256"]}}
assert set(selection)<={r["id"] for r in manifest}
assert all(r["sha256"]==before[r["id"]] for r in manifest if r["id"] not in selection)
write(DOC/"artwork.json",manifest)
cfg=read(ROOT/"config/collections-v2.json")
prefix="https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/"
for hid in ["hub-movies","hub-series","hub-discover"]:
 hub=next(h for h in cfg if h["id"]==hid);rows=hub["folders"]
 grid=Image.new("RGB",(990,math.ceil(len(rows)/2)*270+(math.ceil(len(rows)/2)+1)*10),(9,10,12))
 for i,f in enumerate(rows):
  assert f["coverImageUrl"].startswith(prefix),f["id"]
  path=ROOT/f["coverImageUrl"][len(prefix):]
  with Image.open(path) as im:grid.paste(im.resize((480,270),Image.Resampling.LANCZOS),(10+i%2*490,10+i//2*280))
 grid.save(DOC/(hid+".jpg"),quality=92,optimize=True)
r=next(r for r in manifest if r["id"]=="docs-recent")
grid=Image.new("RGB",(500,290),(9,10,12))
with Image.open(ROOT/r["path"]) as im:grid.paste(im.resize((480,270),Image.Resampling.LANCZOS),(10,10))
grid.save(DOC/"hub-documentaries.jpg",quality=92,optimize=True)
print("Published",len(selection),"manually reviewed refinements with no source or config change.")
