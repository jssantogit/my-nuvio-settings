"""Render 16 approved Panorama documentary covers from reviewed authentic art."""
import collections, concurrent.futures, copy, hashlib, importlib.util, json, math, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"])
W,H=1280,720;FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf";F=ImageFont.truetype(FONT,68)
DOC=ROOT/"docs/documentaries-production";DOC.mkdir(parents=True,exist_ok=True)
OUT=ROOT/"covers/v2/documentarios";OUT.mkdir(parents=True,exist_ok=True)
PREFIX="https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/"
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




def panorama(t,photo,color,cy):
 im=background(color,(930,565))
 art=ImageOps.fit(photo,(W,414),Image.Resampling.LANCZOS,centering=(.5,cy))
 im.paste(art,(0,0));ImageDraw.Draw(im).line((0,414,W,414),fill=accent(color,.65),width=3)
 title(im,t);return im

def read(path):return json.loads((ROOT/path).read_text())
def write(path,data):(ROOT/path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
SELECTION=json.loads("{\"docs-trending\":\"1-1\",\"docs-nature\":\"1-2\",\"docs-science\":\"3-1\",\"docs-history\":\"1-1\",\"docs-true-crime\":\"3-1\",\"docs-music\":\"1-2\",\"docs-sports\":\"1-1\",\"docs-biographies\":\"1-1\",\"docs-society-politics\":\"1-2\",\"docs-war-conflicts\":\"3-1\",\"docs-culture-travel\":\"1-2\",\"documentaries-escandalos-e-investigacoes\":\"2-1\",\"documentaries-espaco-e-astronomia\":\"1-1\",\"documentaries-oceanos-e-vida-marinha\":\"1-2\",\"documentaries-civilizacoes-antigas\":\"2-1\",\"documentaries-segunda-guerra-mundial\":\"2-1\"}")
candidates=read("docs/documentaries-crop-candidates/candidates.json")
chosen={r["id"]:r for r in candidates if SELECTION.get(r["id"])==r["candidate"]}
assert len(chosen)==16
cfg=read("config/collections-v2.json");before=copy.deepcopy(cfg);status=read("config/collections-v2-cover-status.json")
hub=next(h for h in cfg if h["id"]=="hub-documentaries")
assert {f["id"] for f in hub["folders"]}==set(chosen)
def produce(f):
 id=f["id"];r=chosen[id];t="\n".join(r["title_lines"]);color=tuple(r["palette"]);src=r["source"]
 assert t.replace("\n"," ")==f["title"]==r["title"]
 photo=api.art(src["backdrop_path"])
 im=panorama(t,photo,color,r["centering_y"])
 p=OUT/f"{id}-v2-panorama.webp";im.save(p,quality=92,method=6)
 d=ImageDraw.Draw(im);b=d.multiline_textbbox((0,0),t,font=F,spacing=10)
 title_box=[80,625-(b[3]-b[1]),80+b[2]-b[0],625]
 gap=title_box[1]-415;assert gap>=50,(id,gap)
 path=str(p.relative_to(ROOT))
 manifest={"id":id,"title":f["title"],"path":path,"kind":"documentary-still","layout":"documentary-panorama","font_px":68,"dimensions":[W,H],"photo_box":[0,0,1280,414],"palette":"#"+"".join(f"{v:02x}" for v in color),"source":src,"reviewed_candidate":r["candidate"],"centering_y":r["centering_y"],"title_box":title_box,"title_to_art_vertical_gap_px":gap,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
 return manifest,im
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex: rendered=list(ex.map(produce,hub["folders"]))
manifest=[r for r,_ in rendered];imgs=[im for _,im in rendered]
for f,r in zip(hub["folders"],manifest):
 f["coverImageUrl"]=PREFIX+r["path"];f["hideTitle"]=True
 row=next(x for x in status if x["folder_id"]==f["id"]);assert row["title"]==f["title"];row.update(status="approved",url=f["coverImageUrl"])
def strip(data):
 data=copy.deepcopy(data)
 for h in data:
  for f in h["folders"]:
   f.pop("coverImageUrl",None);f.pop("hideTitle",None)
 return data
assert strip(cfg)==strip(before)
assert len(manifest)==len({r["source"]["backdrop_path"] for r in manifest})==len({r["palette"] for r in manifest})==16
summary={"total":len(status),"counts":dict(collections.Counter(r["status"] for r in status)),"sections":[{"id":h["id"],"title":h["title"],"counts":dict(collections.Counter(r["status"] for r in status if r["section_id"]==h["id"]))} for h in cfg]}
assert summary["total"]==337 and summary["counts"]["approved"]==240
write("config/collections-v2.json",cfg);write("config/collections-v2-cover-status.json",status);write("config/collections-v2-cover-summary.json",summary)
write("docs/documentaries-production/artwork.json",manifest)
for j in range(4):
 panel=Image.new("RGB",(2*480+3*10,2*270+3*10),(9,10,12))
 for i,im in enumerate(imgs[j*4:j*4+4]):panel.paste(im.resize((480,270),Image.Resampling.LANCZOS),(10+i%2*490,10+i//2*280))
 panel.save(DOC/f"contact-{j+1}.jpg",quality=92,optimize=True)
(DOC/"README.md").write_text("# Documentários — Panorama aprovado\n\n16 cenas genuínas documentais, panoramas com recortes verticais revisados individualmente. Fonte 68 px, base escura, 16 acentos próprios e divisão horizontal. Vínculos de capas atualizados; taxonomia e fontes preservadas.\n")
