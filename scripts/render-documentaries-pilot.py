"""Three new documentary cover concepts, real textless TMDB documentary art."""
import importlib.util, json, math, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"])
OUT=ROOT/"docs/documentaries-pilot";OUT.mkdir(parents=True,exist_ok=True)
W,H=1280,720;FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf";F=ImageFont.truetype(FONT,68)
ROWS=[
 ("natureza","Natureza e\nplaneta",(112,159,118),[("tv","Planet Earth II",2016),("tv","Our Planet",2019)]),
 ("biografias","Biografias",(183,138,107),[("movie","Becoming",2020),("movie","Robin Williams: Come Inside My Mind",2018),("movie","Val",2021)]),
 ("espaco","Espaço e\nastronomia",(110,141,196),[("movie","Apollo 11",2019),("movie","A Beautiful Planet",2016),("tv","Cosmos: A Spacetime Odyssey",2014)])
]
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


def norm(s):return "".join(c for c in s.casefold() if c.isalnum())
def source(works):
 for mt,q,year in works:
  params={"year" if mt=="movie" else "first_air_date_year":year}
  items=api.get("search/"+mt,query=q,language="en-US",include_adult="false",**params).get("results",[])
  for item in items:
   names=[item.get(k,"") for k in ("title","original_title","name","original_name")]
   if norm(q) not in [norm(x) for x in names] or str(item.get("release_date" if mt=="movie" else "first_air_date",""))[:4]!=str(year):continue
   bgs=api.get(f"{mt}/{item['id']}/images",include_image_language="null").get("backdrops",[])
   for b in sorted(bgs,key=lambda x:(x.get("vote_count",0),x.get("width",0)),reverse=True):
    if b.get("iso_639_1") is not None or b.get("width",0)<960:continue
    try:im=api.art(b["file_path"])
    except RuntimeError:continue
    return im,{"work":q,"year":year,"tmdb_id":item["id"],"media_type":mt,"backdrop_path":b["file_path"]}
 raise RuntimeError("No documentary artwork "+str(works))
def panorama(t,photo,color):
 im=background(color,(930,565))
 # Wide photo fills the entire top to a clean horizontal division. No letterbox.
 art=ImageOps.fit(photo,(W,414),Image.Resampling.LANCZOS,centering=(.5,.45))
 im.paste(art,(0,0))
 ImageDraw.Draw(im).line((0,414,W,414),fill=accent(color,.65),width=3)
 title(im,t);return im
def archive(t,photo,color):
 im=background(color,(1020,255))
 # Full bleed on its right/top edge as a rectilinear archive sample; no TV frame.
 art=ImageOps.fit(photo,(600,468),Image.Resampling.LANCZOS,centering=(.5,.5))
 im.paste(art,(680,0))
 d=ImageDraw.Draw(im)
 d.line([(680,0),(680,468),(1280,468)],fill=accent(color,.72),width=3,joint="curve")
 title(im,t);return im
def lens(t,photo,color):
 im=background(color,(1000,270))
 size=474;art=ImageOps.fit(photo,(size,size),Image.Resampling.LANCZOS,centering=(.5,.5))
 mask=Image.new("L",(size,size));ImageDraw.Draw(mask).ellipse((0,0,size-1,size-1),fill=255)
 im.paste(art,(736,80),mask)
 d=ImageDraw.Draw(im);d.ellipse((735,79,1210,554),outline=accent(color,.9),width=3)
 # An outer broken, thin arc evokes the optical instrument without a device bezel.
 d.arc((718,62,1227,571),202,268,fill=accent(color,.56),width=3)
 d.arc((718,62,1227,571),22,88,fill=accent(color,.56),width=3)
 title(im,t);return im
styles={"01-panorama":[],"02-arquivo":[],"03-lente":[]};rows=[]
for key,t,color,works in ROWS:
 photo,src=source(works)
 for name,fn in (("01-panorama",panorama),("02-arquivo",archive),("03-lente",lens)):
  im=fn(t,photo,color);path=OUT/f"{name}-{key}.webp";im.save(path,quality=92,method=6)
  styles[name].append(im)
  rows.append({"variant":name,"sample":key,"title":t.replace("\n"," "),"font_px":68,"dimensions":[W,H],"source":src,"palette":color,"path":str(path.relative_to(ROOT))})
sheet=Image.new("RGB",(3*426+4*10,3*240+4*10+38),(9,10,12));d=ImageDraw.Draw(sheet);small=ImageFont.truetype(FONT,25)
for j,(name,imgs) in enumerate(styles.items()):
 d.text((10+j*436,9),name,font=small,fill="white")
 panel=Image.new("RGB",(960,3*540+4*12),(9,10,12))
 for i,im in enumerate(imgs):
  sheet.paste(im.resize((426,240),Image.Resampling.LANCZOS),(10+j*436,48+i*250))
  panel.paste(im.resize((936,526),Image.Resampling.LANCZOS),(12,12+i*540))
 panel.save(OUT/f"{name}.jpg",quality=91,optimize=True)
sheet.save(OUT/"comparativo.jpg",quality=91,optimize=True)
(OUT/"artwork.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n")
(OUT/"README.md").write_text("# Documentários — conceitos\n\nTrês propostas: panorama com divisão horizontal, arquivo editorial retangular aberto e lente circular. Imagens reais das obras, tipografia DejaVu Sans Bold 68 px, base escura, acentos suaves. Configuração operacional intacta.\n")
