"""Refresh the draft V2 time windows only; never imports into an account.
Usage: python scripts/refresh-collections-v2-windows.py config/collections-v2.json --date YYYY-MM-DD --output PATH
"""
import argparse, datetime, json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--date',default=datetime.date.today().isoformat());p.add_argument('--output',required=True);a=p.parse_args()
today=datetime.date.fromisoformat(a.date)
def day(n):return (today+datetime.timedelta(days=n)).isoformat()
d=json.loads(Path(a.input).read_text())
roles={'discover-new-releases','anime-current-season','animation-recent','discover-streaming-new','series-airing','discover-anticipated'}
seen=set()
for h in d:
 for f in h['folders']:
  if f['id'] not in roles:continue
  seen.add(f['id'])
  for s in f['sources']:
   if s.get('provider')!='tmdb' or s.get('tmdbSourceType')!='DISCOVER':continue
   fl=s['filters']
   if f['id']=='discover-anticipated':fl.update(releaseDateGte=day(1),releaseDateLte=day(365))
   elif f['id']=='series-airing':fl.update(releaseDateGte=day(-365),releaseDateLte=day(0))
   else:fl.update(releaseDateGte=day(-120 if s['mediaType']=='TV' else -180),releaseDateLte=day(0))
assert seen==roles
Path(a.output).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
