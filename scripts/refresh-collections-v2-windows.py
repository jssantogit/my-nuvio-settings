"""Refresh rolling V2 windows in a separate export. Never writes to a user's profile."""
import argparse, datetime, importlib.util, json, copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument("input");p.add_argument("--date",default=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date().isoformat());p.add_argument("--output",required=True);a=p.parse_args()
today=datetime.date.fromisoformat(a.date);prior=json.loads(Path(a.input).read_text())
d=copy.deepcopy(prior)
if (ROOT/"docs/collections-v2-functional-repair/summary.json").exists():
 spec=importlib.util.spec_from_file_location("repair",ROOT/"scripts/repair-collections-v2.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 editorial=ROOT/'docs/collections-v2-editorial/summary.json'
 navigation=ROOT/'docs/collections-v2-navigation/summary.json'
 plan=m.read(ROOT/'docs/collections-v2-navigation/plan.json' if navigation.exists() else ROOT/'docs/collections-v2-editorial/plan.json' if editorial.exists() else m.PLAN);m.windows(d,plan,today)
 rules={(r["folder"],r["title"]) for r in plan["window_rules"]}
 before={(f["id"],s["title"]):s for h in prior for f in h["folders"] for s in f["sources"]}
 after={(f["id"],s["title"]):s for h in d for f in h["folders"] for s in f["sources"]}
 assert set(before)==set(after)
 for k,s in before.items():
  x=copy.deepcopy(after[k])
  if k in rules:
   for field in ("releaseDateGte","releaseDateLte"):x["filters"][field]=s["filters"][field]
  assert x==s,k
 assert len({m.effective(s) for s in after.values()})==len(after)
else:
 roles={'discover-new-releases','anime-current-season','animation-recent','discover-streaming-new','series-airing','discover-anticipated'}
 seen=set()
 def day(n):return (today+datetime.timedelta(days=n)).isoformat()
 for h in d:
  for f in h["folders"]:
   if f["id"] not in roles:continue
   seen.add(f["id"])
   for s in f["sources"]:
    if s.get("provider")!="tmdb" or s.get("tmdbSourceType")!="DISCOVER":continue
    fl=s["filters"]
    if f["id"]=="discover-anticipated":fl.update(releaseDateGte=day(1),releaseDateLte=day(365))
    elif f["id"]=="series-airing":fl.update(releaseDateGte=day(-365),releaseDateLte=day(0))
    else:fl.update(releaseDateGte=day(-120 if s["mediaType"]=="TV" else -180),releaseDateLte=day(0))
 assert seen==roles
out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
print("V2 export refreshed",today.isoformat(),len(d),"sections")
