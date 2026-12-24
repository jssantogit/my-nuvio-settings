"""Targeted production visual audit: better character scenes and clean alpha subtitle isolation."""
import importlib.util,io,json,math,os
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import numpy as np
from scipy import ndimage
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"]);OUT=ROOT/"docs/franchise-final-review";OUT.mkdir(parents=True,exist_ok=True)
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def norm(s):return "".join(c for c in s.casefold() if c.isalnum())
def exact(work):
 mt,q,year=work
 if mt=="company":return mt,year
 params={"year" if mt=="movie" else "first_air_date_year":year}
 hits=api.get("search/"+mt,query=q,language="en-US",include_adult="false",**params).get("results",[])
 for item in hits:
  names=[item.get(k,"") for k in ("title","original_title","name","original_name")]
  if norm(q) in [norm(x) for x in names] and str(item.get("release_date" if mt=="movie" else "first_air_date",""))[:4]==str(year):return mt,item["id"]
 # A uniquely corroborated same-year exact title after removing punctuation only.
 return None
def collection_works(folder):
 for src in folder["sources"]:
  if src["tmdbSourceType"]!="COLLECTION":continue
  try:items=api.get(f"collection/{src['tmdbId']}",language="en-US").get("parts",[])
  except RuntimeError:continue
  for item in sorted(items,key=lambda x:(x.get("release_date","9999"),x.get("id",0))):
   if item.get("release_date","") and item.get("title"):yield ("movie",item["id"]),["movie",item["title"],item.get("release_date","")[:4]]
def art_candidates(work,folder):
 target=exact(work);tries=[]
 if target:tries.append((target,work))
 tries.extend(collection_works(folder))
 seen=set()
 for (mt,id),name in tries:
  if (mt,id) in seen:continue
  seen.add((mt,id))
  try:imgs=api.get(f"{mt}/{id}/images",include_image_language="null").get("backdrops",[])
  except RuntimeError:continue
  rows=[{"work":name[1],"year":name[2],"media_type":mt,"tmdb_id":id,"backdrop_path":b["file_path"]} for b in sorted(imgs,key=lambda x:(x.get("vote_count",0),x.get("width",0)),reverse=True) if b.get("iso_639_1") is None and b.get("width",0)>=960]
  if rows:return rows[:4]
 return []

def clean(im,threshold,xmin,xmax):
 a=np.array(im.getchannel("A"));h,w=a.shape
 labels,n=ndimage.label(a>6)
 targets=[]
 for i,s in enumerate(ndimage.find_objects(labels),1):
  if s is None:continue
  yy,xx=s
  if yy.start>=threshold*h and xx.start>=xmin*w and xx.stop<=xmax*w:targets.append(i)
 remove=ndimage.binary_dilation(np.isin(labels,targets),iterations=2)
 arr=np.array(im);arr[remove,3]=0
 out=Image.fromarray(arr,"RGBA");return out.crop(out.getchannel("A").getbbox())
cand={r["key"]:r for r in json.loads((ROOT/"docs/franchises-source-candidates/candidates.json").read_text())};records=[];art_rows=[]
for key in ("dc","kong","one-piece","como-treinar-o-seu-dragao"):
 r=cand[key];arts=r["artworks"]
 if key=="dc":
  work=["movie","Justice League",2017];target=exact(work)
  if target:
   mt,id=target
   data=api.get(f"{mt}/{id}/images",include_image_language="null").get("backdrops",[])
   more=[{"work":work[1],"year":work[2],"media_type":mt,"tmdb_id":id,"backdrop_path":b["file_path"]} for b in sorted(data,key=lambda x:(x.get("vote_count",0),x.get("width",0)),reverse=True) if b.get("iso_639_1") is None and b.get("width",0)>=960]
   if more:arts=more[:4]
 imgs=[]
 for i,a in enumerate(arts,1):
  try:im=api.art(a["backdrop_path"])
  except RuntimeError:continue
  imgs.append((i,im));records.append({"key":key,"index":i,"source":a})
 art_rows.append((key,imgs))
f=ImageFont.truetype(FONT,18);sheet=Image.new("RGB",(4*320+5*8,4*220+8),(10,11,13));d=ImageDraw.Draw(sheet)
for j,(key,imgs) in enumerate(art_rows):
 y=8+j*220;d.text((8,y),key,font=f,fill="white")
 for i,im in imgs:
  x=8+(i-1)*328;sheet.paste(ImageOps.fit(im,(320,180)),(x,y+23));d.text((x+3,y+203),str(i),font=f,fill="white")
sheet.save(OUT/"art-candidates.jpg",quality=92,optimize=True)
rows=[];cut_records=[]
for key in ("lotr","hobbit"):
 r=cand[key]["logos"][0];orig=Image.open(io.BytesIO(m.download("https://image.tmdb.org/t/p/original"+r["logo_path"]))).convert("RGBA");orig=orig.crop(orig.getchannel("A").getbbox())
 imgs=[orig]
 for i,t in enumerate((.52,.58,.64,.70),1):
  mark=clean(orig,t,.08,.95);imgs.append(mark);cut_records.append({"key":key,"index":i,"threshold":t,"xmin":.08,"xmax":.95})
 rows.append((key,imgs))
sheet=Image.new("RGB",(5*284+6*8,2*168+8),(13,14,16));d=ImageDraw.Draw(sheet)
for i,(key,imgs) in enumerate(rows):
 y=8+i*168;d.text((8,y),key,font=f,fill="white")
 for j,im in enumerate(imgs):
  scale=min(272/im.width,113/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);x=8+j*292
  sheet.paste(im,(x+(284-im.width)//2,y+24+(113-im.height)//2),im);d.text((x+5,y+141),"ORIG" if j==0 else str(j),font=f,fill="white")
sheet.save(OUT/"component-crops.jpg",quality=93,optimize=True)
(OUT/"review.json").write_text(json.dumps({"art":records,"crops":cut_records},indent=2)+"\n")
