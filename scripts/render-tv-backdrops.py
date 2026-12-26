"""Build TV backgrounds using the V2 Spotlight TMDB client."""
import os, json, hashlib, runpy
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance
root = Path(__file__).resolve().parents[1]
api = runpy.run_path(str(root/'scripts/render-spotlight-tmdb.py'))['TMDB'](os.environ['TMDB_API_KEY'])
cfg = root/'config/collections-v2.json'
hubs = json.loads(cfg.read_text())
dest = root/'covers/category-heroes/v2'
docs = root/'docs/tv-backdrops'
for folder in (dest, docs):
    folder.mkdir(parents=True, exist_ok=True)
# First choice and alternate, keyed by stable section ID. t = television.
choices = {
    'movies':'m693134 m157336', 'series':'t66732 t1396',
    'anime':'m129 m372058', 'asia':'t70683 t93405',
    'animation-family':'m354912 m150540', 'classic-cartoons':'m8587 m812',
    'documentaries':'t68595 t83880', 'tv-programs':'t14658 t22980 t4551 t40293 t62726 t2185 t1104 t2548 t62223 t3976',
    'moods-themes':'m335984 m419430', 'discover':'m545611 m493922',
    'spotlight':'m313369 m19404', 'franchises':'m120 m11',
    'brazil':'m598 m666', 'streaming':'t97546 t76479',
    'tv-networks':'t1399 t1438', 'animation-studios':'m324857 m508965',
    'specials':'m289 m238', 'countries':'m194 m11104', 'authors':'m111 m680'
}
assert set(choices) == {h['id'][4:] for h in hubs} and len(hubs)==19
sheet = Image.new('RGB',(1200,5*206),'#101216')
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
mask = Image.new('L',(320,180))
mask.putdata([int(255*(.16+.62*min(1,x/255)**1.45)*(1-.84*(y/180)**3)) for y in range(180) for x in range(320)])
mask = mask.resize((1920,1080),Image.Resampling.BICUBIC)
records = {}
used = set()
for i,h in enumerate(hubs):
    key = h['id'][4:]
    codes = choices[key].split()
    if key=='tv-programs':
        rows = api.get('discover/tv',with_genres='10764',with_original_language='en',include_adult='false',sort_by='vote_count.desc')['results']
        codes += ['t'+str(row['id']) for row in rows if row.get('backdrop_path')]
    for code in codes:
        ref = ('tv/' if code[0]=='t' else 'movie/')+code[1:]
        try:
            if key in ('classic-cartoons','anime','animation-family','animation-studios','tv-programs'):
                genres = {g['id'] for g in api.get(ref)['genres']}
                if not genres.intersection({10764,10767} if key=='tv-programs' else {16}):
                    continue
            data = api.get(ref+'/images',include_image_language='null')
            options = [v for v in data['backdrops'] if not v.get('iso_639_1') and v['width']>=1280 and 1.70<v['aspect_ratio']<1.86 and v['file_path'] not in used]
            if not options:
                continue
            path = options[0]['file_path']
            art = api.art(path)
            break
        except (OSError,ValueError,RuntimeError,KeyError) as err:
            print(key,ref,type(err).__name__)
    else:
        raise RuntimeError('No text-free backdrop for '+key)
    used.add(path)
    art = ImageOps.fit(art,mask.size,Image.Resampling.LANCZOS)
    art = ImageEnhance.Color(art).enhance(.84)
    bg = Image.composite(art,Image.new('RGB',mask.size,'#080b10'),mask)
    file = dest/(key+'.webp')
    bg.save(file,quality=88,method=6)
    digest = hashlib.sha256(file.read_bytes()).hexdigest()
    url = 'https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/'+file.relative_to(root).as_posix()+'?v='+digest[:16]
    records[h['id']] = dict(tmdb=ref,source=path,url=url,sha256=digest)
    h['backdropImageUrl'] = url
    for f in h['folders']:
        if f.get('heroBackdropUrl') and '/category-heroes/' in f['heroBackdropUrl']:
            f['heroBackdropUrl'] = url
    x,y = i%4*300,i//4*206
    sheet.paste(bg.resize((296,167),Image.Resampling.LANCZOS),(x,y))
    draw.text((x+5,y+173),h['title'],font=font,fill='white')
sheet.save(docs/'preview.jpg',quality=92)
for file,data in [(cfg,hubs),(docs/'manifest.json',records)]:
    file.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
