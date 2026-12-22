"""Procedural 16:9 covers for Descobrir. No generated artwork or external image dependencies."""
import json
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

ROOT=Path(__file__).resolve().parents[1]
W,H,S=1280,720,2
SIZE=(W*S,H*S)
DATA={
 "discover-trending":("trend",(36,88,86),["Em alta","agora"]),
 "discover-weekly-top":("selection",(62,58,91),["Seleções em","destaque"]),
 "discover-new-releases":("release",(39,71,101),["Lançamentos","recentes"]),
 "discover-streaming-new":("stream",(41,74,99),["Novidades no","streaming"]),
 "discover-top-rated":("rating",(96,62,78),["Melhores","avaliados"]),
 "discover-anticipated":("production",(91,73,53),["Grandes produções","em evidência"]),
 "discover-hidden-gems":("outside",(113,67,53),["Cinema fora","do circuito"]),
 "discover-cult-favorites":("cult",(88,66,96),["Cult e","favoritos"]),
 "discover-binge":("binge",(35,77,89),["Para","maratonar"]),
 "discover-community":("community",(65,84,76),["Curadoria da","comunidade"]),
 "discover-rediscovered":("rediscover",(93,71,50),["Redescobertos"]),
 "discover-cinema-mundial-em-alta":("world",(43,91,82),["Cinema mundial","em alta"]),
 "discover-animacao-em-evidencia":("animation",(91,62,97),["Animação em","evidência"]),
 "discover-classicos-para-redescobrir":("archive",(102,87,62),["Clássicos para","redescobrir"]),
}
def mix(a,b,t):return tuple(round(x+(y-x)*t) for x,y in zip(a,b))
def sc(p):return tuple(round(v*S) for v in p)
def poly(points):return [sc(p) for p in points]
DARK=(17,19,23);WHITE=(246,243,239)
def base(color):
 im=Image.new("RGB",SIZE,DARK)
 mask=Image.new("L",SIZE);d=ImageDraw.Draw(mask)
 d.ellipse(sc((666,-320,1590,545)),fill=76)
 mask=mask.filter(ImageFilter.GaussianBlur(205*S))
 return Image.composite(Image.new("RGB",SIZE,color),im,mask)
def shape(im,color,kind,bounds,points=None,radius=0,strength=1):
 mask=Image.new("L",SIZE); d=ImageDraw.Draw(mask)
 if kind=="polygon":d.polygon(poly(points),fill=255)
 elif kind=="round":d.rounded_rectangle(sc(bounds),radius=radius*S,fill=255)
 elif kind=="circle":d.ellipse(sc(bounds),fill=255)
 else:d.rectangle(sc(bounds),fill=255)
 light=mix(DARK,color,.96*strength);shadow=mix(DARK,color,.48*strength)
 # Subtle directional surface shading, independent of output resolution.
 top,bottom=round(bounds[1]*S),round(bounds[3]*S); shade=Image.new("RGB",SIZE,shadow);sd=ImageDraw.Draw(shade)
 for y in range(max(0,top),min(SIZE[1],bottom+1)):
  t=min(1,max(0,(y-top)/max(1,bottom-top)))
  sd.line((0,y,SIZE[0],y),fill=mix(light,shadow,t))
 im.paste(shade,(0,0),mask)
 return mask
def line(im,points,color,width=2):
 ImageDraw.Draw(im).line(poly(points),fill=color,width=width*S,joint="curve")
def outline(im,box,color,width=2,rounding=0):
 d=ImageDraw.Draw(im)
 if rounding:d.rounded_rectangle(sc(box),radius=rounding*S,outline=color,width=width*S)
 else:d.rectangle(sc(box),outline=color,width=width*S)
def ellipse(im,box,color,width=2):ImageDraw.Draw(im).ellipse(sc(box),outline=color,width=width*S)
def rect(im,c,b,strength=1,r=0):return shape(im,c,"round" if r else "rect",b,radius=r,strength=strength)
def polygon(im,c,points,strength=1):
 xs,ys=zip(*points);return shape(im,c,"polygon",(min(xs),min(ys),max(xs),max(ys)),points=points,strength=strength)
def motif(im,k,c):
 hi=mix(c,(181,190,190),.43);edge=mix(DARK,c,.90);mid=mix(DARK,c,.55)
 if k=="trend":
  for x,yt,yt2 in [(786,445,400),(898,385,315),(1010,299,215)]:
   polygon(im,c,[(x,yt),(x+98,yt2),(x+98,520),(x,520)])
   line(im,[(x,yt),(x+98,yt2)],hi,2)
 elif k=="selection":
  for i,(x,y) in enumerate([(815,225),(859,281),(903,337)]):
   rect(im,c,(x,y,x+218,y+141),.60+i*.15,9);outline(im,(x,y,x+218,y+141),edge,2,9)
  line(im,[(938,370),(1065,370)],hi,3)
 elif k=="release":
  for i in range(5):
   x=792+67*i; y=348-i*27
   polygon(im,c,[(x,y),(x+47,y-23),(x+47,512),(x,492)],.40+i*.13)
   line(im,[(x,y),(x+47,y-23)],edge if i<4 else hi,2)
 elif k=="stream":
  for i in range(3):
   ImageDraw.Draw(im).arc(sc((811+i*19,211+i*58,1130-i*19,491-i*18)),210,335,fill=hi if i==0 else edge,width=3*S)
  rect(im,c,(950,465,991,505),.92,6)
 elif k=="rating":
  for i,height in enumerate([85,145,210]):
   x=790+i*111;y=511-height
   rect(im,c,(x,y,x+91,511),.65+i*.14)
   polygon(im,hi,[(x,y),(x+30,y-17),(x+121,y-17),(x+91,y)],.75)
 elif k=="production":
  rect(im,c,(785,252,1125,479),.42,8)
  outline(im,(785,252,1125,479),edge,3,8)
  outline(im,(815,279,1095,452),hi,2,4)
  for x,y,dx,dy in [(775,242,30,30),(1135,242,-30,30),(775,489,30,-30),(1135,489,-30,-30)]:
   line(im,[(x+dx,y),(x,y),(x,y+dy)],hi,3)
 elif k=="outside":
  outline(im,(840,260,1058,478),hi,4)
  rect(im,c,(1004,211,1112,319),.96,0);line(im,[(1004,211),(1112,211)],hi,2)
 elif k=="cult":
  pts=[(955,225),(1068,292),(1068,427),(955,494),(842,427),(842,292)]
  polygon(im,c,pts,.64);line(im,pts+[pts[0]],edge,3)
  outline(im,(902,307,1008,413),hi,3)
 elif k=="binge":
  for i in range(4):
   x=775+84*i;rect(im,c,(x,280,x+77,483),.6+i*.10,22)
   line(im,[(x+18,287),(x+60,287)],edge,2)
 elif k=="community":
  for i,(x,y) in enumerate([(817,245),(961,245),(889,365)]):
   shape(im,c,"circle",(x,y,x+142,y+142),strength=.6+i*.14)
   ellipse(im,(x,y,x+142,y+142),edge,2)
 elif k=="rediscover":
  for i in range(3):
   x=796+i*39;y=246+i*39;outline(im,(x,y,x+220,y+220),hi if i==2 else edge,3,5)
  rect(im,c,(1030,477,1111,518),.85,5)
 elif k=="world":
  shape(im,c,"circle",(810,220,1110,520),strength=.55)
  ellipse(im,(810,220,1110,520),hi,3)
  ellipse(im,(865,220,1055,520),edge,2);ellipse(im,(926,220,994,520),edge,2)
  line(im,[(810,370),(1110,370)],edge,3)
  for y in (300,437):ImageDraw.Draw(im).arc(sc((815,y-35,1105,y+35)),0,180,fill=edge,width=2*S)
 elif k=="animation":
  for i,(x,y) in enumerate([(793,300),(875,243),(957,302)]):
   rect(im,c,(x,y,x+153,y+168),.52+i*.15,18);outline(im,(x,y,x+153,y+168),edge,2,18)
  shape(im,hi,"circle",(1001,351,1060,410),strength=.9)
 elif k=="archive":
  rect(im,c,(850,251,1090,489),.72)
  d=ImageDraw.Draw(im);d.ellipse(sc((859,260,1000,401)),fill=DARK);d.ellipse(sc((940,340,1081,481)),fill=DARK)
  line(im,[(850,251),(1090,251)],edge,2)

def font_for(size):
 p=os.environ.get("DISCOVER_FONT","/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
 return ImageFont.truetype(p,size*S)
def render(ident,title):
 k,c,lines=DATA[ident]
 assert " ".join(lines)==title
 im=base(c);motif(im,k,c)
 d=ImageDraw.Draw(im);size=76;f=font_for(size)
 while max(d.textlength(x,font=f) for x in lines)>625*S:
  size-=1;f=font_for(size)
 step=int(size*1.12);y=(H-(size+(len(lines)-1)*step))//2
 for t in lines:
  d.text(sc((75,y)),t,font=f,fill=WHITE,anchor="lt");y+=step
 return im.resize((W,H),Image.Resampling.LANCZOS)
def main():
 folders=json.loads((ROOT/"config/discover-preview.json").read_text())[0]["folders"]
 assert set(DATA)=={f["id"] for f in folders}
 out=ROOT/"covers/v2/descobrir";out.mkdir(parents=True,exist_ok=True)
 for f in folders:
  path=out/(f["id"]+".webp")
  render(f["id"],f["title"]).save(path,"WEBP",quality=90,method=6)
  with Image.open(path) as check:assert check.size==(1280,720) and check.format=="WEBP"
 print(f"{len(folders)} capas geradas.")
if __name__=="__main__":main()
