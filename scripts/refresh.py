"""Update rolling dates in the only import file, using Brasília local time."""
import datetime, json
from pathlib import Path

def windows(d,plan,today):
 by={(f["id"],s["title"]):s for h in d for f in h["folders"] for s in f["sources"]}
 assert len(by)==sum(len(f["sources"]) for h in d for f in h["folders"])
 def day(delta):return (today+datetime.timedelta(days=delta)).isoformat()
 for rule in plan["window_rules"]:
  key=(rule["folder"],rule["title"]);s=by[key];f=s["filters"];assert s["provider"]=="tmdb" and s["tmdbSourceType"]=="DISCOVER",key
  k=rule["kind"]
  if k=="rolling_days":f.update(releaseDateGte=day(-rule["days"]),releaseDateLte=day(0))
  elif k=="upcoming":f.update(releaseDateGte=day(1),releaseDateLte=day(rule["days"]))
  elif k=="quarter":f.update(releaseDateGte=datetime.date(today.year,((today.month-1)//3)*3+1,1).isoformat(),releaseDateLte=day(0))
  elif k=="older_than":f["releaseDateLte"]=day(-rule["days"])
  elif k=="rolling_years":
   yr=today.year-rule["years"]
   try:since=today.replace(year=yr)
   except ValueError:since=today.replace(year=yr,day=28)
   f.update(releaseDateGte=since.isoformat(),releaseDateLte=day(0))
  else:raise AssertionError(rule)
 return d

if __name__=='__main__':
    today=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date()
    path=Path('collections.json')
    groups=json.loads(path.read_text())
    windows(groups,{'window_rules':json.loads(Path('scripts/windows.json').read_text())},today)
    path.write_text(json.dumps(groups,ensure_ascii=False,indent=2)+'\n')
