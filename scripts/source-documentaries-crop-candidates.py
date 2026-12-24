"""Gather and visually audition documentary backdrops for all approved Panorama covers."""
import concurrent.futures, importlib.util, itertools, json, math, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"])
OUT=ROOT/"docs/documentaries-crop-candidates";OUT.mkdir(parents=True,exist_ok=True)
W,H=1280,720;FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf";F=ImageFont.truetype(FONT,68)
RULES={
"docs-trending":((147,145,156),[]),
"docs-nature":((112,159,118),[("tv","Planet Earth II",2016),("tv","Our Planet",2019)]),
"docs-science":((103,157,174),[("movie","The Most Unknown",2018),("movie","The Social Dilemma",2020)]),
"docs-history":((171,148,112),[("tv","Civilisations",2018),("tv","America: The Story of Us",2010),("tv","History 101",2020)]),
"docs-true-crime":((153,112,116),[("tv","Making a Murderer",2015),("tv","The Staircase",2004)]),
"docs-music":((171,126,176),[("tv","The Beatles: Get Back",2021),("movie","20 Feet from Stardom",2013)]),
"docs-sports":((171,153,91),[("tv","The Last Dance",2020),("movie","Senna",2010),("movie","Free Solo",2018)]),
"docs-biographies":((183,138,107),[("movie","Becoming",2020),("movie","Robin Williams: Come Inside My Mind",2018),("movie","Val",2021)]),
"docs-society-politics":((152,133,158),[("movie","13th",2016),("movie","American Factory",2019)]),
"docs-war-conflicts":((140,145,118),[("tv","The Vietnam War",2017),("movie","The Fog of War",2003)]),
"docs-culture-travel":((195,143,92),[("tv","Anthony Bourdain: Parts Unknown",2013),("tv","Street Food: Asia",2019),("tv","Somebody Feed Phil",2018)]),
"documentaries-escandalos-e-investigacoes":((163,117,98),[("movie","Enron: The Smartest Guys in the Room",2005),("movie","The Inventor: Out for Blood in Silicon Valley",2019)]),
"documentaries-espaco-e-astronomia":((110,141,196),[("movie","Apollo 11",2019),("movie","A Beautiful Planet",2016)]),
"documentaries-oceanos-e-vida-marinha":((74,152,181),[("tv","Blue Planet II",2017),("movie","My Octopus Teacher",2020)]),
"documentaries-civilizacoes-antigas":((174,147,97),[("movie","Secrets of the Saqqara Tomb",2020),("tv","Lost Cities with Albert Lin",2019)]),
"documentaries-segunda-guerra-mundial":((142,142,136),[("tv","World War II: From the Frontlines",2023),("tv","The World at War",1973),("tv","Apocalypse: The Second World War",2009)])
}
def background(color,center=(1010,250)):
 small=Image.new("RGB",(160,90)); pixels=[]
 for y in range(90):
  for x in range(160):
   r=((x*8-center[0])/640)**2+((y*8-center[1])/520)**2
   g=math.exp(-2*r)*.18
   pixels.append(tuple(round(b+g*c) for b,c in zip((15,16,19),color)))
 small.putdata(pixels)
 return small.resize((W,H),Image.Resampling.BICUBIC)
def title(im,t,base=625):
 d=ImageDraw.Draw(im)
 b=d.multiline_textbbox((0,0),t,font=F,spacing=10)
 assert b[2]-b[0]<=1100
 d.multiline_text((80-b[0],base-b[3]),t,font=F,spacing=10,fill=(246,244,241))
 # The right-hand artwork begins at x=680 or later; typography stays clear.
def accent(color,k=.9):return tuple(round(c*k) for c in color)



def wrap(s):
 fixed={"Natureza e planeta":"Natureza e\nplaneta","Espaço e astronomia":"Espaço e\nastronomia"}
 if s in fixed:return fixed[s]
 d=ImageDraw.Draw(Image.new("RGB",(1,1)));words=s.split()
 if d.textlength(s,font=F)<=590:return s
 opts=[]
 for i in range(1,len(words)):
  l,r=" ".join(words[:i])," ".join(words[i:]);w=[d.textlength(z,font=F) for z in (l,r)]
  if max(w)<=1100:opts.append((max(w),abs(w[0]-w[1]),l+"\n"+r))
 return min(opts)[2] if opts else s
def panorama(t,photo,color,cy):
 im=background(color,(930,565))
 art=ImageOps.fit(photo,(W,414),Image.Resampling.LANCZOS,centering=(.5,cy))
 im.paste(art,(0,0));ImageDraw.Draw(im).line((0,414,W,414),fill=accent(color,.65),width=3)
 title(im,t);return im
def norm(s):return "".join(c for c in s.casefold() if c.isalnum())
def find(works):
 for mt,q,year in works:
  params={"year" if mt=="movie" else "first_air_date_year":year}
  hits=api.get("search/"+mt,query=q,language="en-US",include_adult="false",**params).get("results",[])
  for item in hits:
   names=[item.get(k,"") for k in ("title","original_title","name","original_name")]
   if norm(q) in [norm(v) for v in names] and str(item.get("release_date" if mt=="movie" else "first_air_date",""))[:4]==str(year) and 99 in item.get("genre_ids",[]):yield mt,item,"Curadoria representativa"
def images(mt,item,selection):
 title=item.get("title" if mt=="movie" else "name")
 year=str(item.get("release_date" if mt=="movie" else "first_air_date",""))[:4]
 bgs=api.get(f"{mt}/{item['id']}/images",include_image_language="null").get("backdrops",[])
 for b in sorted(bgs,key=lambda x:(x.get("vote_count",0),x.get("width",0)),reverse=True):
  if b.get("iso_639_1") is not None or b.get("width",0)<960:continue
  try:im=api.art(b["file_path"])
  except RuntimeError:continue
  yield im,{"work":title,"year":year,"tmdb_id":item["id"],"media_type":mt,"backdrop_path":b["file_path"],"selection":selection}
def gather(f):
 id=f["id"];color,works=RULES[id];sources=[];seen=set()
 for mt,item,selection in find(works):
  for im,r in images(mt,item,selection):
   if r["backdrop_path"] in seen:continue
   seen.add(r["backdrop_path"]);sources.append((im,r))
   if len(sources)>=3:break
  if len(sources)>=3:break
 # Discovery matches the actual folder queries, only as fallback or for "em alta".
 if len(sources)<3:
  for src in f["sources"]:
   for item in api.discover(src):
    if 99 not in item.get("genre_ids",[]):continue
    for im,r in images(item["media_type"],item,"Descoberta da fonte: "+src["title"]):
     if r["backdrop_path"] in seen:continue
     seen.add(r["backdrop_path"]);sources.append((im,r))
     if len(sources)>=3:break
    if len(sources)>=3:break
   if len(sources)>=3:break
 if not sources:raise ValueError("No documentary art: "+id)
 rows=[]
 for i,(photo,src) in enumerate(sources):
  for j,cy in enumerate((.10,.48)):
   im=panorama(wrap(f["title"]),photo,color,cy)
   record={"id":id,"title":f["title"],"candidate":f"{i+1}-{j+1}","source":src,"centering_y":cy,"palette":color,"title_lines":wrap(f["title"]).splitlines()}
   rows.append((record,im))
 return rows
cfg=json.loads((ROOT/"config/collections-v2.json").read_text());fold=next(h["folders"] for h in cfg if h["id"]=="hub-documentaries")
assert len(fold)==len(RULES)==16
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex: results=list(ex.map(gather,fold))
manifest=[]
font=ImageFont.truetype(FONT,18)
for part in range(4):
 sheet=Image.new("RGB",(6*250+7*8,4*166+8),(9,10,12));d=ImageDraw.Draw(sheet)
 for i,rows in enumerate(results[part*4:part*4+4]):
  for j,(r,im) in enumerate(rows):
   x=8+j*258;y=8+i*166;sheet.paste(im.resize((250,141),Image.Resampling.LANCZOS),(x,y))
   d.text((x+3,y+142),r["candidate"],font=font,fill="white");manifest.append(r)
 sheet.save(OUT/f"candidates-{part+1}.jpg",quality=91,optimize=True)
(OUT/"candidates.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
