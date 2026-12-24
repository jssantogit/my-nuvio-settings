"""Refresh the eight approved 68px Spotlight covers from *current*, complete TMDB lists.
Stable live paths, authentic artwork only; atomic publication if all eight succeed.
"""
import collections, hashlib, importlib.util, json, math, os, tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageEnhance
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("spot",ROOT/"scripts/render-spotlight-tmdb.py");spot=importlib.util.module_from_spec(spec);spec.loader.exec_module(spot)
api=spot.TMDB(os.environ["TMDB_API_KEY"])
CFG=ROOT/"config/collections-v2.json";STATUS=ROOT/"config/collections-v2-cover-status.json";DOC=ROOT/"docs/spotlight-live";DOC.mkdir(parents=True,exist_ok=True)
OUT=ROOT/"covers/destaques";OUT.mkdir(exist_ok=True)
PREFIX="https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/"
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf";F=ImageFont.truetype(FONT,68)
CASCADE=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml")
LINES={"Seleção editorial":["Seleção","editorial"],"Em destaque":["Em destaque"],"Diretor em destaque":["Diretor em","destaque"],"Artista em destaque":["Artista em","destaque"],"Saga em destaque":["Saga em","destaque"],"Pulso cultural":["Pulso","cultural"],"Cinema de prestígio":["Cinema de","prestígio"],"Lendas do cinema":["Lendas","do cinema"],"Sessão nostalgia":["Sessão","nostalgia"]}
def read(p):return json.loads(p.read_text())
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n")
def identity(item):return (item.get("media_type") or "movie",item["id"])
def read_list(folder):
 source=folder["sources"][0];assert source["provider"]=="tmdb" and source["tmdbSourceType"]=="LIST"
 id=int(source["tmdbId"]);data=api.get(f"list/{id}",language="pt-BR",page=1)
 first=list(data.get("items",[]));pages=data.get("total_pages") or 1;assert 1<=pages<=50,(id,pages)
 items=list(first)
 for page in range(2,pages+1):
  p=api.get(f"list/{id}",language="pt-BR",page=page);items+=p.get("items",[])
 items={identity(i):i for i in items if i.get("id") and identity(i)[0] in ("movie","tv")}
 assert items and (len(items)>=min(data.get("item_count",len(items)),pages*20) or len(items)>=data.get("item_count",len(items))-2), (id,len(items),data.get("item_count"))
 fingerprint=hashlib.sha256(json.dumps(sorted(items),separators=(",",":")).encode()).hexdigest()
 ranked=sorted([i for i in first if i.get("id") and identity(i) in items],key=lambda i:(i.get("vote_average") or 0,(i.get("release_date") or i.get("first_air_date") or "")[:4]),reverse=True)
 return id,data.get("name"),fingerprint,items,ranked
def actor_or_director(items,role):
 appearances=collections.defaultdict(set);details={}
 for item in items[:12]:
  typ,ident=identity(item);credits=api.get(f"{typ}/{ident}/credits",language="pt-BR")
  people=[p for p in credits.get("crew",[]) if p.get("job")=="Director"] if role=="director" else credits.get("cast",[])[:8]
  for p in people:
   if p.get("profile_path") and p.get("id"):
    appearances[p["id"]].add(f"{typ}:{ident}");details[p["id"]]=p
 winners=sorted(appearances,key=lambda x:(-len(appearances[x]),x))
 if not winners or len(appearances[winners[0]])<2 or len(winners)>1 and len(appearances[winners[0]])==len(appearances[winners[1]]):return None
 pid=winners[0];p=details[pid]
 return {"type":"person","id":pid,"name":p["name"],"path":p["profile_path"],"role":role,"credited_work_ids":sorted(appearances[pid])}
def face(p):
 g=cv2.cvtColor(np.asarray(p),cv2.COLOR_RGB2GRAY)
 found=CASCADE.detectMultiScale(g,scaleFactor=1.10,minNeighbors=4,minSize=(max(35,p.width//15),max(35,p.width//15)))
 if not len(found):return None
 return tuple(int(x) for x in max(found,key=lambda b:b[2]*b[3]))
def crop_photo(p,person):
 outw,outh=742,720;scale=max(outw/p.width,outh/p.height);cw,ch=outw/scale,outh/scale
 b=face(p);ox=max(0,(p.width-cw)*(.62 if not person else .5));oy=max(0,(p.height-ch)*(.44 if not person else .27))
 if b:
  fx,fy,fw,fh=b
  ox=max(0,min(p.width-cw,fx+fw/2-cw*.64));oy=max(0,min(p.height-ch,fy+fh/2-ch*.43))
 cx=ox/(p.width-cw) if p.width>cw+.01 else .5;cy=oy/(p.height-ch) if p.height>ch+.01 else .5
 im=ImageOps.fit(p,(outw,outh),Image.Resampling.LANCZOS,centering=(cx,cy))
 fade=265
 if b:fade=max(30,min(fade,round((b[0]-ox)*scale-16)))
 return im,[round(cx,4),round(cy,4)],fade,b
def choose(folder,items,ranked,used):
 ident=folder["id"];role={"spotlight-diretor-em-destaque":"director","spotlight-artista-em-destaque":"actor","spotlight-lendas-do-cinema":"actor"}.get(ident)
 if role:
  person=actor_or_director(ranked,role)
  if person and ("person",person["id"]) not in used:
   try:p=api.art(person["path"]);return p,person
   except RuntimeError:pass
 # For performer/saga covers, prefer authentic stills with a clearly detected
 # face. Keep artworks unique even when current external lists overlap.
 wants_face=ident in ("spotlight-artista-em-destaque","spotlight-saga-em-destaque","spotlight-em-destaque")
 fallback=None;seen=set()
 for rank,item in enumerate(ranked+[i for i in items.values() if i not in ranked]):
  typ,id=identity(item)
  if (typ,id) in used:continue
  paths=[item.get("backdrop_path") or item.get("poster_path")]
  if wants_face and rank<6:
   try:
    bs=api.get(f"{typ}/{id}/images",include_image_language="null").get("backdrops",[])
    paths.extend(x["file_path"] for x in sorted(bs,key=lambda v:(v.get("vote_count",0),v.get("width",0)),reverse=True)[:3] if x.get("iso_639_1") is None and x.get("width",0)>=960)
   except RuntimeError:pass
  for path in paths:
   if not path or path in seen:continue
   seen.add(path)
   try:p=api.art(path)
   except RuntimeError:continue
   asset={"type":typ,"id":id,"name":item.get("title") or item.get("name"),"path":path}
   if fallback is None:fallback=(p,asset)
   if not wants_face or face(p):return p,asset
  if wants_face and rank>=6 and fallback:break
 if fallback:return fallback
 raise RuntimeError("No distinct, authentic list artwork for "+ident)
def compose(folder,p,asset):
 ident=folder["id"];base=spot.base_gradient(spot.STYLES[ident][1]);img,centering,fade,b=crop_photo(p,asset["type"]=="person")
 img=ImageEnhance.Brightness(img).enhance(.80 if asset["type"]=="person" else .84)
 def smooth(x):x=min(1.,max(0.,x));return x*x*(3-2*x)
 mask=Image.new("L",(742,1));mask.putdata([round(255*smooth(x/fade)) for x in range(742)])
 base.paste(img,(538,0),mask.resize(img.size))
 ld=ImageDraw.Draw(base);lines=LINES[folder["title"]];text="\n".join(lines);gap=8
 bounds=ld.multiline_textbbox((0,0),text,font=F,spacing=gap);assert bounds[2]-bounds[0]<=530
 ld.multiline_text((75-bounds[0],round((720-(bounds[3]-bounds[1]))/2-bounds[1])),text,font=F,spacing=gap,fill=(246,243,239))
 return base,centering,fade,b
def main():
 cfg=read(CFG);status=read(STATUS);before={f["id"]:f["coverImageUrl"] for h in cfg for f in h["folders"]};folders=next(h for h in cfg if h["id"]=="hub-spotlight")["folders"]
 assert len(folders)==8 and {f["id"] for f in folders}==set(spot.STYLES)
 old={r["id"]:r for r in read(DOC/"artwork.json")} if (DOC/"artwork.json").exists() else {}
 manifest=[];rendered=[];used=set()
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp)
  for folder in folders:
   id=folder["id"];lid,name,fp,items,ranked=read_list(folder);dest=OUT/(id+"-v4-type68-live.webp");path=str(dest.relative_to(ROOT))
   prev=old.get(id)
   if prev and prev.get("title")==folder["title"] and prev.get("selection_revision")==2 and (prev["source"]["type"],prev["source"]["id"]) not in used and prev["list_fingerprint"]==fp and dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest()==prev["sha256"]:
    manifest.append(prev);used.add((prev['source']['type'],prev['source']['id']));continue
   p,asset=choose(folder,items,ranked,used);used.add((asset['type'],asset['id']));im,cx,fade,fb=compose(folder,p,asset)
   file=tmp/dest.name;im.save(file,"WEBP",quality=93,method=5)
   with Image.open(file) as ch:assert ch.size==(1280,720) and ch.format=="WEBP";ch.verify()
   if asset["type"]=="person":assert all((s.split(":")[0],int(s.split(":")[1])) in items for s in asset["credited_work_ids"])
   else:assert (asset["type"],asset["id"]) in items
   manifest.append({"id":id,"title":folder["title"],"path":path,"layout":"spotlight-live-typography","font_px":68,"dimensions":[1280,720],"list_id":lid,"list_name":name,"list_fingerprint":fp,"list_count":len(items),"selection_revision":2,"source":asset,"crop_center":cx,"fade_px":fade,"source_face":list(fb) if fb else None,"sha256":hashlib.sha256(file.read_bytes()).hexdigest()})
   rendered.append((file,dest));print(folder["title"],lid,asset["name"],flush=True)
  assert len(manifest)==8 and len(used)==8
  # Stage all eight before replacing actual live assets; never publish a partial batch.
  for src,dest in rendered:os.replace(src,dest)
 for f,r in zip(folders,manifest):
  assert f["id"]==r["id"];f["coverImageUrl"]=PREFIX+r["path"]
  sr=next(s for s in status if s["folder_id"]==f["id"]);sr["url"]=f["coverImageUrl"]
 assert all(f["coverImageUrl"]==before[f["id"]] for h in cfg for f in h["folders"] if h["id"]!="hub-spotlight")
 write(CFG,cfg);write(STATUS,status);write(DOC/"artwork.json",manifest)
 grid=Image.new("RGB",(2*640+3*10,4*360+5*10),(9,10,12))
 for i,r in enumerate(manifest):
  with Image.open(ROOT/r["path"]) as p:grid.paste(p.resize((640,360),Image.Resampling.LANCZOS),(10+i%2*650,10+i//2*370))
 grid.save(DOC/"preview.jpg",quality=90,optimize=True)
 print("Spotlight live:",len(rendered),"updated,",len(manifest)-len(rendered),"unchanged")
if __name__=="__main__":main()
