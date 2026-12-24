"""Producer/corporate identity rule: authentic logos; theme/era cards use real scenes.
Correct ten nostalgia brand cards without changing their approved CRT geometry;
render all 15 Animation & Family folders in the chosen open-scene visual family.
"""
import argparse, hashlib, importlib.util, io, itertools, json, math, re, subprocess, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps
W,H=1280,720
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';WHITE=(246,243,239)
NOSTALGIA_BRANDS=['cartoons-warner-looney','cartoons-hanna-barbera','cartoons-mgm-tex-avery','cartoons-lantz-depatie','cartoons-disney-classics','cartoons-disney-tv','cartoons-cartoon-network','cartoons-nickelodeon','cartoons-fox-kids-jetix','cartoons-dreamworks-tv']
LEGACY_ANIMATION={'animation-disney','animation-pixar','animation-dreamworks'}
DIRECT_ANIMATION={'animation-ghibli':'ghibli','animation-family-illumination':'illumination','animation-family-warner-bros-animacoes':'warner-animation','classic-cartoons-adult-swim':'adult-swim','classic-cartoons-disney-junior':'disney-junior','classic-cartoons-pbs-animacoes':'pbs'}
PALETTES={
 'animation-recent':'#6c99b5','animation-great':'#8b6ba7','animation-disney':'#5983b1','animation-pixar':'#628daa',
 'animation-dreamworks':'#8474a8','animation-ghibli':'#669582','animation-family':'#ab6f43','animation-kids':'#8aaa69',
 'animation-adult':'#82649b','animation-family-illumination':'#b99b57','animation-family-warner-bros-animacoes':'#b18a49',
 'animation-family-animacao-musical':'#b96e65','classic-cartoons-adult-swim':'#7b8198','classic-cartoons-disney-junior':'#ae676c','classic-cartoons-pbs-animacoes':'#6287aa'}
def color(s):return tuple(int(s[i:i+2],16) for i in (1,3,5))
def mix(a,b,t):return tuple(round(x*(1-t)+y*t) for x,y in zip(a,b))
def load(path):
 s=importlib.util.spec_from_file_location(path.stem,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def download_to(url,p):
 if not p.exists():
  assert url.startswith('https://');p.parent.mkdir(parents=True,exist_ok=True)
  p.write_bytes(urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Nuvio Artwork Renderer'}),timeout=30).read())
 return p
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def normalize_logo(raw):
 im=raw.convert('RGBA');box=im.getchannel('A').getbbox();assert box;im=im.crop(box)
 a=np.asarray(im).copy();visible=a[:,:,:3][a[:,:,3]>185]
 sat=np.mean((visible.max(axis=1)-visible.min(axis=1))>35);lum=np.median(visible.mean(axis=1));variant='original mark colors'
 # Monochrome black vector/PNG marks have no visible contrast on the dark
 # family. Use their negative (white) form without altering the alpha shape.
 if sat<.05 and lum<115:
  a[:,:,:3]=(246,243,239);variant='monochrome white polarity; original alpha shape'
  im=Image.fromarray(a,'RGBA')
 return im,variant
def old_white_logo(raw):
 # Existing user artwork has white identity marks over a dark matte;
 # recover only the light mark, preserve antialiasing and silhouette.
 a=np.asarray(raw.convert('RGB')).astype(float);lum=a.mean(axis=2)
 alpha=np.uint8(np.clip((lum-68)/(230-68),0,1)*255)
 mask=Image.fromarray(alpha,'L');box=mask.getbbox();assert box
 im=Image.new('RGBA',raw.size,(246,243,239,0));im.putalpha(mask)
 return im.crop(box),'original white wordmark extracted from legacy cover'
def legacy_screen(raw):
 # Recover the authentic colored/white mark from the user's dark legacy matte.
 # Keep the original RGB, not a redrawn logo or a colored replacement.
 rgb=np.asarray(raw.convert('RGB')).astype(float);peak=rgb.max(axis=2);low=rgb.min(axis=2);sat=peak-low
 bright=np.clip((peak-62)/44,0,1);colour=np.clip((sat-27)/42,0,1)
 dark=np.clip((14-peak)/9,0,1)
 alpha=np.maximum(np.maximum(bright,colour),dark)
 # Restrict dark marks to the bounding envelope of clearly visible brand art.
 ys,xs=np.where((peak>95)|(sat>50));assert len(xs)>100
 box=(max(0,int(xs.min())-18),max(0,int(ys.min())-18),min(raw.width,int(xs.max())+19),min(raw.height,int(ys.max())+19))
 x0,y0,x1,y1=box
 a=np.uint8(np.rint(alpha[y0:y1,x0:x1]*255))
 mark=Image.fromarray(np.uint8(rgb[y0:y1,x0:x1]),'RGB').convert('RGBA');mark.putalpha(Image.fromarray(a,'L'))
 return canvas_logo(mark,(1280,720),(27,29,32))
def canvas_logo(im,size,bg):
 art=ImageOps.contain(im,(size[0]-30,size[1]-22),Image.Resampling.LANCZOS)
 canvas=Image.new('RGBA',size,(*bg,255));canvas.alpha_composite(art,((size[0]-art.width)//2,(size[1]-art.height)//2))
 return canvas.convert('RGB')
def animation_bg(c):
 y,x=np.mgrid[0:H,0:W];t=.19*np.exp(-(((x-1090)/620)**2+((y-220)/465)**2));a=np.array([15,16,19]);b=np.array(c)
 return Image.fromarray(np.rint(a+(b-a)*t[...,None]).astype('uint8'),'RGB')
def title(im,txt):
 f=ImageFont.truetype(FONT,68);d=ImageDraw.Draw(im);words=txt.replace(' · ',' ').split()
 for n in range(1,min(4,len(words))+1):
  fits=[]
  for cut in itertools.combinations(range(1,len(words)),n-1):
   s=(0,*cut,len(words));ls=[' '.join(words[a:b]) for a,b in zip(s,s[1:])]
   widths=[d.textlength(l,font=f) for l in ls]
   if max(widths)<=550:fits.append((max(widths)-min(widths),max(widths),ls))
  if fits:lines=min(fits)[2];break
 else:raise ValueError(txt)
 st='\n'.join(lines);b=d.multiline_textbbox((0,0),st,font=f,spacing=6);right=80+b[2]-b[0];assert right<=630
 d.multiline_text((80-b[0],620-b[3]),st,font=f,spacing=6,fill=WHITE)
 return lines,704-right
def star(d,cx,cy,r,col):
 pts=[]
 for i in range(8):
  t=(-math.pi/2)+i*math.pi/4;rr=r if i%2==0 else r*.30;pts.append((round(cx+rr*math.cos(t)),round(cy+rr*math.sin(t))))
 d.polygon(pts,fill=col)
def animation_scene(raw,txt,c):
 im=animation_bg(c);d=ImageDraw.Draw(im)
 d.ellipse((792,155,1420,672),fill=mix((16,18,21),c,.20));d.ellipse((931,322,1335,650),fill=mix((16,18,21),c,.25))
 d.polygon([(712,369),(1280,369),(1280,520),(1008,481)],fill=mix((20,22,24),c,.19))
 pic=ImageOps.fit(raw.convert('RGB'),(576,324),Image.Resampling.LANCZOS)
 mask=Image.new('L',(576,324));md=ImageDraw.Draw(mask);md.rounded_rectangle((0,0,575,323),radius=92,fill=255);md.rectangle((320,0,575,323),fill=255)
 im.paste(pic,(704,45),mask)
 d=ImageDraw.Draw(im);star(d,736,407,21,mix((22,24,27),c,.76));d.ellipse((1232,390,1252,410),fill=mix((19,21,23),c,.58))
 lines,gap=title(im,txt);return im,lines,gap
def animation_logo(mark,txt,c):
 im=animation_bg(c);d=ImageDraw.Draw(im)
 # Similar open forms, not a TV or a rigid enclosing card.
 d.ellipse((790,108,1370,631),fill=mix((16,18,21),c,.16));d.ellipse((933,303,1340,641),fill=mix((16,18,21),c,.20))
 star(d,709,86,17,mix((22,24,27),c,.70));d.ellipse((1240,407,1260,427),fill=mix((20,22,25),c,.45))
 art=ImageOps.contain(mark,(505,286),Image.Resampling.LANCZOS)
 im.paste(art,(730+(505-art.width)//2,100+(286-art.height)//2),art)
 lines,gap=title(im,txt);return im,lines,gap
def run(root,sourcefile,cache,out,nostalgia_script):
 old=json.loads((root/'config/collections-v2-original.json').read_text());d=json.loads((root/'config/collections-v2.json').read_text())
 F={f['id']:f for h in d for f in h['folders']};legacy={f['id']:f.get('coverImageUrl') for h in old for f in h['folders']}
 S=json.loads(sourcefile.read_text());nostalgia=load(nostalgia_script);results=[]
 def old_asset(id):
  url=legacy[id];assert url
  p=download_to(url,cache/'legacy'/(id+'.webp'))
  return Image.open(p).convert('RGB'),{'source_url':url,'source_sha256':digest(p),'kind':'legacy actual logo artwork'}
 def direct_asset(key):
  r=S['logos'][key];url=r['url']
  if url.endswith('.svg'):
   svg=download_to(url,cache/'logos'/(key+'.svg'));p=cache/'logos'/(key+'.png')
   if not p.exists():subprocess.run(['inkscape',str(svg),'--export-type=png','--export-filename='+str(p),'--export-width=1100'],check=True)
   sha=digest(svg)
  else:p=download_to(url,cache/'logos'/(key+'.png'));sha=digest(p)
  with Image.open(p) as raw:mark,variant=normalize_logo(raw)
  return mark,{**r,'source_sha256':sha,'kind':'actual logo','logo_variant':variant}
 def save(id,k,im,details):
  f=F[id];path=('covers/v2/desenhos/' if id in NOSTALGIA_BRANDS else 'covers/v2/animacao-familia/')+id+('-v2-crt-logo.webp' if id in NOSTALGIA_BRANDS else '-v2-'+k+'.webp')
  p=out/path;p.parent.mkdir(parents=True,exist_ok=True);im.save(p,'WEBP',quality=93,method=5)
  with Image.open(p) as x:assert x.size==(1280,720) and x.format=='WEBP';x.verify()
  results.append({'id':id,'title':f['title'],'path':path,'kind':k,'font_px':68,'sha256':digest(p),**details})
 for id in NOSTALGIA_BRANDS:
  c=nostalgia.color(nostalgia.PALETTES[id]);# keep the previously approved device and palette
  if id=='cartoons-mgm-tex-avery':
   mark,r=direct_asset('mgm');raw=canvas_logo(mark,(1280,720),(27,29,32));prov=[r]
  elif id=='cartoons-lantz-depatie':
   m1,r1=direct_asset('lantz');m2,r2=direct_asset('depatie');raw=Image.new('RGBA',(1280,720),(27,29,32,255))
   for index,mark in enumerate((m1,m2)):
    art=ImageOps.contain(mark,(1110,270),Image.Resampling.LANCZOS)
    raw.alpha_composite(art,((1280-art.width)//2,45+index*335+(270-art.height)//2))
   raw=raw.convert('RGB');prov=[r1,r2]
  else:raw,r=old_asset(id);raw=legacy_screen(raw);prov=[r]
  im,geo=nostalgia.render(raw,'brand',F[id]['title'],c)
  save(id,'logo',im,{'sources':prov,'color':nostalgia.PALETTES[id],**geo})
 family=next(h for h in d if h['id']=='hub-animation-family')['folders']
 assert len(family)==15
 for f in family:
  id=f['id'];c=color(PALETTES[id])
  if id in LEGACY_ANIMATION:
   raw,r=old_asset(id);mark,var=old_white_logo(raw);r['logo_variant']=var
   im,lines,gap=animation_logo(mark,f['title'],c);k='logo';prov=[r]
  elif id in DIRECT_ANIMATION:
   mark,r=direct_asset(DIRECT_ANIMATION[id]);im,lines,gap=animation_logo(mark,f['title'],c);k='logo';prov=[r]
  else:
   r=S['scenes'][id];url='https://image.tmdb.org/t/p/w1280'+r['backdrop_path'];p=download_to(url,cache/'scenes'/(id+'.jpg'))
   with Image.open(p) as raw:im,lines,gap=animation_scene(raw,f['title'],c)
   k='scene';prov=[{**r,'source_url':url,'source_sha256':digest(p),'kind':'genuine TMDB scene'}]
  save(id,k,im,{'sources':prov,'color':PALETTES[id],'lines':lines,'title_to_art_horizontal_gap_px':gap})
 assert len(results)==25 and len({r['sha256'] for r in results})==25
 assert len({r['color'] for r in results if r['id'] not in NOSTALGIA_BRANDS})==15
 docs=out/'docs/brand-animation-production';docs.mkdir(parents=True,exist_ok=True)
 (docs/'artwork.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
 for name,group in [('nostalgia',[r for r in results if r['id'] in NOSTALGIA_BRANDS]),('animation',[r for r in results if r['id'] not in NOSTALGIA_BRANDS])]:
  for i in range(0,len(group),9):
   rows=group[i:i+9];sheet=Image.new('RGB',(3*360+4*8,math.ceil(len(rows)/3)*203+(math.ceil(len(rows)/3)+1)*8),(8,10,12))
   for j,r in enumerate(rows):sheet.paste(Image.open(out/r['path']).resize((360,203),Image.Resampling.LANCZOS),(8+j%3*368,8+j//3*211))
   sheet.save(docs/f'{name}-contact-{i//9+1}.jpg',quality=91,optimize=True)
 print('25 distinct covers, 10 CRT corrections and 15 general animation/family renders.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--sources',type=Path);p.add_argument('--cache',type=Path);p.add_argument('--output',type=Path);p.add_argument('--nostalgia-script',type=Path)
 a=p.parse_args();run(a.root,a.sources or a.root/'docs/brand-animation-production/selected.json',a.cache or a.root/'.brand-art-cache',a.output or a.root,a.nostalgia_script or a.root/'scripts/render-nostalgia-v2.py')
