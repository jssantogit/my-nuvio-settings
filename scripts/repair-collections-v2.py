"""Reproduce approved functional-only corrections and immutable origin lineage."""
import argparse, collections, copy, datetime, hashlib, json, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PLAN=ROOT/"docs/collections-v2-functional-repair/plan.json"
def read(p):return json.loads(Path(p).read_text(encoding="utf-8"))
def write(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def canon(v):
 if isinstance(v,str) and re.fullmatch(r'[\w-]+(?:[,|][\w-]+)+',v) and not (',' in v and '|' in v):
  sep=',' if ',' in v else '|';return sep.join(sorted(v.split(sep)))
 return v
def sig(s):
 d={k:canon(v) for k,v in s.items() if k not in ('title','filters') and v is not None}
 if s.get('tmdbId') is not None or s.get('traktListId') is not None:d.pop('genre',None)
 d['filters']={k:canon(v) for k,v in (s.get('filters') or {}).items() if v is not None}
 return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def effective(s):
 mt=s.get("mediaType","MOVIE");sort=s.get("sortBy") or "popularity.desc";typ=s.get("tmdbSourceType")
 if s["provider"]=="trakt":return ("trakt",s["traktListId"],mt,s.get("sortBy") or "rank",s.get("sortHow") or "asc")
 if typ in ("LIST","COLLECTION","DIRECTOR","PERSON"):
  if typ in ("LIST","COLLECTION") and sort=="popularity.desc":sort="original"
  return (typ,s["tmdbId"],None if typ=="LIST" else mt,sort)
 if mt=="MOVIE" and sort=="first_air_date.desc":sort="primary_release_date.desc"
 if mt=="TV" and sort=="primary_release_date.desc":sort="first_air_date.desc"
 f={k:canon(v) for k,v in (s.get("filters") or {}).items() if v is not None and not (k=="withNetworks" and mt=="MOVIE")}
 if typ=="COMPANY":f["withCompanies"]=str(s["tmdbId"])
 if typ=="NETWORK":f["withNetworks"]=str(s["tmdbId"]);f["_network_status"]="0|3|4"
 return ("discover",mt,sort,tuple(sorted(f.items())))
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
def apply(prior,plan):
 d=copy.deepcopy(prior);F={f["id"]:f for h in d for f in h["folders"]};old={f'{f["id"]}:{i+1}':s for h in prior for f in h["folders"] for i,s in enumerate(f["sources"])}
 assert len(F)==337 and len(old)==1318 and len(d)==19
 edits={f'{e["folder"]}:{e["index"]}':e for e in plan["edits"]};assert len(edits)==len(plan["edits"]) and set(edits)<=set(old)
 for k,e in edits.items():assert e["expected"]==old[k],(k,"baseline changed")
 buckets={i:[] for i in F};moved=[]
 for key,s in old.items():
  folder=key.rsplit(":",1)[0];e=edits.get(key)
  if e:
   if e.get("retire") or e.get("redirect"):continue
   item=copy.deepcopy(e["replacement"])
   if e.get("move_to"):moved.append((e["move_to"],key,item));continue
  else:item=copy.deepcopy(s)
  buckets[folder].append((key,item))
 for f,k,s in moved:buckets[f].append((k,s))
 for i,a in enumerate(plan["additions"],1):buckets[a["folder"]].append((f"new:{i}",copy.deepcopy(a["source"])))
 for fid,f in F.items():f["sources"]=[s for _,s in buckets[fid]]
 windows(d,plan,datetime.date.fromisoformat(plan["as_of"]))
 # Reversible explicit redirects preserve historical source identity where the surviving query is equivalent or supersedes it.
 lookup={}
 exact=collections.defaultdict(list);eff=collections.defaultdict(list)
 for fid,items in buckets.items():
  assert items and len({s["title"] for _,s in items})==len(items),fid
  for i,(key,s) in enumerate(items,1):
   lookup[key]={"folder":fid,"source_index":i,"signature":sig(s)}
   exact[sig(s)].append((key,fid,s["title"]));eff[effective(s)].append((key,fid,s["title"]))
 assert not [r for r in exact.values() if len(r)>1], [r for r in exact.values() if len(r)>1]
 assert not [r for r in eff.values() if len(r)>1],[r for r in eff.values() if len(r)>1]
 mapping={}
 for key in old:
  e=edits.get(key,{})
  if e.get("retire"):mapping[key]=[]
  elif e.get("redirect"):
   target=e["redirect"];seen={key}
   while target in edits and edits[target].get("redirect"):
    assert target not in seen;seen.add(target);target=edits[target]["redirect"]
   mapping[key]=[lookup[target]]
  else:mapping[key]=[lookup[key]]
 return d,mapping,lookup
def main():
 p=argparse.ArgumentParser();p.add_argument("input");p.add_argument("--output",required=True);p.add_argument("--audit-dir");a=p.parse_args()
 prior=read(a.input);plan=read(PLAN);d,mapping,lookup=apply(prior,plan);write(a.output,d)
 # Preserve byte-equivalent folder metadata and artwork; only source arrays changed.
 def strip(x):
  z=copy.deepcopy(x)
  for h in z:
   for f in h["folders"]:f.pop("sources")
  return z
 assert strip(prior)==strip(d)
 if not a.audit_dir:return
 out=Path(a.audit_dir)
 before=read(ROOT/"docs/brand-hub-consolidation/source-ledger.json");edits={f'{e["folder"]}:{e["index"]}':e for e in plan["edits"]}
 ledger={};retirements={};changed=set()
 for oid,targets in before.items():
  mapped={}
  for t in targets:
   key=f'{t["folder"]}:{t["source_index"]}'
   for x in mapping[key]:mapped[(x["folder"],x["source_index"])]=x
   if not mapping[key]:
    retirements.setdefault(oid,[]).append({"prior":t,"reasons":edits[key]["reasons"]})
   if not mapping[key] or any(x["signature"]!=t["signature"] or x["folder"]!=t["folder"] for x in mapping[key]):changed.add(oid)
  ledger[oid]=list(mapped.values())
  assert ledger[oid] or oid in retirements
 assert len(ledger)==1407 and set(ledger)==set(before)
 total=sum(len(f["sources"]) for h in d for f in h["folders"])
 summary={"pre_sources":1318,"final_sources":total,"final_folders":337,"sections":19,"original_source_origins_accounted":len(ledger),"active_origin_count":sum(bool(v) for v in ledger.values()),"retired_origin_count":sum(not v for v in ledger.values()),"origins_with_retirement_record":len(retirements),"changed_origins":len(changed),"added_sources":len(plan["additions"]),"retired_sources":sum(e.get("retire",False) for e in plan["edits"]),"redirected_sources":sum(bool(e.get("redirect")) for e in plan["edits"]),"window_rules":len(plan["window_rules"]),"effective_duplicate_queries":0,"all_folders_and_cover_fields_unchanged":True}
 write(out/"summary.json",summary);write(out/"source-ledger.json",ledger);write(out/"prior-source-map.json",mapping);write(out/"changed-origins.json",sorted(changed));write(out/"retired-origins.json",retirements)
 write(out/"added-sources.json",[dict(a,target=lookup[f"new:{i+1}"]) for i,a in enumerate(plan["additions"])])
 print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
