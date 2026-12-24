"""Publish seven approved transmission covers, without the rejected signal icon."""
import collections, copy, hashlib, importlib.util, json, math, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"])
W,H=1280,720;FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf";F=ImageFont.truetype(FONT,68)
PREFIX="https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/"
DOC=ROOT/"docs/film-series-transmission-production";DOC.mkdir(parents=True,exist_ok=True)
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
 # No signal icon: only title, chromatic background and diagonal artwork.
 title(im,title_s)
 return im


def read(path):return json.loads((ROOT/path).read_text())
def write(path,data):(ROOT/path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
approved={r["id"]:r for r in read("docs/film-series-transmission-pilot/artwork.json")}
cfg=read("config/collections-v2.json");before=copy.deepcopy(cfg);status=read("config/collections-v2-cover-status.json")
summary=read("config/collections-v2-cover-summary.json");assert summary["counts"]["approved"]==224
manifest=[];images={}
for h in cfg:
 if h["id"] not in ("hub-movies","hub-series"):continue
 directory="filmes" if h["id"]=="hub-movies" else "series"
 imgs=[]
 for f in h["folders"]:
  id=f["id"];r=approved[id];assert r["title"]==f["title"] and r["font_px"]==68
  src=r["source"];color=tuple(r["palette"]);t="\n".join(r["title_lines"]);assert t.replace("\n"," ")==f["title"]
  photo=api.art(src["backdrop_path"])
  im=live(t,photo,color,src["crop_centering"])
  d=ImageDraw.Draw(im);b=d.multiline_textbbox((0,0),t,font=F,spacing=10)
  title_box=[80,625-(b[3]-b[1]),80+b[2]-b[0],625]
  gap=round(799-(799-684)*625/719-title_box[2]);assert gap>=72,(id,gap)
  # Reject any accidental reintroduction of the small bars: the prior bar area
  # must match the clean background exactly before encoding.
  bar_bottom=title_box[1]-35
  box=(80,bar_bottom-40,150,bar_bottom+3)
  assert im.crop(box).tobytes()==background(color,(1110,170)).crop(box).tobytes(),id
  p=ROOT/f"covers/v2/{directory}/{id}-v3-transmission.webp";p.parent.mkdir(parents=True,exist_ok=True);im.save(p,quality=92,method=6)
  path=str(p.relative_to(ROOT))
  manifest.append({"id":id,"title":f["title"],"path":path,"kind":"scene","layout":"diagonal-transmission-clean","font_px":68,"dimensions":[W,H],"palette":r["palette"],"source":src,"title_box":title_box,"title_to_art_horizontal_gap_px":gap,"signal_icon":False,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
  f["coverImageUrl"]=PREFIX+path;f["hideTitle"]=True
  row=next(x for x in status if x["folder_id"]==id);assert row["status"]=="approved" and row["title"]==f["title"];row["url"]=f["coverImageUrl"]
  imgs.append(im)
 images[directory]=imgs
assert len(manifest)==7 and set(approved)=={r["id"] for r in manifest}
def strip(data):
 data=copy.deepcopy(data)
 for h in data:
  for f in h["folders"]:
   f.pop("coverImageUrl",None);f.pop("hideTitle",None)
 return data
assert strip(cfg)==strip(before)
assert dict(collections.Counter(x["status"] for x in status))==summary["counts"]
write("config/collections-v2.json",cfg);write("config/collections-v2-cover-status.json",status)
write("docs/film-series-transmission-production/artwork.json",manifest)
for directory,imgs in images.items():
 sheet=Image.new("RGB",(2*480+3*10,math.ceil(len(imgs)/2)*270+(math.ceil(len(imgs)/2)+1)*10),(9,10,12))
 for i,im in enumerate(imgs):sheet.paste(im.resize((480,270),Image.Resampling.LANCZOS),(10+i%2*490,10+i//2*280))
 sheet.save(DOC/f"{directory}.jpg",quality=92,optimize=True)
(DOC/"README.md").write_text("# Filmes e Séries — transmissão final\n\nSete capas aprovadas. Ícone de gráfico removido, composição diagonal, título e acentos mantidos; mesmos recortes e fontes reais selecionadas no piloto. Arquivos versionados v3, capas anteriores preservadas, 224/337 aprovadas e estrutura intacta.\n")
