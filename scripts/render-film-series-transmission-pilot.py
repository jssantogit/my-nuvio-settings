"""Compare approved film/series covers to a diagonal real-art alternative."""
import importlib.util, itertools, json, math, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"])
OUT=ROOT/"docs/film-series-transmission-pilot"
OUT.mkdir(parents=True,exist_ok=True)
W,H=1280,720;FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf";F=ImageFont.truetype(FONT,68)
PREFIX="https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/"
RULES={
"movies-western":((187,125,73),[("movie","The Good, the Bad and the Ugly",1966),("movie","Django Unchained",2012)]),
"movies-music":((167,112,179),[("movie","La La Land",2016),("movie","The Greatest Showman",2017)]),
"movies-independent":((95,158,151),[("movie","Aftersun",2022),("movie","Moonlight",2016)]),
"series-airing":((99,153,182),[]),
"series-completed":((162,152,85),[("tv","Breaking Bad",2008),("tv","The Sopranos",1999)]),
"series-miniseries":((153,130,161),[("tv","Chernobyl",2019),("tv","The Queen's Gambit",2020)]),
"series-telenovelas":((183,117,117),[("tv","Avenida Brasil",2012),("tv","O Clone",2001)])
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
 assert b[2]-b[0]<=590
 d.multiline_text((80-b[0],base-b[3]),t,font=F,spacing=10,fill=(246,244,241))
 # The right-hand artwork begins at x=680 or later; typography stays clear.
def accent(color,k=.9):return tuple(round(c*k) for c in color)

def live(title_s,photo,color,cx=.46):
 im=background(color,(1110,170))
 # Edge-to-edge polygonal photo, distinct from literal device and picture frame.
 art=ImageOps.fit(photo,(596,720),Image.Resampling.LANCZOS,centering=(cx,.5))
 mask=Image.new("L",(596,720));ImageDraw.Draw(mask).polygon([(115,0),(595,0),(595,719),(0,719)],fill=255)
 im.paste(art,(684,0),mask)
 d=ImageDraw.Draw(im)
 d.line([(799,0),(684,719)],fill=accent(color,.85),width=4)
 # Small abstract broadcast signal, with no secondary text competing with title.
 b=d.multiline_textbbox((0,0),title_s,font=F,spacing=10)
 bar_bottom=625-(b[3]-b[1])-35
 for x,h in [(83,13),(101,27),(119,19),(137,37)]:
  d.rounded_rectangle((x,bar_bottom-h,x+8,bar_bottom),4,fill=accent(color))
 title(im,title_s)
 return im

def wrap(s):
 d=ImageDraw.Draw(Image.new("RGB",(1,1)));words=s.split()
 for n in range(1,len(words)+1):
  valid=[]
  for cuts in itertools.combinations(range(1,len(words)),n-1):
   p=(0,*cuts,len(words));lines=[" ".join(words[a:b]) for a,b in zip(p,p[1:])]
   widths=[d.textlength(line,font=F) for line in lines]
   if max(widths)<=540:valid.append((max(widths)-min(widths),max(widths),lines))
  if valid:return "\n".join(min(valid)[2])
 raise ValueError(s)
def norm(s):return "".join(c for c in s.casefold() if c.isalnum())
def art(mt,item,origin):
 title=item.get("title" if mt=="movie" else "name") or item.get("original_title" if mt=="movie" else "original_name")
 year=str(item.get("release_date" if mt=="movie" else "first_air_date",""))[:4]
 bgs=api.get(f"{mt}/{item['id']}/images",include_image_language="null").get("backdrops",[])
 for b in sorted(bgs,key=lambda x:(x.get("vote_count",0),x.get("width",0)),reverse=True):
  if b.get("iso_639_1") is not None or b.get("width",0)<960:continue
  try:im=api.art(b["file_path"])
  except RuntimeError:continue
  return im,{"title":title,"year":year,"media_type":mt,"tmdb_id":item["id"],"backdrop_path":b["file_path"],"selection":origin}
 return None
def exact(works):
 for mt,q,year in works:
  params={"year" if mt=="movie" else "first_air_date_year":year}
  items=api.get("search/"+mt,query=q,language="en-US",include_adult="false",**params).get("results",[])
  for item in items:
   names=[item.get(k,"") for k in ("title","original_title","name","original_name")]
   if norm(q) not in [norm(x) for x in names] or str(item.get("release_date" if mt=="movie" else "first_air_date",""))[:4]!=str(year):continue
   result=art(mt,item,"Obra representativa selecionada")
   if result:return result
 return None
def choose(id,folder,works):
 if id=="series-airing":
  filters=folder["sources"][0]["filters"];lo=filters["releaseDateGte"];hi=filters["releaseDateLte"]
  items=api.get("discover/tv",language="en-US",include_adult="false",sort_by="popularity.desc",**{"first_air_date.gte":lo,"first_air_date.lte":hi,"vote_count.gte":20}).get("results",[])
  for item in items[:12]:
   if not lo<=item.get("first_air_date","")<=hi:continue
   result=art("tv",item,"Descoberta TMDB dentro da janela atual")
   if result:return result
 if id=="movies-independent":
  for src in folder["sources"]:
   list_id=src.get("tmdbId")
   if not list_id:continue
   try:items=api.get(f"list/{list_id}",language="en-US").get("items",[])
   except RuntimeError:continue
   for item in sorted(items,key=lambda x:x.get("vote_count",0),reverse=True)[:12]:
    if item.get("media_type","movie")!="movie":continue
    result=art("movie",item,f"Lista de curadoria TMDB {list_id}")
    if result:return result
 return exact(works)
config=json.loads((ROOT/"config/collections-v2.json").read_text())
prior={r["id"]:r for r in json.loads((OUT/"artwork.json").read_text())}
SELECTED=json.loads("{\"movies-music\":{\"id\":\"movies-music\",\"candidate\":\"2-2\",\"backdrop_path\":\"/nlPCdZlHtRNcF6C9hzUH4ebmV1w.jpg\",\"centering\":0.5},\"movies-independent\":{\"id\":\"movies-independent\",\"candidate\":\"2-3\",\"backdrop_path\":\"/9oYdz5gDoIl8h67e3ccv3OHtmm2.jpg\",\"centering\":0.85},\"series-completed\":{\"id\":\"series-completed\",\"candidate\":\"2-2\",\"backdrop_path\":\"/84XPpjGvxNyExjSuLQe0SzioErt.jpg\",\"centering\":0.5},\"series-telenovelas\":{\"id\":\"series-telenovelas\",\"candidate\":\"1-1\",\"backdrop_path\":\"/cQDSKcsqNQZFPXjMGvV50foXgUf.jpg\",\"centering\":0.15}}")
manifest=[]
for h in config:
 if h["id"] not in ("hub-movies","hub-series"):continue
 images=[]
 for f in h["folders"]:
  key=f["id"];color,works=RULES[key];record=dict(prior[key]["source"]);cx=.46
  if key in SELECTED:
   record["backdrop_path"]=SELECTED[key]["backdrop_path"];cx=SELECTED[key]["centering"]
  photo=api.art(record["backdrop_path"]);record["crop_centering"]=cx
  title_s=wrap(f["title"])
  # Retain the approved transmission motif and typography but keep theme title wholly on the dark side.
  im=live(title_s,photo,color,cx)
  path=OUT/f"{key}-transmission.webp";im.save(path,quality=92,method=6)
  old=Image.open(ROOT/f["coverImageUrl"].removeprefix(PREFIX)).convert("RGB")
  images.append((old,im))
  manifest.append({"id":key,"title":f["title"],"font_px":68,"path":str(path.relative_to(ROOT)),"source":record,"palette":color,"title_lines":title_s.splitlines()})
 n=len(images);panel=Image.new("RGB",(1300,n*360+48+(n+1)*10),(9,10,12));d=ImageDraw.Draw(panel);lab=ImageFont.truetype(FONT,26)
 d.text((20,8),"ATUAL",font=lab,fill="white");d.text((660,8),"TRANSMISSÃO",font=lab,fill="white")
 for i,(old,new) in enumerate(images):
  y=48+i*370;panel.paste(old.resize((640,360),Image.Resampling.LANCZOS),(5,y));panel.paste(new.resize((640,360),Image.Resampling.LANCZOS),(655,y))
 sheet=OUT/("filmes.jpg" if h["id"]=="hub-movies" else "series.jpg");panel.save(sheet,quality=90,optimize=True)
(OUT/"artwork.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
(OUT/"README.md").write_text("# Filmes e Séries — transmissão diagonal\n\n7 amostras com imagens reais e tipografia de 68 px; comparação lado a lado com capas aprovadas. A configuração permanece intacta.\n")
