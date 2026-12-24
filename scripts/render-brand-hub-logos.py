"""Render authentic centered logo-only cards; retain approved brand marks."""
import argparse,hashlib,importlib.util,json,math,subprocess,urllib.request
from pathlib import Path
import numpy as np
from scipy.ndimage import binary_propagation
from PIL import Image,ImageOps
W,H=1280,720
P='https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/'
def load(p):
 s=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fetch(url,p):
 if not p.exists():
  p.parent.mkdir(parents=True,exist_ok=True)
  p.write_bytes(urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Nuvio Artwork Renderer'}),timeout=35).read())
 return p
def transparent_mark(im,id):
 a=np.asarray(im.convert('RGBA')).copy();rgb=a[:,:,:3].astype(float);alpha=a[:,:,3]
 if alpha.min()<100:
  return im.convert('RGBA'),None,'transparent original'
 # Provider tile: preserve the mark, remove only exterior background; its
 # real brand colors (if any) remain available as palette evidence.
 h,w=alpha.shape;edge=np.concatenate([rgb[0],rgb[-1],rgb[:,0],rgb[:,-1]])
 border=np.median(edge,axis=0)
 dark=rgb.max(axis=2);low=rgb.min(axis=2);sat=dark-low
 if id=='streaming-globoplay':
  # White type over genuine red/orange gradient tile.
  aa=np.clip((low-135)/100,0,1)*np.clip((60-sat)/45,0,1)
  a[:,:,3]=np.uint8(np.rint(255*aa));a[:,:,:3]=255
 else:
  distance=np.linalg.norm(rgb-border,axis=2);allowed=distance<48
  seed=np.zeros((h,w),bool);seed[0]=allowed[0];seed[-1]=allowed[-1];seed[:,0]=allowed[:,0];seed[:,-1]=allowed[:,-1]
  external=binary_propagation(seed,mask=allowed)
  if external.mean()<.09:
   # A graduated background may not be a single color; preserve complete
   # icon rather than destroying logo. The old supplied wordmarks are used
   # for Disney+, Paramount+, Max, Netflix, Apple TV and Crunchyroll.
   return im.convert('RGBA'),im.convert('RGBA'),'opaque official icon retained'
  a[:,:,3]=np.where(external,0,255).astype('uint8')
 mark=Image.fromarray(a,'RGBA');assert mark.getchannel('A').getbbox(),id
 return mark,im.convert('RGBA'),'official tile exterior removed; original tile palette retained'
def contrast(mark,id):
 a=np.asarray(mark.convert('RGBA')).copy();rgb=a[:,:,:3].astype(float);opaque=a[:,:,3]>128;v=rgb[opaque]
 luma=(v*[.2126,.7152,.0722]).sum(1);sat=v.max(1)-v.min(1)
 if np.mean(sat>32)<.045 and np.median(luma)<115:
  a[:,:,:3]=255-a[:,:,:3]
  return Image.fromarray(a,'RGBA'),'monochrome negative polarity, original alpha'
 mixed={'streaming-peacock-nbc','tv-programs-motortrend','tv-programs-smithsonian-channel','tv-programs-cooking-channel','tv-history-channel','tv-national-geographic','brand-bones','brand-sony-pictures','brand-wit-studio'}
 if id in mixed:
  # Only wordmark's neutral black ink switches polarity. Preserve all
  # colored parts of the official symbol, including black interior details
  # of the colorful BONES symbol and Sony mark.
  mask=(rgb.max(2)<65)&((rgb.max(2)-rgb.min(2))<24)&(a[:,:,3]>0)
  if id=='brand-bones':mask[:,:int(a.shape[1]*.22)]=False
  if id=='brand-sony-pictures':mask[:,:int(a.shape[1]*.18)]=False
  if id=='streaming-peacock-nbc':mask[:,:int(a.shape[1]*.48)]=False
  a[:,:,:3][mask]=np.clip(245-rgb[mask]*.45,0,255).astype('uint8')
  return Image.fromarray(a,'RGBA'),'negative neutral wordmark ink; colored symbol unchanged'
 if id in {'brand-paramount-pictures','brand-mappa','brand-universal','streaming-tv-tokyo','streaming-telecine'}:
  # Normalize low-luminance colored ink to a legible lighter shade of the
  # same source hue, never change the shape/alpha or the extracted palette.
  luma=(rgb*np.array([.2126,.7152,.0722])).sum(2)
  mask=(luma<100)&(rgb.max(2)<150)&((rgb.max(2)-rgb.min(2))>22)&(a[:,:,3]>0)
  t=np.clip((150-luma[mask])/(255-luma[mask]),0,.72)
  a[:,:,:3][mask]=np.uint8(np.rint(rgb[mask]+(255-rgb[mask])*t[:,None]))
  return Image.fromarray(a,'RGBA'),'low luminance ink adapted to light shade of identical source hue'
 return mark,'original logo colors'
def legacy_wordmark(raw,id):
 rgb=np.asarray(raw.convert('RGB')).astype(float);hi=rgb.max(2);lo=rgb.min(2);sat=hi-lo
 if id in {'streaming-disney','streaming-paramount','streaming-max'}:
  # Wordmark over colored legacy backdrop. Isolate white lettering/bright arc.
  if id=='streaming-disney':a=np.maximum(np.clip((lo-100)/130,0,1),np.clip((hi-150)/85,0,1)*np.clip((sat-60)/100,0,1))
  else:a=np.clip((lo-92)/143,0,1)
 else:a=np.maximum(np.clip((hi-75)/95,0,1),np.clip((sat-28)/72,0,1))
 m=Image.fromarray(np.uint8(np.rint(a*255)),'L');out=raw.convert('RGBA');out.putalpha(m)
 return out,'genuine legacy centered wordmark; old background isolated'
def run(root,brand_spec,selected,cache,out,pr_script,center_script,legacy_file,previous_center):
 prior=load(pr_script);center=load(center_script)
 spec=json.loads(brand_spec.read_text());src={r['id']:r for r in json.loads(selected.read_text())}
 legacydb=json.loads(legacy_file.read_text());old_legacy={f['id']:f.get('coverImageUrl') for h in legacydb for f in h['folders']}
 reused={r['id']:r for r in json.loads(previous_center.read_text())};brand_src=json.loads((root/'docs/brand-animation-production/selected.json').read_text())
 results=[]
 old_preferred={'streaming-netflix','streaming-disney','streaming-max','streaming-apple','streaming-paramount','streaming-crunchyroll'}
 seen=set()
 for f in spec:
  id=f['id'];title=f['title'];k=f['kind']
  if k=='reuse':
   r=dict(reused[id]);r['title']=title;r['reused_exact_asset']=True;results.append(r);continue
  if k=='cached-logo':
   r=brand_src['logos'][f['key']];url=r['url'];loc=cache/'cached'/(f['key']+('.svg' if url.endswith('.svg') else '.png'))
   loc=fetch(url,loc);rawpath=loc
   if url.endswith('.svg'):
    rawpath=loc.with_suffix('.png')
    if not rawpath.exists():subprocess.run(['inkscape',str(loc),'--export-type=png','--export-filename='+str(rawpath),'--export-width=1400'],check=True)
   mark=Image.open(rawpath).convert('RGBA');base_mark=mark;variant='actual logo';prov={**r,'source_sha256':digest(loc)}
  elif id in old_preferred:
   url=old_legacy[id];p=fetch(url,cache/'legacy'/(id+'.webp'));raw=Image.open(p).convert('RGB');mark,variant=legacy_wordmark(raw,id)
   base_mark=raw.convert('RGBA') if id in {'streaming-disney','streaming-paramount','streaming-max'} else mark
   prov={'kind':'legacy authentic platform wordmark','source_url':url,'source_sha256':digest(p),'source_id':src.get(id,{}).get('source_id'),'note':'Max uses its own logo, not HBO Max Amazon Channel combination.' if id=='streaming-max' else 'user legacy branded source'}
  else:
   r=src[id];url=r['url'];p=fetch(url,cache/'raw'/(id+('.svg' if url.endswith('.svg') else '.png')))
   rawpath=p
   if url.endswith('.svg'):
    rawpath=p.with_suffix('.png')
    if not rawpath.exists():subprocess.run(['inkscape',str(p),'--export-type=png','--export-filename='+str(rawpath),'--export-width=1500'],check=True)
   raw=Image.open(rawpath).convert('RGBA')
   mark,tile,variant=transparent_mark(raw,id);base_mark=tile or mark
   prov={**r,'source_sha256':digest(p)}
  bbox=mark.getchannel('A').getbbox();assert bbox,id
  mark=mark.crop(bbox);colors=center.palette(base_mark)
  mark,adapt=contrast(mark,id)
  # Contrast variant alters only low-light ink; palette is derived from unmodified actual mark.
  im=center.background(colors);art=ImageOps.contain(mark,(800,420),Image.Resampling.LANCZOS);x=(W-art.width)//2;y=(H-art.height)//2
  im.paste(art,(x,y),art)
  path='covers/v2/brands/'+id+'-v1-logo-centered.webp';dst=out/path;dst.parent.mkdir(parents=True,exist_ok=True);im.save(dst,'WEBP',quality=94,method=5)
  with Image.open(dst) as ck:assert ck.size==(1280,720) and ck.format=='WEBP';ck.verify()
  result={'id':id,'title':title,'path':path,'kind':'logo','font_px':None,'title_rendered':False,'layout':'centered-logo-only','logo_box':[x,y,x+art.width,y+art.height],'palette':['#%02x%02x%02x'%c for c in colors],'palette_source':'original logo and official brand tile colors; neutral for monochrome','sources':[prov],'logo_variant':variant+'; '+adapt,'sha256':digest(dst),'reused_exact_asset':False}
  results.append(result)
 assert len(results)==len(spec)==77 and sum(r.get('reused_exact_asset',False) for r in results)==15
 assert len({r['id'] for r in results})==77
 docs=out/'docs/brand-hub-consolidation';docs.mkdir(parents=True,exist_ok=True);(docs/'artwork.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
 # Full section panels, with the unchanged preapproved marks loaded from the preserved checkout.
 for i in range(0,len(results),12):
  part=results[i:i+12];sheet=Image.new('RGB',(3*320+4*8,math.ceil(len(part)/3)*180+(math.ceil(len(part)/3)+1)*8),(8,10,12))
  for j,r in enumerate(part):
   p=(root if r['reused_exact_asset'] else out)/r['path'];assert p.exists(),p
   sheet.paste(Image.open(p).resize((320,180),Image.Resampling.LANCZOS),(8+j%3*328,8+j//3*188))
  sheet.save(docs/f'contact-{i//12+1}.jpg',quality=91,optimize=True)
 print('77 logos, 62 rendered and 15 reused.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--spec',type=Path);p.add_argument('--selected',type=Path);p.add_argument('--cache',type=Path);p.add_argument('--output',type=Path);p.add_argument('--prior-script',type=Path);p.add_argument('--center-script',type=Path);p.add_argument('--legacy',type=Path);p.add_argument('--previous-center',type=Path)
 a=p.parse_args();run(a.root,a.spec or a.root/'docs/brand-hub-consolidation/brand-spec.json',a.selected or a.root/'docs/brand-hub-consolidation/selected-logos.json',a.cache or a.root/'.brand-hub-cache',a.output or a.root,a.prior_script or a.root/'scripts/render-brand-animation-production.py',a.center_script or a.root/'scripts/render-centered-brand-logos.py',a.legacy or a.root/'config/collections-v2-original.json',a.previous_center or a.root/'docs/centered-brand-logos/artwork.json')
