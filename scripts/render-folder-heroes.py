"""Refresh individual TV hero images, keeping stable URLs and the last good image."""
import datetime, hashlib, json, os, re, runpy, threading, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageOps
root=Path(__file__).resolve().parents[1]
os.chdir(root)
client=runpy.run_path('scripts/render-spotlight-tmdb.py')['TMDB']
api=client(os.environ['TMDB_API_KEY'])
dest=Path('covers/folder-heroes')
docs=Path('docs/folder-backdrops')
for p in (dest,docs): p.mkdir(parents=True,exist_ok=True)
def read(p): return json.loads(Path(p).read_text())
def write(p,x): Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
today=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date()
hubs=read('exports/collections-v2.json')
manifest=docs/'manifest.json'
records=read(manifest) if manifest.exists() else {}
spot={r['id']:r for r in read('docs/spotlight-live/artwork.json')}
excluded={'/A7DrlXyeD7wizHtjKWJLegQPElr.jpg'}
used=excluded | {v['source'] for v in [*records.values(),*read('docs/tv-backdrops/manifest.json').values()]}
lock=threading.Lock()
def period(h,f):
    if h=='hub-spotlight': return 'editorial'
    if re.search(r'-(recent|popular|upcoming|airing|trending|current-season|next-premieres)$',f): return 'daily'
    if h in ('hub-franchises','hub-streaming','hub-tv-networks','hub-animation-studios'): return 'monthly'
    return 'weekly'
def token(rule,k):
    if rule=='editorial':
        r=spot[k]
        try:
            route='list/'+str(r['list_id'])
            data=api.get(route,language='pt-BR',page=1)
            items=list(data['items'])
            for page in range(2,min(50,data.get('total_pages') or 1)+1):
                items.extend(api.get(route,language='pt-BR',page=page)['items'])
            ids=sorted({(x.get('media_type') or 'movie',x['id']) for x in items if x.get('id')})
            fingerprint=hashlib.sha256(json.dumps(ids,separators=(',',':')).encode()).hexdigest()
            return fingerprint+':'+r['sha256'][:16]
        except (RuntimeError,KeyError,ValueError):
            return records.get(k,{}).get('cycle','initial')
    if rule=='monthly': return today.strftime('%Y-%m')
    if rule=='weekly': return today.strftime('%G-W%V')
    return today.isoformat()
def query(s):
    kind=s['tmdbSourceType']
    typ='movie' if s['mediaType']=='MOVIE' else 'tv'
    n=s['tmdbId']
    if kind=='DISCOVER':
        params={'include_adult':'false','sort_by':s['sortBy']}
        for key,val in s['filters'].items():
            if val is None: continue
            key=re.sub('[A-Z]',lambda m:'_'+m[0].lower(),key)
            key=key.replace('release_date','primary_release_date' if typ=='movie' else 'first_air_date')
            params[re.sub(r'_(gte|lte)$',r'.\1',key)]=val
        rows=api.get('discover/'+typ,**params)['results']
    elif kind=='LIST': rows=api.get('list/'+str(n))['items']
    elif kind=='COLLECTION': rows=api.get('collection/'+str(n))['parts']
    elif kind in ('DIRECTOR','PERSON'):
        credits=api.get('person/'+str(n)+'/combined_credits')
        rows=credits['cast'] if kind=='PERSON' else [x for x in credits['crew'] if x.get('job')=='Director']
        rows=sorted(rows,key=lambda x:x.get('vote_count',0),reverse=True)
    else: return []
    return [x.get('media_type',typ)+'/'+str(x['id']) for x in rows if not x.get('adult') and x.get('backdrop_path') and x.get('media_type',typ) in ('movie','tv')]
def candidates(f,seed):
    if f['id']=='special-awards':
        pool=[376867,545611,872585,496243,581734,19404,589]
        start=seed%len(pool)
        for n in pool[start:]+pool[:start]: yield 'movie/'+str(n),'editorial'
        return
    for s in f['sources']:
        if s['provider']!='tmdb': continue
        try: refs=query(s)
        except (RuntimeError,KeyError,ValueError): continue
        if refs:
            i=seed%min(len(refs),6)
            for ref in (refs[i:]+refs[:i])[:10]: yield ref,s['title']
mask = Image.new('L',(320,180))
mask.putdata([int(255*(.16+.62*min(1,x/255)**1.45)*(1-.84*(y/180)**3)) for y in range(180) for x in range(320)])
mask = mask.resize((1920,1080),Image.Resampling.BICUBIC)
def render(pair):
    h,f=pair
    k=f['id']
    assert re.fullmatch('[a-z0-9_-]+',k),k
    file=dest/(k+'.webp')
    rule=period(h['id'],k)
    cycle=token(rule,k)
    old=records.get(k,{})
    if old.get('source') not in excluded and old.get('cycle')==cycle and file.exists(): return
    seed=int(hashlib.sha256((k+cycle).encode()).hexdigest()[:8],16)
    seen=set()
    for ref,label in candidates(f,seed):
        if ref in seen: continue
        seen.add(ref)
        if len(seen)>25: break
        time.sleep(.18)
        try:
            data=api.get(ref+'/images',include_image_language='null')
            opts=[x['file_path'] for x in data['backdrops'] if not x.get('iso_639_1') and x['width']>=1280 and 1.7<x['aspect_ratio']<1.86]
            with lock:
                path=next((p for p in opts if p not in used),None)
                if not path: continue
                used.add(path)
            art=api.art(path)
        except (OSError,RuntimeError,KeyError,ValueError): continue
        art=ImageEnhance.Color(ImageOps.fit(art,mask.size,Image.Resampling.LANCZOS)).enhance(.84)
        bg=Image.composite(art,Image.new('RGB',mask.size,'#080b10'),mask)
        bg.save(file,quality=83,method=4)
        records[k]=dict(hub=h['id'],tmdb=ref,selection=label,source=path,period=rule,cycle=cycle,date=today.isoformat(),sha256=hashlib.sha256(file.read_bytes()).hexdigest())
        return
    print('::warning::No new image for '+k)
pairs=[(h,f) for h in hubs for f in h['folders']]
with ThreadPoolExecutor(max_workers=5) as pool: list(pool.map(render,pairs))
write(manifest,dict(sorted(records.items())))
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
for h in hubs:
    sheet=Image.new('RGB',(1200,202*((len(h['folders'])+3)//4)),'#101216')
    draw=ImageDraw.Draw(sheet)
    for i,f in enumerate(h['folders']):
        x,y=i%4*300,i//4*202
        file=dest/(f['id']+'.webp')
        if file.exists():
            with Image.open(file) as im: sheet.paste(im.resize((296,167),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+3,y+172),f['title'],font=font,fill='white')
    sheet.save(docs/(h['id']+'.jpg'),quality=86)
print('Ready',len(records),'of',len(pairs))
