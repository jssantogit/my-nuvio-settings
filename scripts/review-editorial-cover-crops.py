"""Targeted visual QA: alternative authentic stills for six imperfect cards."""
import json,hashlib,math,os
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[1]
# Reuse exactly the production layout helpers, deliberately not its batch body.
source=ROOT/"scripts/render-editorial-covers.py"
namespace={"__file__":str(source),"__name__":"editorial_helpers"}
exec(compile(source.read_text().split("manifest=[];checks=[]")[0],str(source),"exec"),namespace)
api=namespace["api"];query=namespace["query"];face=namespace["face"];background=namespace["background"];footer=namespace["footer"];transmission=namespace["transmission"];Folders=namespace["Folders"]
PLAN={p["id"]:p for p in namespace["P"]["folders"]}
DOC=ROOT/"docs/collections-v2-editorial/refinement-candidates";DOC.mkdir(parents=True,exist_ok=True)
targets={
 "movies-streaming-recent":[1623160,1559982,1620662,1092934,1515392],
 "movies-top-rated":[278,238,389,240],
 "movies-upcoming":[1177369,1440769,1492198,1147572,1372443,1540936,1600653],
 "series-streaming-recent":[289729,256726,331480,338215,336108,283220],
 "series-top-rated":[1396,60059,87108,219246],
 "docs-recent":[1811599,1841173,1732479,1831555,1802703,343798]
}
def docs(t,p,c):
 im=background(c,(930,565));b=face(p);ch=p.width*414/1280;cy=.5
 if b is not None and p.height>ch:
  x,y,w,h=map(float,b);cy=max(0,min(1,(y+h/2-ch*.47)/(p.height-ch)))
 art=ImageOps.fit(p,(1280,414),Image.Resampling.LANCZOS,centering=(.5,cy));im.paste(art,(0,0));ImageDraw.Draw(im).line((0,414,1280,414),fill=tuple(round(v*.65) for v in c),width=3);tb,lines=footer(im,t,1100)
 return im,{"layout":"documentary-panorama","title_lines":lines,"title_box":tb,"photo_box":[0,0,1280,414],"title_to_art_vertical_gap_px":tb[1]-414,"crop_y":cy}
def candidate_score(im,style):
 crop=im.crop((680,0,1280,720) if style=="transmission" else (0,0,1280,414))
 b=face(crop)
 if b is None:return -1
 x,y,w,h=map(float,b)
 if x<24 or y<18 or x+w>crop.width-24 or y+h>crop.height-18:return -1
 if style=="transmission" and x<116*(1-y/720)+24:return -1
 return w*h
rows=[]
for id,ids in targets.items():
 f=Folders[id];p=PLAN[id];col=tuple(p["palette"]);style=p["style"];items={}
 for s in f["sources"]:
  if s["provider"]!="tmdb" or s["tmdbSourceType"]!="DISCOVER":continue
  for page in range(1,3):
   _,data=query(s,page)
   for item in data:items[item["id"]]=(item,s,page)
 pool=[]
 for work in ids:
  if work not in items:continue
  item,s,page=items[work];mt=s["mediaType"].lower();info=api.get(f"{mt}/{work}/images",include_image_language="null")
  candidates=sorted([b for b in info.get("backdrops",[]) if b.get("iso_639_1") is None and b.get("width",0)>=960],key=lambda x:(x.get("vote_count",0),x.get("width",0)),reverse=True)[:5]
  paths=list(dict.fromkeys([x["file_path"] for x in candidates]+[item.get("backdrop_path")]))
  best=[]
  for path in paths:
   if not path:continue
   try:photo=api.art(path)
   except RuntimeError:continue
   im,meta=(transmission(f["title"],photo,col) if style=="transmission" else docs(f["title"],photo,col))
   score=candidate_score(im,style)
   best.append((score,im,meta,path))
  if best:
   score,im,meta,path=max(best,key=lambda x:x[0]);pool.append((score,im,meta,item,s,page,path))
 # At least one candidate, ideally with a complete face. Keep a few different works,
 # not six almost-identical photos of the same person.
 assert pool,id
 ordered=sorted(pool,key=lambda v:(v[0]>0,v[0]),reverse=True)[:4]
 grid=Image.new("RGB",(2*480+30,math.ceil(len(ordered)/2)*304+10),(9,10,12));dr=ImageDraw.Draw(grid);font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",16)
 for i,(score,im,meta,item,s,page,path) in enumerate(ordered,1):
  asset=DOC/f"{id}-{i}.webp";im.save(asset,quality=93,method=5)
  row=dict(meta,id=id,candidate=i,title=f["title"],path=str(asset.relative_to(ROOT)),font_px=68,dimensions=[1280,720],palette=list(col),sha256=hashlib.sha256(asset.read_bytes()).hexdigest(),source={"work":item.get("title") or item.get("name"),"media_type":s["mediaType"].lower(),"tmdb_id":item["id"],"date":item.get("release_date") or item.get("first_air_date"),"backdrop_path":path,"query_title":s["title"],"page":page},face_score=float(score))
  rows.append(row);x=10+(i-1)%2*490;y=10+(i-1)//2*304;grid.paste(im.resize((480,270),Image.Resampling.LANCZOS),(x,y));dr.text((x,y+273),f"{i} · {row['source']['work'][:45]}",font=font,fill="white")
 grid.save(DOC/f"{id}.jpg",quality=91,optimize=True)
 print(id,len(ordered),flush=True)
(DOC/"manifest.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n")
