"""Resolve real logos by exact TMDB provider/network/company IDs."""
import concurrent.futures, importlib.util, io, json, math, os, re
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import cairosvg
ROOT=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('moods',ROOT/'scripts/render-moods-tmdb.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);api=m.TMDB(os.environ['TMDB_API_KEY'])
specs=json.loads((ROOT/'docs/brand-hub-consolidation/brand-spec.json').read_text())
out=ROOT/'docs/brand-hub-consolidation';out.mkdir(parents=True,exist_ok=True)
providers={}
for mt in ('movie','tv'):
 for p in api.get('watch/providers/'+mt,watch_region='BR',language='pt-BR').get('results',[]):providers[p['provider_id']]=p
for mt in ('movie','tv'):
 for p in api.get('watch/providers/'+mt,language='en-US').get('results',[]):providers.setdefault(p['provider_id'],p)
def norm(s):return ''.join(c for c in s.casefold() if c.isalnum())
def logo_image(path):
 assert re.fullmatch(r'/[A-Za-z0-9_.-]+',path)
 b=m.download('https://image.tmdb.org/t/p/original'+path)
 if path.lower().endswith('.svg'):b=cairosvg.svg2png(bytestring=b,output_width=1000)
 with Image.open(io.BytesIO(b)) as x:return x.convert('RGBA')
def get(spec):
 id=spec['id'];kind=spec['kind'];ids=spec['ids']
 if kind=='provider':
  matches=[providers[i] for i in ids if i in providers and providers[i].get('logo_path')]
  if not matches:return None,{'id':id,'title':spec['title'],'reason':'provider logo unavailable','ids':ids}
  exact=[x for x in matches if norm(x['provider_name'])==norm(spec['title'])]
  it=(exact or matches)[0];path=it['logo_path'];name=it['provider_name'];cid=it['provider_id']
 else:
  assert len(ids)==1,(id,ids);cid=ids[0]
  try:it=api.get(f'{kind}/{cid}');name=it['name'];path=it.get('logo_path')
  except RuntimeError as e:return None,{'id':id,'title':spec['title'],'reason':str(e),'ids':ids}
  if not path:
   try:paths=api.get(f'{kind}/{cid}/images').get('logos',[])
   except RuntimeError:paths=[]
   valid=[x for x in sorted(paths,key=lambda r:(r.get('vote_count',0),r.get('width',0)),reverse=True) if x.get('file_path')]
   path=valid[0]['file_path'] if valid else None
  if not path:return None,{'id':id,'title':spec['title'],'actual_name':name,'reason':'no official logo registered','ids':ids}
 try:im=logo_image(path)
 except Exception as e:return None,{'id':id,'title':spec['title'],'actual_name':name,'reason':str(e)[:200],'ids':ids}
 return ({'id':id,'title':spec['title'],'kind':kind,'actual_name':name,'source_id':cid,'file_path':path,'url':'https://image.tmdb.org/t/p/original'+path},im),None
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:rows=list(pool.map(get,[x for x in specs if x['kind'] in ('provider','network','company')]))
logos=[ok for ok,err in rows if ok];missing=[err for ok,err in rows if err]
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',14)
for i in range(0,len(logos),12):
 part=logos[i:i+12];sheet=Image.new('RGB',(3*340+4*8,math.ceil(len(part)/3)*150+8),(12,14,15));d=ImageDraw.Draw(sheet)
 for j,(r,im) in enumerate(part):
  x=8+j%3*348;y=8+j//3*150
  bbox=im.getchannel('A').getbbox();im=im.crop(bbox) if bbox else im
  mark=ImageOps.contain(im,(158,110),Image.Resampling.LANCZOS)
  for offset,bg in [(0,(248,248,248)),(170,(20,23,27))]:
   pane=Image.new('RGBA',(166,116),(*bg,255));pane.alpha_composite(mark,((166-mark.width)//2,(116-mark.height)//2));sheet.paste(pane.convert('RGB'),(x+offset,y))
  d.text((x+2,y+118),f'{r["title"][:22]}: {r["actual_name"][:21]}',font=font,fill='white')
 sheet.save(out/f'logo-candidates-{i//12+1}.jpg',quality=88,optimize=True)
(out/'logo-sources.json').write_text(json.dumps({'logos':[r for r,_ in logos],'missing':missing},ensure_ascii=False,indent=2)+'\n')
print(len(logos),'logos resolved, missing',missing)
