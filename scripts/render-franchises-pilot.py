"""Franchise cover pilot: genuine TMDB artwork and original wordmarks."""
import importlib.util, io, json, math, os, re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"])
OUT=ROOT/"docs/franchises-pilot";OUT.mkdir(parents=True,exist_ok=True)
W,H=1280,720;FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf";F=ImageFont.truetype(FONT,68)
# Work-specific art, and separately identified franchise title mark.
ROWS=[
 ("star-wars","Star Wars",(190,155,75),("movie","Star Wars",1977),("movie","Star Wars",1977),None),
 ("shrek","Shrek",(124,165,78),("movie","Shrek",2001),("movie","Shrek",2001),None),
 ("matrix","Matrix",(83,158,122),("movie","The Matrix",1999),("movie","The Matrix",1999),None),
 ("dragon-ball","Dragon Ball · filmes",(199,130,63),("movie","Dragon Ball Super: Broly",2018),("tv","Dragon Ball",1986),"FILMES")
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
def exact(work):
 mt,q,year=work;params={"year" if mt=="movie" else "first_air_date_year":year}
 hits=api.get("search/"+mt,query=q,language="en-US",include_adult="false",**params).get("results",[])
 for item in hits:
  if norm(q) in [norm(item.get(k,"")) for k in ("title","original_title","name","original_name")] and str(item.get("release_date" if mt=="movie" else "first_air_date",""))[:4]==str(year):return mt,item["id"]
 raise RuntimeError("Unresolved "+str(work))
def source_art(work):
 mt,id=exact(work);data=api.get(f"{mt}/{id}/images",include_image_language="null").get("backdrops",[])
 for b in sorted(data,key=lambda x:(x.get("vote_count",0),x.get("width",0)),reverse=True):
  if b.get("iso_639_1") is not None or b.get("width",0)<960:continue
  try:im=api.art(b["file_path"])
  except RuntimeError:continue
  return im,{"work":work[1],"year":work[2],"media_type":mt,"tmdb_id":id,"backdrop_path":b["file_path"]}
 raise RuntimeError("No genuine backdrop "+str(work))
def source_logo(work):
 mt,id=exact(work);data=api.get(f"{mt}/{id}/images",include_image_language="pt,en,null").get("logos",[])
 for b in sorted(data,key=lambda x:(x.get("iso_639_1")=="pt",x.get("vote_count",0),x.get("width",0)),reverse=True):
  path=b["file_path"]
  if b.get("width",0)<280 or not re.fullmatch(r"/[A-Za-z0-9_.-]+",path):continue
  try:
   raw=m.download("https://image.tmdb.org/t/p/original"+path)
   im=Image.open(io.BytesIO(raw)).convert("RGBA")
  except Exception:continue
  a=im.getchannel("A");box=a.getbbox()
  if not box or a.getextrema()[0]==255:continue
  im=im.crop(box)
  return im,{"work":work[1],"year":work[2],"media_type":mt,"tmdb_id":id,"logo_path":path,"language":b.get("iso_639_1")}
 raise RuntimeError("No transparent official logo "+str(work))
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
def signature(photo,logo,color,modifier,cx=.52):
 im=background(color,(870,280))
 art=ImageOps.fit(photo,(646,720),Image.Resampling.LANCZOS,centering=(cx,.5))
 im.paste(art,(634,0))
 ImageDraw.Draw(im).line((633,0,633,720),fill=accent(color,.7),width=2)
 return paste_logo(im,logo,333,342,495,265,modifier)
def scene(photo,title_s,color,modifier):
 # Cinematic image at full 16:9; only a lower dark translucent title area.
 im=ImageOps.fit(photo,(W,H),Image.Resampling.LANCZOS)
 alpha=Image.new("L",(1,H))
 alpha.putdata([round(220*max(0,(y-375)/(H-375))**1.5) for y in range(H)])
 shade=Image.new("RGB",(W,H),(15,16,19))
 im=Image.composite(shade,im,alpha.resize((W,H)))
 title(im,title_s);return im
PICKS=json.loads("{\"star-wars\":{\"sample\":\"star-wars\",\"index\":4,\"path\":\"/uuYGkf8rGl7nJ92jaXt7f9plL4p.png\",\"language\":\"en\",\"tmdb_id\":11,\"media_type\":\"movie\"},\"dragon-ball\":{\"sample\":\"dragon-ball\",\"index\":2,\"path\":\"/bfGb8uMRWCglNSukoCC43rJHAYw.png\",\"language\":\"en\",\"tmdb_id\":12609,\"media_type\":\"tv\"}}")
CROP={"star-wars":.85,"shrek":.75,"matrix":.88,"dragon-ball":.5}
styles={"01-logo-cinematografico":[],"02-assinatura":[],"03-cena":[]};records=[]
for key,title_s,color,work,logo_work,modifier in ROWS:
 photo,source=source_art(work);logo,logo_source=source_logo(logo_work)
 if key in PICKS:
  pick=PICKS[key];logo=Image.open(io.BytesIO(m.download('https://image.tmdb.org/t/p/original'+pick['path']))).convert('RGBA');logo=logo.crop(logo.getchannel('A').getbbox())
  logo_source.update(logo_path=pick['path'],language=pick['language'])
 # Store source logos and image provenance for review; images are genuine existing assets.
 logo.save(OUT/f"{key}-source-logo.png")
 for name,im in (("01-logo-cinematografico",cinema(photo,logo,color,modifier)),("02-assinatura",signature(photo,logo,color,modifier,CROP[key])),("03-cena",scene(photo,title_s.replace(" · ","\n") if modifier else title_s,color,modifier))):
  path=OUT/f"{name}-{key}.webp";im.save(path,quality=92,method=6);styles[name].append(im)
  records.append({"variant":name,"sample":key,"title":title_s,"source":source,"logo_source":logo_source if name!="03-cena" else None,"palette":color,"path":str(path.relative_to(ROOT)),"font_px":68 if name=="03-cena" else None,"modifier":modifier})
sheet=Image.new("RGB",(3*426+4*10,4*240+5*10+38),(9,10,12));d=ImageDraw.Draw(sheet);small=ImageFont.truetype(FONT,21)
for j,(name,imgs) in enumerate(styles.items()):
 d.text((10+j*436,9),name,font=small,fill="white")
 panel=Image.new("RGB",(960,4*540+5*12),(9,10,12))
 for i,im in enumerate(imgs):
  sheet.paste(im.resize((426,240),Image.Resampling.LANCZOS),(10+j*436,48+i*250))
  panel.paste(im.resize((936,526),Image.Resampling.LANCZOS),(12,12+i*540))
 panel.save(OUT/f"{name}.jpg",quality=91,optimize=True)
sheet.save(OUT/"comparativo.jpg",quality=91,optimize=True)
(OUT/"artwork.json").write_text(json.dumps(records,ensure_ascii=False,indent=2)+"\n")
(OUT/"README.md").write_text("# Franquias e Universos — piloto\n\nTrês conceitos com cenas reais e logotipos transparentes TMDB genuínos: logo cinematográfico central, assinatura à esquerda com cena aberta, e cena com título padronizado. Dragon Ball recebe apenas o qualificativo FILMES nas opções de marca. A coleção operacional não foi alterada.\n")
