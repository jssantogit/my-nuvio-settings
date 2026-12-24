"""Programas de TV: three visual concepts using genuine TMDB backdrops.
No working collection or existing production covers are changed."""
import importlib.util, json, os, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"])
OUT=ROOT/"docs/tv-programs-pilot"
OUT.mkdir(parents=True,exist_ok=True)
W,H=1280,720
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
F=ImageFont.truetype(FONT,68)
ROWS=[
 ("culinaria","Culinária e\ngastronomia",(187,125,73),[("MasterChef",2010),("MasterChef Australia",2009),("Hell's Kitchen",2005)]),
 ("casas","Casas e\nreformas",(116,157,130),[("Grand Designs",1999),("Fixer Upper",2013),("Property Brothers",2011)]),
 ("talentos","Competições\ne talentos",(140,131,210),[("The Voice",2011),("America's Got Talent",2006),("The X Factor",2011)])
]
def norm(s):return "".join(c for c in s.casefold() if c.isalnum())
def source(works):
 for q,year in works:
  results=api.get("search/tv",query=q,language="en-US",first_air_date_year=year,include_adult="false").get("results",[])
  for match in results:
   if norm(q) not in (norm(match.get("name","")),norm(match.get("original_name",""))) or str(match.get("first_air_date",""))[:4]!=str(year):continue
   imgs=api.get(f"tv/{match['id']}/images",include_image_language="null").get("backdrops",[])
   for b in sorted(imgs,key=lambda b:(b.get("vote_count",0),b.get("width",0)),reverse=True):
    if b.get("width",0)<960 or b.get("iso_639_1") is not None:continue
    try: im=api.art(b["file_path"])
    except RuntimeError:continue
    return im,{"work":q,"year":year,"tmdb_id":match["id"],"backdrop_path":b["file_path"],"media_type":"tv"}
 raise RuntimeError("No acceptable genuine backdrop: "+str(works))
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
def studio(title_s,photo,color):
 im=background(color)
 # Portrait-like editorial window: genuinely cropped, no TV casing or letterbox.
 art=ImageOps.fit(photo,(540,480),Image.Resampling.LANCZOS,centering=(.5,.49))
 mask=Image.new("L",art.size);ImageDraw.Draw(mask).rounded_rectangle((0,0,539,479),radius=25,fill=255)
 im.paste(art,(680,85),mask)
 d=ImageDraw.Draw(im)
 d.rounded_rectangle((80,413,151,421),4,fill=accent(color))
 title(im,title_s)
 return im
def graphic(title_s,photo,color,kind):
 im=background(color,(980,320))
 d=ImageDraw.Draw(im)
 c=accent(color,.95); faint=accent(color,.38)
 # Clean pictograms rather than a TV-shaped container.
 d.arc((749,110,1195,556),204,349,fill=faint,width=3)
 d.arc((749,110,1195,556),24,169,fill=faint,width=3)
 if kind=="culinaria":
  d.arc((810,191,1130,480),180,360,fill=c,width=15)
  d.line((810,336,1130,336),fill=c,width=15)
  d.ellipse((954,171,986,203),outline=c,width=8)
  d.rounded_rectangle((795,352,1145,373),10,fill=c)
  d.arc((868,235,1050,388),197,259,fill=faint,width=6)
 elif kind=="casas":
  d.line([(819,325),(971,194),(1123,325)],fill=c,width=16,joint="curve")
  d.line([(855,306),(855,460),(1087,460),(1087,306)],fill=c,width=15,joint="curve")
  d.rounded_rectangle((950,365,996,459),5,outline=c,width=10)
  d.rectangle((880,330,925,373),outline=c,width=8)
  d.rectangle((1017,330,1062,373),outline=c,width=8)
 else:
  d.rounded_rectangle((926,155,1024,350),49,outline=c,width=15)
  for y in (204,234,264):d.line((944,y,1006,y),fill=faint,width=6)
  d.arc((891,215,1059,399),0,180,fill=c,width=14)
  d.line((975,399,975,465),fill=c,width=14)
  d.rounded_rectangle((917,461,1033,477),8,fill=c)
 title(im,title_s)
 return im
def live(title_s,photo,color):
 im=background(color,(1110,170))
 # Edge-to-edge polygonal photo, distinct from literal device and picture frame.
 art=ImageOps.fit(photo,(620,720),Image.Resampling.LANCZOS,centering=(.46,.5))
 mask=Image.new("L",(620,720));ImageDraw.Draw(mask).polygon([(115,0),(619,0),(619,719),(0,719)],fill=255)
 im.paste(art,(660,0),mask)
 d=ImageDraw.Draw(im)
 d.line([(775,0),(660,719)],fill=accent(color,.85),width=4)
 # Small abstract broadcast signal, with no secondary text competing with title.
 for x,h in [(83,13),(101,27),(119,19),(137,37)]:
  d.rounded_rectangle((x,412-h,x+8,412),4,fill=accent(color))
 title(im,title_s)
 return im
manifest=[]; styles={"01-editorial":[],"02-grafico":[],"03-transmissao":[]}
for key,label,color,works in ROWS:
 photo,record=source(works)
 for name,im in (("01-editorial",studio(label,photo,color)),("02-grafico",graphic(label,photo,color,key)),("03-transmissao",live(label,photo,color))):
  path=OUT/f"{name}-{key}.webp"
  im.save(path,quality=92,method=6)
  styles[name].append(im)
  manifest.append({"variant":name,"sample":key,"title":label.replace("\n"," "),"font_px":68,"size":[W,H],"path":str(path.relative_to(ROOT)),"source":None if name=="02-grafico" else record,"palette":color})
small=ImageFont.truetype(FONT,25)
for name,images in styles.items():
 sh=Image.new("RGB",(960,3*540+4*12),(9,10,12))
 for i,im in enumerate(images):sh.paste(im.resize((936,526),Image.Resampling.LANCZOS),(12,12+i*540))
 sh.save(OUT/f"{name}.jpg",quality=91,optimize=True)
sheet=Image.new("RGB",(3*426+4*10,3*240+4*10+38),(9,10,12));d=ImageDraw.Draw(sheet)
for j,(name,images) in enumerate(styles.items()):
 d.text((10+j*436,9),name,font=small,fill=(246,244,241))
 for i,im in enumerate(images):sheet.paste(im.resize((426,240),Image.Resampling.LANCZOS),(10+j*436,48+i*250))
sheet.save(OUT/"comparativo.jpg",quality=91,optimize=True)
(OUT/"artwork.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
(OUT/"README.md").write_text("# Programas de TV — piloto\n\nTrês propostas com tipografia 68 px sobre base escura. Fotografias TMDB reais e pictogramas vetoriais desenhados programaticamente. Nenhuma capa operacional foi substituída.\n\n- 01: editorial com janela fotográfica aberta, sem moldura de TV.\n- 02: pictograma temático, sem fotografia.\n- 03: transmissão moderna, cena aberta de ponta a ponta à direita.\n")
