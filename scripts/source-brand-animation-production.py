"""Gather real logos from exact TMDB company/network identities and scene candidates."""
import importlib.util, io, json, math, os, re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import cairosvg
ROOT=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('moods',ROOT/'scripts/render-moods-tmdb.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);api=m.TMDB(os.environ['TMDB_API_KEY'])
out=ROOT/'docs/brand-animation-production';out.mkdir(parents=True,exist_ok=True)
LOGOS={
 'mgm':('company',21),'depatie':('company',8402),'lantz':('company',8520),
 'disney':('company',6125),'pixar':('company',3),'dreamworks':('company',7),
 'ghibli':('company',10342),'illumination':('company',6704),'warner-animation':('company',174),
 'adult-swim':('network',80),'disney-junior':('network',281),'pbs':('network',14)
}
def logo_image(path):
 assert re.fullmatch(r'/[A-Za-z0-9_.-]+',path)
 b=m.download('https://image.tmdb.org/t/p/original'+path)
 if path.lower().endswith('.svg'):b=cairosvg.svg2png(bytestring=b,output_width=1200)
 with Image.open(io.BytesIO(b)) as x:return x.convert('RGBA')
logos=[];missing=[]
for k,(kind,id) in LOGOS.items():
 try:
  detail=api.get(f'{kind}/{id}')
  listing=api.get(f'{kind}/{id}/images').get('logos',[])
 except RuntimeError as e:
  missing.append({'key':k,'error':str(e)});continue
 paths=list(dict.fromkeys([detail.get('logo_path')]+[x.get('file_path') for x in sorted(listing,key=lambda x:(x.get('vote_count',0),x.get('width',0)),reverse=True)]))
 count=0
 for p in paths:
  if not p:continue
  try:im=logo_image(p)
  except Exception:continue
  logos.append(({'key':k,'kind':kind,'id':id,'name':detail['name'],'index':count+1,'file_path':p},im));count+=1
  if count>=3:break
 if count==0:missing.append({'key':k,'name':detail.get('name')})
# Candidate board with logos composited on light and dark (raw transparency preserved later).
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15)
for i in range(0,len(logos),12):
 part=logos[i:i+12];sheet=Image.new('RGB',(3*340+4*8,math.ceil(len(part)/3)*150+8),(12,14,15));d=ImageDraw.Draw(sheet)
 for j,(r,im) in enumerate(part):
  x=8+j%3*348;y=8+j//3*150
  alpha=im.getchannel('A');bbox=alpha.getbbox();im=im.crop(bbox) if bbox else im
  mark=ImageOps.contain(im,(158,110),Image.Resampling.LANCZOS)
  for offset,bg in [(0,(248,248,248)),(170,(20,23,27))]:
   pane=Image.new('RGBA',(166,116),(*bg,255));pane.alpha_composite(mark,((166-mark.width)//2,(116-mark.height)//2));sheet.paste(pane.convert('RGB'),(x+offset,y))
  d.text((x+2,y+118),f'{r["key"]} {r["index"]} {r["name"][:25]}',font=font,fill='white')
 sheet.save(out/f'logo-candidates-{i//12+1}.jpg',quality=88,optimize=True)
(out/'logos.json').write_text(json.dumps({'logos':[r for r,_ in logos],'missing':missing},ensure_ascii=False,indent=2)+'\n')
# Scenes: exact known films/TV and dynamic actual current catalogue for recent.
D=json.loads((ROOT/'config/collections-v2.json').read_text())
F={f['id']:f for h in D for f in h['folders']}
SPEC={'animation-great':[('movie','Spider-Man: Into the Spider-Verse',2018),('movie','WALL·E',2008)],
 'animation-kids':[('tv','Bluey',2018),('tv','Peppa Pig',2004)],
 'animation-family-animacao-musical':[('movie','Coco',2017),('movie','Sing',2016)]}
def norm(x):return ''.join(c for c in x.casefold() if c.isalnum())
def exact(mt,q,year):
 rows=api.get('search/'+mt,query=q,language='en-US',include_adult='false',**({'year':year} if mt=='movie' else {'first_air_date_year':year})).get('results',[])
 title='title' if mt=='movie' else 'name';date='release_date' if mt=='movie' else 'first_air_date';orig='original_title' if mt=='movie' else 'original_name'
 return next((it for it in rows if norm(q) in (norm(it.get(title,'')),norm(it.get(orig,''))) and str(it.get(date,''))[:4]==str(year)),None)
scenes=[]
for id in ['animation-recent',*SPEC]:
 candidates=[];seen=set()
 if id=='animation-recent':
  for source in F[id]['sources']:
   if source.get('provider')!='tmdb' or source.get('tmdbSourceType')!='DISCOVER':continue
   for it in api.discover(source):
    path=it.get('backdrop_path')
    if not path or path in seen or it.get('adult'):continue
    try:im=api.art(path)
    except RuntimeError:continue
    seen.add(path);candidates.append(({'id':id,'work':it.get('title') or it.get('name'),'media_type':it['media_type'],'tmdb_id':it['id'],'date':it.get('release_date') or it.get('first_air_date'),'backdrop_path':path},im))
    if len(candidates)>=4:break
   if len(candidates)>=4:break
 else:
  for mt,q,year in SPEC[id]:
   it=exact(mt,q,year)
   if not it:continue
   imgs=api.get(f'{mt}/{it["id"]}/images',include_image_language='null').get('backdrops',[])
   for b in sorted(imgs,key=lambda b:(b.get('vote_count',0),b.get('width',0)),reverse=True):
    path=b['file_path']
    if b.get('width',0)<960 or b.get('iso_639_1') is not None or path in seen:continue
    try:im=api.art(path)
    except RuntimeError:continue
    seen.add(path);candidates.append(({'id':id,'work':q,'media_type':mt,'tmdb_id':it['id'],'year':year,'backdrop_path':path},im))
    if len(candidates)>=4:break
   if len(candidates)>=4:break
 assert candidates,id
 for i,(r,im) in enumerate(candidates):r['index']=i+1;scenes.append((r,im))
for i in range(0,len(scenes),12):
 part=scenes[i:i+12];sheet=Image.new('RGB',(3*320+4*8,math.ceil(len(part)/3)*205+8),(8,9,10));d=ImageDraw.Draw(sheet)
 for j,(r,im) in enumerate(part):
  x=8+j%3*328;y=8+j//3*205;sheet.paste(m.crop(im).resize((320,180),Image.Resampling.LANCZOS),(x,y));d.text((x+2,y+181),f'{r["id"].replace("animation-","")} {r["index"]}: {r["work"][:18]}',font=font,fill='white')
 sheet.save(out/f'scene-candidates-{i//12+1}.jpg',quality=89,optimize=True)
(out/'scenes.json').write_text(json.dumps([r for r,_ in scenes],ensure_ascii=False,indent=2)+'\n')
print(len(logos),'logo candidates;',len(scenes),'scene candidates; missing logos',missing)
