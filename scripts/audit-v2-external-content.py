"""Audit metadata for non-filterable animation lists and the flagged director.
Only aggregate counts and safe-list references are recorded; no explicit titles or artwork."""
from pathlib import Path
import importlib.util, json, concurrent.futures, re
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("audit",ROOT/"scripts/audit-v2-content-filter.py");a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
OUT=ROOT/"docs/collections-v2-content-filter"
cfg=json.loads((ROOT/"config/collections-v2.json").read_text())
policy=json.loads((OUT/"policy.json").read_text());blocked=set(policy["keyword_ids"])
def get(path,q={}):return a.get(path,q)
def director():
 raw=get("person/138/combined_credits",{"language":"pt-BR"})["crew"]
 movies={i["id"]:i for i in raw if i.get("media_type")=="movie" and i.get("job","").lower()=="director"}
 adult={i for i,v in movies.items() if v.get("adult") is True};safe=set(movies)-adult
 # Only legitimate non-adult credits are used to discover alternative lists.
 features={5,285923,24,68718,184,1991,393,273248,466272,680,500}
 # Prior curated Nuvio portfolios are clustered around these IDs; also query
 # the public lists indexed by a small selection of the director's major films.
 ids=set(range(8659000,8659181))
 for id in (680,500,24,466272):
  for page in range(1,7):
   r=get(f"movie/{id}/lists",{"page":page,"language":"en-US"})
   for item in r.get("results",[]):
    if "tarantino" in item.get("name","").casefold():ids.add(item["id"])
   if page>=r.get("total_pages",1):break
 def candidate(id):
  b,c,_=a.request("tmdb",f"list/{id}",{"language":"pt-BR","page":1})
  if c!=200 or "tarantino" not in b.get("name","").casefold():return None
  items=b.get("items",[]);pages=b.get("total_pages") or 1
  if pages>30:return None
  for p in range(2,pages+1):items+=get(f"list/{id}",{"language":"pt-BR","page":p}).get("items",[])
  found={i["id"] for i in items if i.get("media_type","movie")=="movie"}
  flags=sum(i.get("adult") is True or "adult" not in i for i in items)
  return {"list_id":id,"name":b.get("name"),"items":len(items),"adult_or_missing_flag":flags,"safe_director_credits_covered":len(safe&found),"safe_director_credits_missing":len(safe-found),"non_director_or_adult_items":len(found-safe)+sum(i.get("media_type","movie")!="movie" for i in items),"main_features_covered":len(features&safe&found),"main_features_expected":len(features&safe)}
 with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:results=[r for r in ex.map(candidate,sorted(ids)) if r]
 return {"director_id":138,"safe_credits":len(safe),"flagged_credits":len(adult),"candidate_lists":sorted(results,key=lambda r:(r["adult_or_missing_flag"],r["non_director_or_adult_items"],-r["safe_director_credits_covered"]))}
def animation():
 sources=[(h["id"],f["id"],s) for h in cfg for f in h["folders"] for s in f["sources"] if s["provider"]=="tmdb" and s["tmdbSourceType"]!="DISCOVER"]
 def inspect(row):
  hub,fid,s=row;kind=s["tmdbSourceType"];_,path,q,_=a.effective(s);b=get(path,q)
  if kind=="LIST":
   items=b.get("items",[])
   for p in range(2,(b.get("total_pages") or 1)+1):items+=get(path,dict(q,page=p)).get("items",[])
  elif kind=="COLLECTION":items=b.get("parts",[])
  else:items=[i for i in b.get("crew" if kind=="DIRECTOR" else "cast",[]) if i.get("media_type")==s.get("mediaType","MOVIE").lower() and (kind!="DIRECTOR" or i.get("job","").lower()=="director")]
  return (hub,fid,s["title"]),{(i.get("media_type") or s.get("mediaType","MOVIE").lower(),i["id"]) for i in items if 16 in (i.get("genre_ids") or []) and i.get("id")}
 with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:rows=dict(ex.map(inspect,sources))
 ids=set().union(*rows.values())
 def keywords(v):
  typ,id=v;b=get(f"{typ}/{id}/keywords");ks=b.get("keywords",b.get("results",[]))
  return v,bool(blocked&{k["id"] for k in ks})
 with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:matches={v for v,yes in ex.map(keywords,sorted(ids)) if yes}
 return {"unique_animated_works_checked":len(ids),"animated_keyword_matches":len(matches),"affected_sources":[{"hub":k[0],"folder":k[1],"source":k[2],"matches":len(v&matches)} for k,v in rows.items() if v&matches]}
if __name__=="__main__":
 d={"director":director(),"external_animation":animation()}
 (OUT/"external-special-audit.json").write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n");print(json.dumps(d,ensure_ascii=False))
