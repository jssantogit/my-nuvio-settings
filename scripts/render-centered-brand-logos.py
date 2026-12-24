"""Centered, logo-only brand covers. Background accent colors are derived from
the genuine logo, rather than assigned arbitrary colors.
"""
import argparse, hashlib, importlib.util, json, math, subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps
import numpy as np
W,H=1280,720
NEUTRAL=(132,132,132)
def load(path):
 s=importlib.util.spec_from_file_location(path.stem,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def extract_legacy(raw):
 rgb=np.asarray(raw.convert('RGB')).astype(float);peak=rgb.max(axis=2);sat=peak-rgb.min(axis=2)
 bright=np.clip((peak-62)/44,0,1);colour=np.clip((sat-27)/42,0,1);dark=np.clip((14-peak)/9,0,1)
 alpha=np.maximum(np.maximum(bright,colour),dark)
 ys,xs=np.where((peak>95)|(sat>50));assert len(xs)>100
 x0,y0,x1,y1=max(0,int(xs.min())-18),max(0,int(ys.min())-18),min(raw.width,int(xs.max())+19),min(raw.height,int(ys.max())+19)
 mark=Image.fromarray(np.uint8(rgb[y0:y1,x0:x1]),'RGB').convert('RGBA')
 mark.putalpha(Image.fromarray(np.uint8(np.rint(alpha[y0:y1,x0:x1]*255)),'L'))
 return mark.crop(mark.getchannel('A').getbbox())
def palette(mark):
 a=np.asarray(mark.convert('RGBA'));pix=a[:,:,:3][a[:,:,3]>160].astype(np.float32)
 if not len(pix):raise ValueError('empty logo')
 mx=pix.max(axis=1);mn=pix.min(axis=1);delta=mx-mn
 sat=delta/np.maximum(mx,1);keep=(delta>=35)&(sat>=.31)&(mx>=75)
 # Pure black/white identity gets a neutral charcoal cover.
 if np.count_nonzero(keep)<max(100,len(pix)*.008):return [NEUTRAL]
 rgb=pix[keep];mx=mx[keep];delta=delta[keep]
 hsv=np.asarray(Image.fromarray(np.uint8(rgb.reshape(1,-1,3)),'RGB').convert('HSV')).reshape(-1,3)
 h=hsv[:,0].astype(int)*36//256
 weights=np.bincount(h,weights=(delta+20),minlength=36);weights=weights+np.roll(weights,1)+np.roll(weights,-1);chosen=[]
 for k in sorted(range(36),key=lambda k:-weights[k]):
  if weights[k] < max(1,weights.max()*.12):continue
  if any(min((k-i)%36,(i-k)%36)<=3 for i in chosen):continue
  chosen.append(k)
  if len(chosen)==2:break
 colors=[]
 for k in chosen:
  dist=np.minimum((h-k)%36,(k-h)%36);v=rgb[dist<=1]
  # Preserve hue, use robust median actual pixel color.
  colors.append(tuple(np.uint8(np.clip(np.median(v,axis=0),0,255)).tolist()))
 return colors or [NEUTRAL]
def background(cols):
 yy,xx=np.mgrid[0:H,0:W];a=np.ones((H,W,3))*np.array([15.,16.,18.])
 if cols==[NEUTRAL]:
  z=np.exp(-(((xx-W/2)/650)**2+((yy-H/2)/480)**2));a+=z[...,None]*np.array([9.,9.,9.])
 else:
  for j,c in enumerate(cols):
   cx=640 if len(cols)==1 else (440 if j==0 else 840)
   z=np.exp(-(((xx-cx)/610)**2+((yy-360)/442)**2))
   t=.16 if len(cols)==1 else .105
   a+=z[...,None]*t*(np.array(c)-np.array([15,16,18]))
 return Image.fromarray(np.uint8(np.clip(np.rint(a),0,255)),'RGB')
def group_marks(marks):
 if len(marks)==1:return marks[0]
 # One centered lockup for the two names represented by distinct genuine marks.
 canvas=Image.new('RGBA',(960,540))
 for j,mark in enumerate(marks):
  a=ImageOps.contain(mark,(860,220),Image.Resampling.LANCZOS)
  canvas.alpha_composite(a,((960-a.width)//2,25+j*270+(220-a.height)//2))
 return canvas.crop(canvas.getchannel('A').getbbox())
def render(mark):
 mark=mark.crop(mark.getchannel('A').getbbox())
 cols=palette(mark);im=background(cols)
 art=ImageOps.contain(mark,(800,420),Image.Resampling.LANCZOS)
 x=(W-art.width)//2;y=(H-art.height)//2
 im.paste(art,(x,y),art)
 assert abs(x+art.width/2-W/2)<=1 and abs(y+art.height/2-H/2)<=1
 return im,cols,[x,y,x+art.width,y+art.height]
def run(root,cache,out,prior_script,sourcefile):
 prior=load(prior_script)
 old=json.loads((root/'config/collections-v2-original.json').read_text());d=json.loads((root/'config/collections-v2.json').read_text())
 F={f['id']:f for h in d for f in h['folders']};legacy={f['id']:f.get('coverImageUrl') for h in old for f in h['folders']}
 S=json.loads(sourcefile.read_text());results=[]
 def direct(key):
  r=S['logos'][key];url=r['url']
  if url.endswith('.svg'):
   svg=prior.download_to(url,cache/'logos'/(key+'.svg'));p=cache/'logos'/(key+'.png')
   if not p.exists():subprocess.run(['inkscape',str(svg),'--export-type=png','--export-filename='+str(p),'--export-width=1100'],check=True)
   sha=prior.digest(svg)
  else:p=prior.download_to(url,cache/'logos'/(key+'.png'));sha=prior.digest(p)
  with Image.open(p) as raw:mark,variant=prior.normalize_logo(raw)
  return mark,{**r,'source_sha256':sha,'logo_variant':variant,'kind':'actual logo'}
 def old_asset(id,monochrome=False):
  url=legacy[id];assert url
  p=prior.download_to(url,cache/'legacy'/(id+'.webp'))
  with Image.open(p) as raw:
   if monochrome:mark,variant=prior.old_white_logo(raw.convert('RGB'))
   else:mark=extract_legacy(raw);variant='original colors; logo isolated from legacy matte'
  return mark,{'source_url':url,'source_sha256':prior.digest(p),'kind':'legacy actual logo artwork','logo_variant':variant}
 def save(id,marks,provenance):
  im,cols,box=render(group_marks(marks));section='desenhos' if id.startswith('cartoons-') else 'animacao-familia'
  path='covers/v2/'+section+'/'+id+'-v2-logo-centered.webp';p=out/path;p.parent.mkdir(parents=True,exist_ok=True);im.save(p,'WEBP',quality=94,method=5)
  with Image.open(p) as ck:assert ck.size==(1280,720) and ck.format=='WEBP';ck.verify()
  # No separate title, no TV, no frame, no ornaments; actual mark alone.
  results.append({'id':id,'title':F[id]['title'],'path':path,'kind':'logo','title_rendered':False,'font_px':None,'layout':'centered-logo-only','logo_box':box,'palette':['#%02x%02x%02x'%c for c in cols],'palette_source':'actual logo visible RGB; neutral for monochrome','sources':provenance,'sha256':prior.digest(p)})
 for id in prior.NOSTALGIA_BRANDS:
  if id=='cartoons-mgm-tex-avery':m,r=direct('mgm');save(id,[m],[r])
  elif id=='cartoons-lantz-depatie':
   m1,r1=direct('lantz');m2,r2=direct('depatie');save(id,[m1,m2],[r1,r2])
  else:m,r=old_asset(id);save(id,[m],[r])
 family=next(h for h in d if h['id']=='hub-animation-family')['folders']
 for f in family:
  id=f['id']
  if id in prior.LEGACY_ANIMATION:m,r=old_asset(id,True);save(id,[m],[r])
  elif id in prior.DIRECT_ANIMATION:m,r=direct(prior.DIRECT_ANIMATION[id]);save(id,[m],[r])
 assert len(results)==19 and len({r['sha256'] for r in results})==19
 docs=out/'docs/centered-brand-logos';docs.mkdir(parents=True,exist_ok=True)
 (docs/'artwork.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
 print('19 centered brand cards; logo colors derive background.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--cache',type=Path);p.add_argument('--output',type=Path);p.add_argument('--prior-script',type=Path);p.add_argument('--sources',type=Path)
 a=p.parse_args();run(a.root,a.cache or a.root/'.brand-art-cache',a.output or a.root,a.prior_script or a.root/'scripts/render-brand-animation-production.py',a.sources or a.root/'docs/brand-animation-production/selected.json')
