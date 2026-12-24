"""Find exact, real TMDB artwork candidates for the nostalgia character pilot."""
import importlib.util, json, os, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('moods',ROOT/'scripts/render-moods-tmdb.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
api=mod.TMDB(os.environ['TMDB_API_KEY'])
F={
 'warner':[('tv','The Bugs Bunny Show',1960),('movie','The Bugs Bunny/Road Runner Movie',1979),('movie','The Looney, Looney, Looney Bugs Bunny Movie',1981)],
 'hanna':[('tv','Scooby-Doo, Where Are You!',1969),('tv','The Flintstones',1960)],
 'cn':[('tv','The Powerpuff Girls',1998),('tv',"Dexter's Laboratory",1996)]
}
def norm(s):return ''.join(x for x in s.casefold() if x.isalnum())
def exact(mt,q,year):
 d=api.get('search/'+mt,query=q,language='en-US',include_adult='false',**({'year':year} if mt=='movie' else {'first_air_date_year':year})).get('results',[])
 title='title' if mt=='movie' else 'name';orig='original_title' if mt=='movie' else 'original_name';date='release_date' if mt=='movie' else 'first_air_date'
 return next((x for x in d if norm(q) in (norm(x.get(title,'')),norm(x.get(orig,''))) and str(x.get(date,''))[:4]==str(year)),None)
out=ROOT/'docs/nostalgia-character-pilot';out.mkdir(parents=True,exist_ok=True)
rows=[]
for group,works in F.items():
 candidates=[];seen=set()
 for mt,q,year in works:
  item=exact(mt,q,year)
  if not item:continue
  images=api.get(f'{mt}/{item["id"]}/images',include_image_language='null').get('backdrops',[])
  for b in sorted(images,key=lambda b:(b.get('vote_count',0),b.get('width',0)),reverse=True):
   path=b['file_path']
   if b.get('width',0)<960 or b.get('iso_639_1') is not None or path in seen:continue
   try:im=api.art(path)
   except RuntimeError:continue
   seen.add(path);candidates.append(({'group':group,'media_type':mt,'work':q,'year':year,'tmdb_id':item['id'],'backdrop_path':path},im))
   if len(candidates)>=6:break
  if len(candidates)>=6:break
 assert candidates,group
 for i,(r,im) in enumerate(candidates):r['index']=i+1;rows.append((r,im))
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',20)
sheet=Image.new('RGB',(3*320+4*8,math.ceil(len(rows)/3)*214+8),(8,9,10));d=ImageDraw.Draw(sheet)
for j,(r,im) in enumerate(rows):
 x=8+(j%3)*328;y=8+(j//3)*214
 sheet.paste(mod.crop(im).resize((320,180),Image.Resampling.LANCZOS),(x,y))
 d.text((x+3,y+181),f'{r["group"]} {r["index"]}: {r["work"][:22]}',font=font,fill='white')
sheet.save(out/'source-candidates.jpg',quality=90,optimize=True)
(out/'source-candidates.json').write_text(json.dumps([r for r,_ in rows],ensure_ascii=False,indent=2)+'\n')
