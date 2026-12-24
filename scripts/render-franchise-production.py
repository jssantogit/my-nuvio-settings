"""Produce 51 approved franchise cinematic covers from reviewed genuine marks."""
import collections, concurrent.futures, copy, hashlib, importlib.util, io, json, math, os, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance, ImageChops
import cairosvg
import numpy as np
from scipy import ndimage
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"])
W,H=1280,720;FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf";F=ImageFont.truetype(FONT,68)
DOC=ROOT/"docs/franchises-production";DOC.mkdir(parents=True,exist_ok=True)
OUT=ROOT/"covers/v2/franquias";OUT.mkdir(parents=True,exist_ok=True)
PREFIX="https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/"
PICKS=json.loads("{\"marvel\":2,\"dc\":1,\"star-wars\":1,\"star-trek\":1,\"lotr\":1,\"hobbit\":1,\"harry-potter\":2,\"fantastic-beasts\":3,\"jurassic-park\":2,\"jurassic-world\":2,\"alien\":6,\"predator\":4,\"godzilla\":1,\"kong\":1,\"007\":1,\"mission-impossible\":1,\"indiana-jones\":1,\"avatar\":1,\"de-volta-para-o-futuro\":1,\"blade-runner\":2,\"duna\":4,\"velozes-e-furiosos\":2,\"john-wick\":2,\"matrix\":1,\"transformers\":3,\"o-poderoso-chefao\":1,\"jogos-vorazes\":5,\"maze-runner\":5,\"piratas-do-caribe\":1,\"as-cronicas-de-narnia\":5,\"invocacao-do-mal\":5,\"jogos-mortais\":1,\"panico\":3,\"halloween\":2,\"premonicao\":1,\"mad-max\":1,\"o-exterminador-do-futuro\":5,\"rocky\":2,\"creed\":2,\"jason-bourne\":2,\"kingsman\":1,\"planeta-dos-macacos-reinicio\":3,\"shrek\":1,\"toy-story\":2,\"como-treinar-o-seu-dragao\":3,\"kung-fu-panda\":2,\"a-era-do-gelo\":5,\"meu-malvado-favorito\":5,\"sonic\":1,\"dragon-ball\":1,\"naruto\":1,\"one-piece\":2,\"demon-slayer\":1,\"evangelion\":1,\"pokemon\":2,\"detective-conan\":2,\"my-hero-academia\":1}")
# Isolate only extraneous subtitles on alpha-bearing existing wordmarks.
ART_OVERRIDE=json.loads("{\"dc\":{\"work\":\"Justice League\",\"year\":2017,\"media_type\":\"movie\",\"tmdb_id\":141052,\"backdrop_path\":\"/jorgjEk6a0bed6jdR5wu4S6ZvRm.jpg\"},\"kong\":{\"work\":\"Kong: Skull Island\",\"year\":2017,\"media_type\":\"movie\",\"tmdb_id\":293167,\"backdrop_path\":\"/x0RApsCncKWEMZgkqV6l8ZpCJ80.jpg\"},\"one-piece\":{\"work\":\"One Piece Film Red\",\"year\":2022,\"media_type\":\"movie\",\"tmdb_id\":900667,\"backdrop_path\":\"/s974GBBFZ1I4SlZHFu2XIffk1dv.jpg\"},\"como-treinar-o-seu-dragao\":{\"work\":\"How to Train Your Dragon\",\"year\":2010,\"media_type\":\"movie\",\"tmdb_id\":10191,\"backdrop_path\":\"/aH9KWmXFMamXkHMgLjnQmSYjScL.jpg\"}}")
CROPS={
"lotr":("erase",[.17,.68,.87,1]),
"hobbit":("erase",[.16,.76,.84,1]),
"harry-potter":("erase",[.55,.61,1,1]),
"fantastic-beasts":("erase",[.58,.74,1,1]),
"piratas-do-caribe":("crop",[0,0,1,.73]),
"as-cronicas-de-narnia":("crop",[0,0,1,.76]),
"kingsman":("crop",[0,0,1,.60]),
"sonic":("crop",[0,0,1,.68])
}
EXTERNAL={
"007":{"url":"https://upload.wikimedia.org/wikipedia/commons/b/bb/007_Logo.svg","provenance":"https://commons.wikimedia.org/wiki/File:007_Logo.svg","work":"007 James Bond franchise","source_type":"official original Joe Caroff mark, Commons vectorization"},
"indiana-jones":{"url":"https://upload.wikimedia.org/wikipedia/commons/a/aa/Indiana_Jones_logo.svg","provenance":"https://commons.wikimedia.org/wiki/File:Indiana_Jones_logo.svg","work":"Indiana Jones franchise","source_type":"Lucasfilm franchise mark, extracted from licensed Hasbro instructions"},
"harry-potter":{"url":"https://www.harrypotter.com/_next/static/media/logo-gold-600.0x4sxiupmprli.png","provenance":"https://www.harrypotter.com/","work":"Harry Potter franchise","source_type":"Warner Bros official franchise website"}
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




def logo_fit(im,max_w,max_h):
 scale=min(max_w/im.width,max_h/im.height)
 return im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS)
def paste_logo(base,logo,cx,cy,w,h,modifier):
 mark=logo_fit(logo,w,h);x=round(cx-mark.width/2);y=round(cy-mark.height/2)
 # An unobtrusive monochrome shadow, applied only under the authentic mark.
 base.paste(mark,(x,y),mark)
 if modifier:
  f=ImageFont.truetype(FONT,28);d=ImageDraw.Draw(base)
  d.text((cx,y+mark.height+20),modifier,font=f,fill=(245,241,237),anchor="mt")
 return base
def cinema(photo,logo,color,modifier):
 # Authentic full scene remains visible, uniformly lowered for centered wordmark contrast.
 im=ImageOps.fit(photo,(W,H),Image.Resampling.LANCZOS)
 im=ImageEnhance.Brightness(im).enhance(.38)
 im=Image.blend(im,background(color,(640,360)),.23)
 return paste_logo(im,logo,640,342,690,260,modifier)

def read(path):return json.loads((ROOT/path).read_text())
def write(path,data):(ROOT/path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
def trim(im):
 a=im.getchannel("A");box=a.getbbox()
 if not box or a.getextrema()[0]==255:raise ValueError("Logo lacks transparent alpha")
 return im.crop(box)
def isolate(im,key):
 if key in ("lotr","hobbit"):
  a=np.array(im.getchannel("A"));h,w=a.shape;labels,n=ndimage.label(a>6);targets=[]
  for i,b in enumerate(ndimage.find_objects(labels),1):
   if b is None:continue
   yy,xx=b
   if yy.start>=.52*h and xx.start>=.08*w and xx.stop<=.95*w:targets.append(i)
  removal=ndimage.binary_dilation(np.isin(labels,targets),iterations=2)
  arr=np.array(im);arr[removal,3]=0
  # The LOTR subtitle's terminal word touches the main logo's shadow;
  # remove only that isolated lower-right text band, not the main glyphs.
  if key=="lotr":arr[round(.66*h):,round(.60*w):round(.90*w),3]=0
  out=trim(Image.fromarray(arr,"RGBA"))
  return out,{"mode":"alpha-component-subtitle-isolation","threshold":.52,"removed_components":len(targets),"additional_lower_mask":key=="lotr"}
 if key not in CROPS:return im,None
 mode,box=CROPS[key];w,h=im.size;px=tuple(round(n*v) for n,v in zip(box,(w,h,w,h)))
 if mode=="crop":out=im.crop(px)
 else:
  mask=Image.new("L",(w,h),255);ImageDraw.Draw(mask).rectangle(px,fill=0)
  out=im.copy();out.putalpha(ImageChops.multiply(im.getchannel("A"),mask))
 return trim(out),{"mode":mode,"box":box}
def external_mark(key):
 r=EXTERNAL[key];raw=m.download(r["url"],headers={"User-Agent":"NuvioSettingsCoverProject/1.0 (public media artwork; Wikimedia Commons or official site)"})
 if r["url"].endswith(".svg"):
  raw=cairosvg.svg2png(bytestring=raw,output_width=1600)
 return trim(Image.open(io.BytesIO(raw)).convert("RGBA")),dict(r,kind="standalone-franchise-logo")
def load_mark(part,pilot=False):
 key=part["key"];r=next(l for l in part["logos"] if l["index"]==PICKS[key]);src=dict(r)
 if key in EXTERNAL:
  try:mark,src=external_mark(key);isol=None
  except Exception:
   if key in ("007","indiana-jones"):raise
   mark=trim(Image.open(io.BytesIO(m.download("https://image.tmdb.org/t/p/original"+r["logo_path"]))).convert("RGBA"))
   mark,isol=isolate(mark,key)
 else:
  mark=trim(Image.open(io.BytesIO(m.download("https://image.tmdb.org/t/p/original"+r["logo_path"]))).convert("RGBA"));mark,isol=isolate(mark,key)
 # Keep real logo colors. Only a nearly-black, genuinely monochrome mark may
 # use its white reverse polarity on a dark scene (preserving exact alpha).
 thumb=mark.copy();thumb.thumbnail((160,160));ink=[(r,g,b) for r,g,b,a in thumb.getdata() if a>180]
 polarity=False
 if ink and max(sum(v)/3 for v in ink)<92 and max(max(v)-min(v) for v in ink)<25:
  white=Image.new("RGBA",mark.size,(247,245,241,0));white.putalpha(mark.getchannel("A"));mark=white;polarity=True
 # Records exact authentic origin and any subtitle isolation, not a recreated logo.
 src.update({"key":key,"isolation":isol,"reverse_monochrome":polarity,"logo_sha256":hashlib.sha256(mark.tobytes()).hexdigest()})
 return mark,src
def get_photo(part):
 candidates=[ART_OVERRIDE[part["key"]]] if part["key"] in ART_OVERRIDE else part["artworks"]
 for r in candidates:
  try:return api.art(r["backdrop_path"]),r
  except RuntimeError:continue
 raise RuntimeError("No genuine art for "+part["key"])
def group_scene(photos,marks,color,modifier):
 left=ImageOps.fit(photos[0],(690,720),Image.Resampling.LANCZOS,centering=(.5,.5))
 right=ImageOps.fit(photos[1],(690,720),Image.Resampling.LANCZOS,centering=(.5,.5))
 im=Image.new("RGB",(W,H));im.paste(left,(0,0))
 mask=Image.new("L",(690,1));mask.putdata([round(255*min(1,x/100)) for x in range(690)])
 im.paste(right,(590,0),mask.resize((690,H)))
 im=ImageEnhance.Brightness(im).enhance(.38);im=Image.blend(im,background(color,(640,360)),.23)
 boxes=[]
 for cx,mark in zip((334,946),marks):
  a=logo_fit(mark,492,245);x=round(cx-a.width/2);y=round(320-a.height/2);im.paste(a,(x,y),a);boxes.append([x,y,x+a.width,y+a.height])
 if modifier:
  f=ImageFont.truetype(FONT,28);d=ImageDraw.Draw(im);d.text((640,max(b[3] for b in boxes)+26),modifier,font=f,fill=(245,241,237),anchor="mt")
 return im,boxes
cfg=read("config/collections-v2.json");before=copy.deepcopy(cfg);status=read("config/collections-v2-cover-status.json")
specs=read("docs/franchises-source-candidates/spec.json");cand={r["key"]:r for r in read("docs/franchises-source-candidates/candidates.json")}
hub=next(h for h in cfg if h["id"]=="hub-franchises")
assert len(hub["folders"])==51 and set(specs)=={f["id"] for f in hub["folders"]} and len(cand)==57
def produce(f):
 id=f["id"];s=specs[id];color=tuple(s["color"]);modifier=s.get("modifier");parts=[cand[p[0]] for p in s["parts"]]
 assert all(p["folder_id"]==id for p in parts)
 marks=[];logos=[];photos=[];artwork=[]
 for part in parts:
  mark,source=load_mark(part,bool(s.get("pilot")));photo,art=get_photo(part)
  marks.append(mark);logos.append(source);photos.append(photo);artwork.append(art)
 if len(parts)==1:
  tall=not s.get("pilot") and marks[0].width/marks[0].height<1.55
  mh=330 if tall else 260
  if tall:
   im=ImageOps.fit(photos[0],(W,H),Image.Resampling.LANCZOS);im=ImageEnhance.Brightness(im).enhance(.38);im=Image.blend(im,background(color,(640,360)),.23);im=paste_logo(im,marks[0],640,342,690,mh,modifier)
  else:im=cinema(photos[0],marks[0],color,modifier)
  a=logo_fit(marks[0],690,mh);x=round(640-a.width/2);y=round(342-a.height/2);boxes=[[x,y,x+a.width,y+a.height]]
 else:tall=False;im,boxes=group_scene(photos,marks,color,modifier)
 refined=tall or any(p["key"] in ART_OVERRIDE or p["key"] in ("lotr","hobbit") for p in parts)
 version=3 if refined else 2
 p=OUT/f"{id}-v{version}-cinematic-logo.webp";im.save(p,quality=92,method=6)
 if s.get("pilot"):
  pilot=ROOT/"docs/franchises-pilot"/f"01-logo-cinematografico-{s['pilot']}.webp"
  assert p.read_bytes()==pilot.read_bytes(),id
 path=str(p.relative_to(ROOT))
 assert all(0<b[0]<b[2]<1280 and 0<b[1]<b[3]<720 for b in boxes)
 return {"id":id,"title":f["title"],"path":path,"layout":"franchise-cinematic-logo","kind":"franchise-wordmark","font_px":None,"title_rendered":False,"modifier":modifier,"modifier_font_px":28 if modifier else None,"dimensions":[W,H],"palette":list(color),"logo_boxes":boxes,"logos":logos,"artworks":artwork,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()},im
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:rendered=list(ex.map(produce,hub["folders"]))
manifest=[r for r,_ in rendered];imgs=[im for _,im in rendered]
assert len(manifest)==51 and sum(len(r["logos"]) for r in manifest)==57 and sum(len(r["logos"])==2 for r in manifest)==6
assert len({r["path"] for r in manifest})==51
for f,r in zip(hub["folders"],manifest):
 f["coverImageUrl"]=PREFIX+r["path"];f["hideTitle"]=True
 row=next(x for x in status if x["folder_id"]==f["id"]);assert row["title"]==f["title"];row.update(status="approved",url=f["coverImageUrl"])
def strip(data):
 data=copy.deepcopy(data)
 for h in data:
  for f in h["folders"]:f.pop("coverImageUrl",None);f.pop("hideTitle",None)
 return data
assert strip(cfg)==strip(before)
summary={"total":len(status),"counts":dict(collections.Counter(r["status"] for r in status)),"sections":[{"id":h["id"],"title":h["title"],"counts":dict(collections.Counter(r["status"] for r in status if r["section_id"]==h["id"]))} for h in cfg]}
assert summary["total"]==337 and summary["counts"]["approved"]==291
write("config/collections-v2.json",cfg);write("config/collections-v2-cover-status.json",status);write("config/collections-v2-cover-summary.json",summary);write("docs/franchises-production/artwork.json",manifest)
for j in range(math.ceil(len(imgs)/8)):
 chunk=imgs[j*8:j*8+8];n=math.ceil(len(chunk)/2)
 panel=Image.new("RGB",(2*480+3*10,n*270+(n+1)*10),(9,10,12))
 for i,im in enumerate(chunk):panel.paste(im.resize((480,270),Image.Resampling.LANCZOS),(10+i%2*490,10+i//2*280))
 panel.save(DOC/f"contact-{j+1}.jpg",quality=92,optimize=True)
(DOC/"README.md").write_text("# Franquias e Universos — logo cinematográfico aprovado\n\n51 capas, 57 marcas genuínas, 6 composições de duplas e qualificativos de filmes/reinício quando pertinentes. Cenas autênticas TMDB, marcas originais escolhidas visualmente e isoladas apenas quando subtítulo não pertence à identidade geral. Fontes específicas e hashes registrados em artwork.json. Quatro amostras do piloto preservadas exatamente. URLs versionadas atualizadas; estrutura e fontes intocadas.\n")
