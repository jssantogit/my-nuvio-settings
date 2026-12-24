"""Three proposed Animation & Family systems from genuine source artwork.
All art stays full-color, the established 68px title and generous safe area remain.
"""
import itertools,json,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter
import numpy as np
ROOT=Path(__file__).resolve().parent;W,H=1280,720;FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';WHITE=(246,243,239)
SPECS={'pixar':('Pixar',(98,141,172)), 'family':('Para toda a família',(171,111,67)), 'adult':('Animação adulta',(130,100,155))}
def mix(a,b,t):return tuple(round(x*(1-t)+y*t) for x,y in zip(a,b))
def bg(c):
 y,x=np.mgrid[0:H,0:W];t=.19*np.exp(-(((x-1090)/620)**2+((y-220)/465)**2));a=np.array([15,16,19]);b=np.array(c)
 return Image.fromarray(np.rint(a+(b-a)*t[...,None]).astype('uint8'),'RGB')
def title(im,txt):
 f=ImageFont.truetype(FONT,68);d=ImageDraw.Draw(im);words=txt.split()
 for n in range(1,min(4,len(words))+1):
  cuts=itertools.combinations(range(1,len(words)),n-1);fits=[]
  for cut in cuts:
   s=(0,*cut,len(words));ls=[' '.join(words[a:b]) for a,b in zip(s,s[1:])]
   widths=[d.textlength(l,font=f) for l in ls]
   if max(widths)<=550:fits.append((max(widths)-min(widths),max(widths),ls))
  if fits:lines=min(fits)[2];break
 else:raise ValueError(txt)
 st='\n'.join(lines);b=d.multiline_textbbox((0,0),st,font=f,spacing=6);right=80+b[2]-b[0]
 assert right<=630
 d.multiline_text((80-b[0],620-b[3]),st,font=f,spacing=6,fill=WHITE)
def image_window(raw,w,h,rad):
 pic=ImageOps.fit(raw,(w,h),Image.Resampling.LANCZOS)
 mask=Image.new('L',(w,h));ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),radius=rad,fill=255)
 return pic,mask
def star(d,cx,cy,r,col):
 pts=[]
 for i in range(8):
  t=(-math.pi/2)+i*math.pi/4;rr=r if i%2==0 else r*.30;pts.append((round(cx+rr*math.cos(t)),round(cy+rr*math.sin(t))))
 d.polygon(pts,fill=col)
def render(raw,txt,c,variant):
 im=bg(c);d=ImageDraw.Draw(im)
 if variant==0:
  # Soft shape: no rigid physical frame, distinct from CRT and filmstrip.
  d.ellipse((805,80,1280,555),fill=mix((16,18,21),c,.17))
  d.ellipse((690,152,830,292),fill=mix((16,18,21),c,.23))
  d.ellipse((1160,385,1244,469),fill=mix((16,18,21),c,.32))
  # Large soft rounded-corner real art, full original ratio.
  pic,mask=image_window(raw,536,302,72);im.paste(pic,(706,126),mask)
  d=ImageDraw.Draw(im)
  star(d,724,104,14,mix((21,23,26),c,.75));star(d,1231,463,22,mix((18,20,23),c,.65))
  d.ellipse((747,449,766,468),fill=mix((18,20,23),c,.52))
 elif variant==1:
  # Wide scene flows out to the right edge like a modern animated title card.
  # Full aspect ratio, no fade on any character and no device or rigid frame.
  d.ellipse((792,155,1420,672),fill=mix((16,18,21),c,.20))
  d.ellipse((931,322,1335,650),fill=mix((16,18,21),c,.25))
  d.polygon([(690,387),(1280,387),(1280,520),(1008,481)],fill=mix((20,22,24),c,.19))
  pic=ImageOps.fit(raw,(600,338),Image.Resampling.LANCZOS)
  mask=Image.new('L',(600,338));md=ImageDraw.Draw(mask)
  md.rounded_rectangle((0,0,599,337),radius=92,fill=255)
  md.rectangle((320,0,599,337),fill=255)
  im.paste(pic,(680,45),mask)
  d=ImageDraw.Draw(im);star(d,712,420,21,mix((22,24,27),c,.76))
  d.ellipse((1232,403,1252,423),fill=mix((19,21,23),c,.58))
 else:
  # Pure graphic: three soft, overlapping animation motion shapes and a spark.
  # Uses the same chromatic restraint as Films/Series, distinct silhouette.
  for bb,t in [((779,130,1119,470),.32),((952,191,1254,493),.22),((670,215,960,505),.16)]:
   d.ellipse(bb,fill=mix((16,18,21),c,t),outline=mix((18,20,23),c,.58),width=3)
  star(d,1000,305,109,mix((21,23,26),c,.82))
  star(d,1170,156,36,mix((21,23,26),c,.48))
  star(d,865,478,25,mix((21,23,26),c,.60))
 title(im,txt);return im
if __name__=='__main__':
 out=ROOT/'rendered';out.mkdir(exist_ok=True);sheet=Image.new('RGB',(3*360+4*10,3*203+4*10),(6,8,10))
 for i,(g,(txt,c)) in enumerate(SPECS.items()):
  raw=Image.open(ROOT/(g+'.jpg')).convert('RGB')
  for v in range(3):
   im=render(raw,txt,c,v);im.save(out/f'{g}-variant-{v+1}.webp',quality=93,method=5)
   sheet.paste(im.resize((360,203),Image.Resampling.LANCZOS),(10+v*370,10+i*213))
 sheet.save(out/'preview.jpg',quality=92,optimize=True)
