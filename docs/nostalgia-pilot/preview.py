"""Three retro-TV visual alternatives from the user's existing real logos.
The final composition is code-native, using the approved 68px footer.
"""
from pathlib import Path
import math,random
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter
ROOT=Path(__file__).resolve().parent;W,H=1280,720
fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
SPECS=[('cartoons-warner-looney','Warner e Looney Tunes',(145,104,54)),('cartoons-hanna-barbera','Hanna-Barbera',(117,105,73)),('cartoons-cartoon-network','Cartoon Network',(90,119,141))]
def bg(c):
 im=Image.new('RGB',(W,H));vals=[]
 for y in range(H):
  for x in range(W):
   t=.18*math.exp(-(((x-1090)/580)**2+((y-240)/440)**2))
   vals.append(tuple(round((15,16,19)[k]*(1-t)+c[k]*t) for k in range(3)))
 im.putdata(vals);return im
def title(im,txt):
 d=ImageDraw.Draw(im);f=ImageFont.truetype(fontpath,68);words=txt.split();lines=[];l=''
 for w in words:
  n=(l+' '+w).strip()
  if d.textlength(n,font=f)>560 and l:lines.append(l);l=w
  else:l=n
 if l:lines.append(l)
 s='\n'.join(lines);b=d.multiline_textbbox((0,0),s,font=f,spacing=6)
 d.multiline_text((80-b[0],H-100-b[3]),s,font=f,spacing=6,fill=(246,243,239))
def screen_src(path,sz):
 src=Image.open(path).convert('RGB')
 # Determine the actual emblem bounds from its contrast against the old dark matte.
 import numpy as np
 a=np.asarray(src);mask=np.max(a,axis=2)>75
 ys,xs=np.where(mask)
 x0,y0,x1,y1=max(0,int(xs.min())-65),max(0,int(ys.min())-65),min(src.width,int(xs.max())+66),min(src.height,int(ys.max())+66)
 crop=src.crop((x0,y0,x1,y1))
 art=ImageOps.contain(crop,(sz[0]-18,sz[1]-18),Image.Resampling.LANCZOS)
 canvas=Image.new('RGB',sz,(26,27,29))
 canvas.paste(art,((sz[0]-art.width)//2,(sz[1]-art.height)//2))
 return canvas
def mix(a,b,t):return tuple(round(x*(1-t)+y*t) for x,y in zip(a,b))
def rounded_clip(im,src,box,rad):
 m=Image.new('L',src.size);ImageDraw.Draw(m).rounded_rectangle((0,0,src.width-1,src.height-1),radius=rad,fill=255);im.paste(src,box,m)
def build(id,txt,c,v):
 im=bg(c);d=ImageDraw.Draw(im);path=ROOT/(id+'.webp')
 if v==0:
  # Real logo inside a distinctive nostalgic CRT cabinet; dark, restrained.
  box=(685,120,1203,533);d.rounded_rectangle(box,45,fill=mix((19,21,23),c,.16),outline=mix((20,21,24),c,.60),width=4)
  d.rounded_rectangle((711,146,1151,497),38,fill=(8,9,11),outline=mix((16,17,20),c,.36),width=2)
  rounded_clip(im,screen_src(path,(424,334)),(719,154),31)
  d=ImageDraw.Draw(im)
  for cy in (219,274):
   d.ellipse((1164,cy,1190,cy+26),fill=mix((25,26,28),c,.55),outline=mix((15,16,18),c,.9),width=2)
  for y in range(334,418,12):d.line((1166,y,1188,y),fill=mix((18,19,21),c,.35),width=2)
  d.rounded_rectangle((755,531,810,548),5,fill=mix((17,18,20),c,.5));d.rounded_rectangle((1080,531,1135,548),5,fill=mix((17,18,20),c,.5))
 elif v==1:
  # Free-standing logo panel, preserving the artifact itself without recoloring.
  src=screen_src(path,(520,410));mask=Image.new('L',src.size,255)
  pix=mask.load()
  for y in range(src.height):
   for x in range(src.width):
    t=min(1,x/80,(src.width-1-x)/80,y/75,(src.height-1-y)/75);pix[x,y]=round(255*(max(0,t)**2*(3-2*max(0,t))))
  im.paste(src,(690,105),mask)
 else:
  # Pure graphic alternative: low-contrast retro TV as a symbol, no character/logo.
  stroke=mix((17,19,22),c,.6);body=mix((18,20,23),c,.28)
  d.rounded_rectangle((711,142,1190,514),45,fill=body,outline=stroke,width=4)
  d.rounded_rectangle((741,170,1120,476),36,fill=mix((12,13,17),c,.15),outline=stroke,width=3)
  d.ellipse((1140,215,1168,243),outline=stroke,width=3);d.ellipse((1140,268,1168,296),outline=stroke,width=3)
  d.line((905,141,851,85),fill=stroke,width=4);d.line((905,141,963,80),fill=stroke,width=4)
  d.rounded_rectangle((775,514,831,531),3,fill=stroke);d.rounded_rectangle((1070,514,1126,531),3,fill=stroke)
  for y in range(205,454,24):d.line((756,y,1105,y),fill=mix(body,c,.08),width=1)
 title(im,txt);return im
if __name__=='__main__':
 sheet=Image.new('RGB',(3*320+4*8,3*180+4*8),(5,5,5))
 for i,(id,txt,col) in enumerate(SPECS):
  for j in range(3):
   im=build(id,txt,col,j);im.save(ROOT/f'{id}-variant-{j+1}.webp','WEBP',quality=93,method=5)
   sheet.paste(im.resize((320,180),Image.Resampling.LANCZOS),(8+j*328,8+i*188))
 sheet.save(ROOT/'nostalgia-concepts.jpg',quality=91)
