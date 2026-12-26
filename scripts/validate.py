import datetime, json, hashlib, copy
from collections import Counter
from pathlib import Path
from PIL import Image
from refresh import windows

def read(path): return json.loads(Path(path).read_text())
data=read('collections.json')
folders={f['id']:f for h in data for f in h['folders']}
sources=[s for f in folders.values() for s in f['sources']]
assert len(data)==len({h['id'] for h in data})==19
assert len(folders)==sum(len(h['folders']) for h in data)==347
assert len(sources)==1267 and all(f['sources'] for f in folders.values())
for folder in folders.values():
    assert folder.get('hideTitle') is True and folder.get('titleLogoUrl') is None, folder['id']
def sig(s): return json.dumps({k:v for k,v in s.items() if k!='title'},sort_keys=True)
assert len(set(map(sig,sources)))==len(sources)
assert all(s['filters']['withoutKeywords'] for s in sources if s.get('tmdbSourceType')=='DISCOVER')
assert {s['mediaType'] for s in folders['anime-next-premieres']['sources']}=={'MOVIE','TV'}
for k in ['movies','series']:
    recent,alltime=folders[k+'-streaming-recent']['sources']
    assert all(s['filters']['watchRegion']=='BR' and s['filters']['withWatchProviders'] for s in [recent,alltime])
    assert not alltime['filters']['releaseDateGte'] and not alltime['filters']['releaseDateLte']
for date in [datetime.date(2028,2,29),datetime.date(2027,1,1)]:
    groups=windows(copy.deepcopy(data),{'window_rules':read('scripts/windows.json')},date)
    for f in (f for h in groups for f in h['folders'] if f['id']=='anime-next-premieres'):
        for s in f['sources']:
            for key,offset in [('releaseDateGte',1),('releaseDateLte',365)]:
                assert s['filters'][key]==str(date+datetime.timedelta(days=offset))
prefix='https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/main/'
files=set()
def check(url,record=None):
    assert url.startswith(prefix),url
    path=url[len(prefix):].split('?')[0]
    assert path not in files and path.startswith('covers/') and '..' not in path
    files.add(path)
    with Image.open(path) as im:
        assert im.format=='WEBP' and (not record or im.size==(1920,1080)),path
        im.verify()
    if record: assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==record['sha256']
tv=read('docs/tv-backdrops/manifest.json')
heroes=read('docs/folder-backdrops/manifest.json')
assert set(heroes)==set(folders) and len({x['sha256'] for x in heroes.values()})==347
for h in data:
    assert tv[h['id']]['url']==h['backdropImageUrl']
    check(h['backdropImageUrl'],tv[h['id']])
    for f in h['folders']:
        check(f['coverImageUrl'])
        assert heroes[f['id']]['hub']==h['id']
        check(f['heroBackdropUrl'],heroes[f['id']])
assert files=={str(p) for p in Path('covers').rglob('*') if p.is_file()}
for row in read('docs/spotlight-live/artwork.json'):
    assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
    assert folders[row['id']]['coverImageUrl']==prefix+row['path']+'?v='+row['sha256'][:16]
print(len(data),len(folders),len(sources),len(files))
