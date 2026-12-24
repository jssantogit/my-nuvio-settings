"""Close the ten covers introduced/renamed by the consolidated V2.
Reuse the exact standardized 68px renderers; only genuine TMDB stills for Climas.
"""
import hashlib, importlib.util, json, math, os
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
def load(file):
 s=importlib.util.spec_from_file_location(file.stem,file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
typ=load(ROOT/'scripts/render-standardized-typography.py')
base=load(ROOT/'scripts/render-approved-cover-batch.py')
discover=base.load('discover',ROOT);moods=base.load('moods-tmdb',ROOT)
D=json.loads((ROOT/'config/collections-v2.json').read_text());F={f['id']:f for h in D for f in h['folders']}
prior=json.loads((ROOT/'docs/moods-artwork.json').read_text())
used_paths={v['backdrop_path'] for v in prior.values()};used_ids={v['tmdb_id'] for v in prior.values()}
specs={
 'mood-action-adventure':('#b76b4d',[('Mad Max: Fury Road',2015),('Raiders of the Lost Ark',1981)]),
 'mood-science-fiction':('#4c8d85',[('The Matrix',1999),('The Martian',2015)]),
 'mood-drama':('#ad856b',[('Whiplash',2014),('Manchester by the Sea',2016)]),
 'mood-horror':('#8b4b58',[('Hereditary',2018),('The Others',2001)]),
 'mood-suspense':('#577f9b',[('Rear Window',1954),('North by Northwest',1959)]),
 'mood-crime':('#8b795d',[('Heat',1995),('The Departed',2006)]),
 'mood-history':('#9d8356',[('Lincoln',2012),('The Last Emperor',1987)]),
 'mood-sports':('#ad7052',[('Rocky',1976),('Moneyball',2011)])
}
api=moods.TMDB(os.environ['TMDB_API_KEY']);result={}
def save(id,im,path,details):
 f=F[id];p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True)
 assert im.size==(1280,720);im.convert('RGB').save(p,'WEBP',quality=93,method=5)
 with Image.open(p) as ck:assert ck.size==(1280,720) and ck.format=='WEBP';ck.verify()
 result[id]={'id':id,'title':f['title'],'font_px':68,'path':path,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),**details}
for id in ('discover-streaming-new','discover-anticipated'):
 f=F[id];motif,col,_=discover.DATA[id];im=discover.base(col);discover.motif(im,motif,col)
 lines=typ.balanced(f['title'],625,3,discover.S);typ.draw_centered(im,lines,scale=discover.S)
 im=im.resize((1280,720),Image.Resampling.LANCZOS)
 save(id,im,'covers/v2/descobrir/'+id+'-v2-type68.webp',{'source':'approved Discover vector motif','lines':lines})
for id,(palette,works) in specs.items():
 f=F[id];col=base.rgba_hex(palette);ranked=[]
 for query,year in works:
  for item in api.representative({'query':query,'year':year}):
   if item['id'] in used_ids or item['backdrop_path'] in used_paths:continue
   try:im=api.art(item['backdrop_path'])
   except RuntimeError as e:
    if 'HTTP 404' in str(e):continue
    raise
   ranked.append((moods.score(im,col),item,im))
  if ranked:break
 if not ranked:raise RuntimeError('No unused exact representative artwork for '+id)
 _,item,raw=max(ranked,key=lambda t:t[0]);used_ids.add(item['id']);used_paths.add(item['backdrop_path'])
 im=moods.background(raw,col);lines=typ.balanced(f['title'],980);typ.draw_centered(im,lines,'center')
 save(id,im,'covers/v2/climas-e-temas/'+id+'-v3.3-type68.webp',{'source':'TMDB textless backdrop','work':item.get('title') or item.get('name'),'tmdb_id':item['id'],'backdrop_path':item['backdrop_path'],'palette':palette,'lines':lines})
 print(id,item.get('title'),flush=True)
assert len(result)==10 and len({v['sha256'] for v in result.values()})==10
docs=ROOT/'docs/cover-backfill';docs.mkdir(parents=True,exist_ok=True)
(docs/'artwork.json').write_text(json.dumps(list(result.values()),ensure_ascii=False,indent=2)+'\n')
for name,entries in [('discover',[x for x in result.values() if x['id'].startswith('discover-')]),('moods',[x for x in result.values() if x['id'].startswith('mood-')])]:
 sheet=Image.new('RGB',(3*320+4*8,math.ceil(len(entries)/3)*180+(math.ceil(len(entries)/3)+1)*8),(5,5,5))
 for j,r in enumerate(entries):
  with Image.open(ROOT/r['path']) as im:sheet.paste(im.resize((320,180),Image.Resampling.LANCZOS),(8+(j%3)*328,8+(j//3)*188))
 sheet.save(docs/(name+'-contact.jpg'),quality=91,optimize=True)
