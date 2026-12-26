"""Compare actual BR subscription offers for a monitored cohort, never infer from premiere dates."""
import datetime, json, os, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from tmdb import TMDB

api=TMDB(os.environ['TMDB_API_KEY'])
today=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date()
out=Path('docs/streaming')
out.mkdir(exist_ok=True)
file=out/'offers.json'
old=json.loads(file.read_text()) if file.exists() else {}
cfg=json.loads(Path('collections.json').read_text())
tasks={}
for h in cfg[:2]:
    f=next(f for f in h['folders'] if f['id'].endswith('streaming-recent'))
    fl=f['sources'][0]['filters']
    typ='movie' if h['id']=='hub-movies' else 'tv'
    for sort in ['popularity.desc','vote_count.desc']:
        for page in range(1,5):
            results=api.get('discover/'+typ,language='pt-BR',sort_by=sort,page=page,
                include_adult='false',without_genres=fl['withoutGenres'],without_keywords=fl['withoutKeywords'])['results']
            for x in results:
                if not x.get('adult'):
                    tasks[typ+'/'+str(x['id'])]=(x.get('title') or x.get('name'),fl['withWatchProviders'].split('|'))
def check(key):
    name,providers=tasks[key]
    time.sleep(.22)
    try:
        br=api.get(key+'/watch/providers')['results'].get('BR',{})
    except (RuntimeError,ValueError,KeyError):
        return key,None
    offers={str(o['provider_id']):o['provider_name'] for o in br.get('flatrate',[]) if str(o['provider_id']) in providers}
    prev=old.get(key)
    dates={}
    for pid in offers:
        if prev and pid not in prev['offers']:
            dates[pid]=today.isoformat()
        elif prev and pid in prev['dates']:
            dates[pid]=prev['dates'][pid]
    return key,dict(title=name,offers=offers,dates=dates,seen=str(today))
with ThreadPoolExecutor(max_workers=4) as pool:
    checked={k:v for k,v in pool.map(check,tasks) if v is not None}
assert len(checked)>=.9*len(tasks) and len(checked)>100
assert all(any(v['offers'] for k,v in checked.items() if k.startswith(t)) for t in ['movie/','tv/'])
state={k:v for k,v in old.items() if v['seen']>=str(today-datetime.timedelta(days=30))}
state.update(checked)
file.write_text(json.dumps(state,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
lines=['# Novidades observadas no streaming brasileiro','',f'{len(checked)} obras verificadas em {today}. Amostra de filmes e séries populares ou muito votados, incluindo obras antigas. Disponibilidade por assinatura via TMDB e JustWatch. A data indica quando detectamos a mudança. A primeira consulta de cada obra só estabelece a referência.','']
for t,label in [('movie/','Filmes'),('tv/','Séries')]:
    lines.extend(['## '+label,''])
    rows=sorted([f"- {day} · [{v['title']}](https://www.themoviedb.org/{k}/watch?locale=BR) · {v['offers'][pid]}" for k,v in checked.items() if k.startswith(t) for pid,day in v['dates'].items() if day>=str(today-datetime.timedelta(days=30))],reverse=True)
    lines.extend(rows or ['Nenhuma entrada confirmada nos últimos 30 dias.'])
    lines.append('')
(out/'README.md').write_text('\n'.join(lines))
