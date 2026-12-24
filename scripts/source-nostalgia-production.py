"""Find actual classic cartoon art for every remaining nostalgia folder."""
import importlib.util, json, os, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('moods',ROOT/'scripts/render-moods-tmdb.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
api=mod.TMDB(os.environ['TMDB_API_KEY'])
WORKS={
 'cartoons-mgm-tex-avery':[('movie','Dumb-Hounded',1943),('movie','The Three Little Pups',1953),('movie','The Cat Concerto',1947),('tv','Tom and Jerry',1940)],
 'cartoons-lantz-depatie':[('tv','The Pink Panther Show',1969),('tv','The Woody Woodpecker Show',1957),('movie','The Pink Phink',1964)],
 'cartoons-disney-classics':[('movie','The Lion King',1994),('movie','Aladdin',1992),('movie','Pinocchio',1940)],
 'cartoons-disney-tv':[('tv','DuckTales',1987),('tv','Chip \'n\' Dale Rescue Rangers',1989),('tv','Darkwing Duck',1991)],
 'cartoons-nickelodeon':[('tv','SpongeBob SquarePants',1999),('tv','Rugrats',1991),('tv','Hey Arnold!',1996)],
 'cartoons-fox-kids-jetix':[('tv','X-Men',1992),('tv','Spider-Man',1994),('tv','Digimon Adventure',1999)],
 'cartoons-dreamworks-tv':[('tv','The Penguins of Madagascar',2008),('tv','DreamWorks Dragons',2012),('tv','Kung Fu Panda: Legends of Awesomeness',2011)],
 'cartoons-action-1980s':[('tv','ThunderCats',1985),('tv','He-Man and the Masters of the Universe',1983),('tv','Teenage Mutant Ninja Turtles',1987)],
 'cartoons-classics-1990s':[('tv','Animaniacs',1993),('tv','Batman: The Animated Series',1992),('tv','Dexter\'s Laboratory',1996)],
 'cartoons-classics-2000s':[('tv','Avatar: The Last Airbender',2005),('tv','Ben 10',2005),('tv','Teen Titans',2003)]
}
def norm(s):return ''.join(x for x in s.casefold() if x.isalnum())
def exact(mt,q,year):
 d=api.get('search/'+mt,query=q,language='en-US',include_adult='false',**({'year':year} if mt=='movie' else {'first_air_date_year':year})).get('results',[])
 title='title' if mt=='movie' else 'name';orig='original_title' if mt=='movie' else 'original_name';date='release_date' if mt=='movie' else 'first_air_date'
 return next((x for x in d if norm(q) in (norm(x.get(title,'')),norm(x.get(orig,''))) and str(x.get(date,''))[:4]==str(year)),None)
out=ROOT/'docs/nostalgia-production';out.mkdir(parents=True,exist_ok=True)
rows=[]
for group,worklist in WORKS.items():
 candidates=[];seen=set()
 for mt,q,year in worklist:
  item=exact(mt,q,year)
  if not item:continue
  images=api.get(f'{mt}/{item["id"]}/images',include_image_language='null').get('backdrops',[])
  for b in sorted(images,key=lambda b:(b.get('vote_count',0),b.get('width',0)),reverse=True):
   path=b['file_path']
   if b.get('width',0)<960 or b.get('iso_639_1') is not None or path in seen:continue
   try:im=api.art(path)
   except RuntimeError:continue
   seen.add(path);candidates.append(({'id':group,'media_type':mt,'work':q,'year':year,'tmdb_id':item['id'],'backdrop_path':path},im))
   if len(candidates)>=4:break
  if len(candidates)>=4:break
 assert candidates,group
 for i,(r,im) in enumerate(candidates):r['index']=i+1;rows.append((r,im))
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',16)
for i in range(0,len(rows),12):
 part=rows[i:i+12];sheet=Image.new('RGB',(2*360+3*8,math.ceil(len(part)/2)*229+8),(8,9,10));d=ImageDraw.Draw(sheet)
 for j,(r,im) in enumerate(part):
  x=8+(j%2)*368;y=8+(j//2)*229
  sheet.paste(mod.crop(im).resize((360,203),Image.Resampling.LANCZOS),(x,y))
  d.text((x+2,y+203),f'{r["id"].replace("cartoons-","")}: {r["index"]} {r["work"][:15]}',font=font,fill='white')
 sheet.save(out/f'candidates-{i//12+1}.jpg',quality=88,optimize=True)
(out/'candidates.json').write_text(json.dumps([r for r,_ in rows],ensure_ascii=False,indent=2)+'\n')
