"""Render a character-led nostalgia pilot using exact TMDB stills, not AI art.
Sources are provided via selected-sources.json and cached original JPEGs.
"""
import math, json, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
ROOT=Path(__file__).resolve().parent;W,H=1280,720
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';WHITE=(246,243,239)
SPECS={
 'warner':('Warner e Looney Tunes',(172,111,59)),
 'hanna':('Hanna-Barbera',(113,125,70)),
 'cn':('Cartoon Network',(79,125,161)),
}
def mix(a,b,t):return tuple(round(x*(1-t)+y*t) for x,y in zip(a,b))
def base(c):
 y,x=np.mgrid[0:H,0:W];t=.20*np.exp(-(((x-1100)/570)**2+((y-255)/440)**2));a=np.array([15,16,19]);b=np.array(c)
 arr=np.rint(a+(b-a)*t[...,None]).astype('uint8')
 return Image.fromarray(arr,'RGB')
def text(im,txt):
 d=ImageDraw.Draw(im);f=ImageFont.truetype(FONT,68);words=txt.split();lines=[];line=''
 for w in words:
  n=(line+' '+w).strip()
  if line and d.textlength(n,font=f)>540:lines.append(line);line=w
  else:line=n
 if line:lines.append(line)
 assert max(d.textlength(l,font=f) for l in lines)<=590
 val='\n'.join(lines);b=d.multiline_textbbox((0,0),val,font=f,spacing=6)
 d.multiline_text((80-b[0],H-100-b[3]),val,font=f,spacing=6,fill=WHITE)
def fit_image(raw,sz,background=(9,10,12)):
 art=ImageOps.contain(raw.convert('RGB'),sz,Image.Resampling.LANCZOS)
 im=Image.new('RGB',sz,background);im.paste(art,((sz[0]-art.width)//2,(sz[1]-art.height)//2));return im
def paste_mask(im,src,pos,radius):
 m=Image.new('L',src.size);ImageDraw.Draw(m).rounded_rectangle((0,0,src.width-1,src.height-1),radius=radius,fill=255);im.paste(src,pos,m)
def draw(raw,title,c,v):
 im=base(c);d=ImageDraw.Draw(im)
 if v==0:
  # CRT: deliberately nostalgic device, source frame preserved uncut and in full color.
  body=mix((15,17,20),c,.20);edge=mix((22,24,27),c,.66)
  d.rounded_rectangle((630,101,1228,559),50,fill=body,outline=edge,width=4)
  d.rounded_rectangle((652,127,1160,531),35,fill=(8,9,11),outline=mix(body,c,.25),width=3)
  paste_mask(im,fit_image(raw,(494,388)),(659,135),28)
  d=ImageDraw.Draw(im)
  for cy in (221,279):
   d.ellipse((1180,cy,1210,cy+30),fill=mix(body,c,.35),outline=edge,width=2)
   d.line((1195,cy+7,1195,cy+16),fill=(210,202,190),width=2)
  for y in range(342,447,12):d.line((1181,y,1209,y),fill=mix(body,c,.28),width=2)
  d.rounded_rectangle((698,557,763,571),5,fill=edge);d.rounded_rectangle((1090,557,1155,571),5,fill=edge)
 elif v==1:
  # Archive cel: two offset blank supporting cels, one full-color real animation frame.
  edge=mix((20,22,24),c,.60);fill=mix((17,19,22),c,.20)
  d.rounded_rectangle((657,124,1205,459),15,fill=fill,outline=edge,width=2)
  d.rounded_rectangle((633,151,1181,486),15,fill=mix(fill,c,.10),outline=edge,width=2)
  d.rounded_rectangle((615,184,1221,549),15,fill=mix((18,19,22),c,.36),outline=edge,width=3)
  paste_mask(im,fit_image(raw,(584,332)),(626,200),6)
  d=ImageDraw.Draw(im)
  for x in (665,726,787,848,909,970,1031,1092,1153):
   d.rounded_rectangle((x,188,x+17,196),2,fill=(12,14,16))
   d.rounded_rectangle((x,536,x+17,544),2,fill=(12,14,16))
 else:
  # Panorama: oversized, borderless real animation frame with restrained graphic corners.
  src=fit_image(raw,(630,390),(14,15,18));paste_mask(im,src,(622,127),6)
  d=ImageDraw.Draw(im);edge=mix((15,17,20),c,.75)
  # geometric annotation sits outside the artwork, no tint/scanline on characters.
  for x,y,sgn in [(608,113,1),(1263,113,-1)]:
   d.line((x,y,x+sgn*65,y),fill=edge,width=3);d.line((x,y,x,y+45),fill=edge,width=3)
  for x,y,sgn in [(608,531,1),(1263,531,-1)]:
   d.line((x,y,x+sgn*65,y),fill=edge,width=3);d.line((x,y,x,y-45),fill=edge,width=3)
  d.line((625,551,1250,551),fill=mix((15,17,20),c,.40),width=2)
 text(im,title);return im
if __name__=='__main__':
 sources=json.loads((ROOT/'selected-sources.json').read_text())
 out=ROOT/'rendered';out.mkdir(exist_ok=True)
 sheet=Image.new('RGB',(3*360+4*10,3*203+4*10),(5,5,5))
 for i,(group,(title,col)) in enumerate(SPECS.items()):
  r=sources[group];raw=Image.open(ROOT/(group+'.jpg')).convert('RGB')
  assert raw.width>=960
  for v in range(3):
   im=draw(raw,title,col,v);path=out/f'{group}-variant-{v+1}.webp'
   im.save(path,'WEBP',quality=93,method=5)
   sheet.paste(im.resize((360,203),Image.Resampling.LANCZOS),(10+v*370,10+i*213))
 sheet.save(out/'preview.jpg',quality=92,optimize=True)
 print('9 variations saved')
