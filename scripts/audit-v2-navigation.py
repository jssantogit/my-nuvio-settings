"""Read-only live catalog audit; reproduce NuvioTV dev 2918484 resolver HTTP parameters.
Only metadata (no content streams), no credential or profile data is saved.
"""
import collections, concurrent.futures, csv, datetime, hashlib, json, os, threading, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/os.environ.get("AUDIT_OUTPUT_DIR","docs/collections-v2-functional-audit");OUT.mkdir(parents=True,exist_ok=True)
CFG=json.loads((ROOT/"config/collections-v2.json").read_text())
TODAY=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date().isoformat()
TMDB=os.environ.get("TMDB_API_KEY","").strip();TRAKT=os.environ.get("TRAKT_CLIENT_ID","").strip()
assert TMDB,"TMDB API key unavailable"
GATE=threading.Lock();NEXT=0.0
def pace():
 global NEXT
 with GATE:
  now=time.monotonic();delay=max(0,NEXT-now);NEXT=max(now,NEXT)+.14
 if delay:time.sleep(delay)
def request(service,path,params):
 headers={"Accept":"application/json","User-Agent":"CollectionsV2-Audit/1.0"}
 args=dict(params)
 if service=="tmdb":
  base="https://api.themoviedb.org/3/"
  if len(TMDB)>64 or TMDB.count(".")==2:headers["Authorization"]="Bearer "+TMDB
  else:args["api_key"]=TMDB
 else:
  if not TRAKT:return None,"credential_unavailable",{}
  base="https://api.trakt.tv/";headers.update({"trakt-api-key":TRAKT,"trakt-api-version":"2"})
 url=base+path+"?"+urllib.parse.urlencode(args)
 for attempt in range(4):
  pace()
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=22) as r:
    return json.loads(r.read()),r.status,dict(r.headers)
  except urllib.error.HTTPError as e:
   code=e.code;response_headers=dict(e.headers)
   if code not in (429,500,502,503,504):return None,code,response_headers
   delay=min(30,max(float(e.headers.get("Retry-After","0")) if e.headers.get("Retry-After","0").isdigit() else 0,2**attempt))
  except (urllib.error.URLError,TimeoutError,ValueError):
   code="network_error";response_headers={};delay=2**attempt
  time.sleep(delay)
 return None,code,response_headers
# Exact provider field mapping from checked NuvioTV TmdbApi.kt and resolver.
FILTERS={"withGenres":"with_genres","withoutGenres":"without_genres","voteAverageGte":"vote_average.gte","voteAverageLte":"vote_average.lte","voteCountGte":"vote_count.gte","withOriginalLanguage":"with_original_language","withOriginCountry":"with_origin_country","withKeywords":"with_keywords","withoutKeywords":"without_keywords","withCompanies":"with_companies","withoutCompanies":"without_companies","withNetworks":"with_networks","watchRegion":"watch_region","withWatchProviders":"with_watch_providers","withoutWatchProviders":"without_watch_providers"}
def effective(s):
 provider=s["provider"];kind=s.get("tmdbSourceType");id=s.get("tmdbId");mt=s.get("mediaType","MOVIE").lower();sort=s.get("sortBy") or "popularity.desc";f=s.get("filters") or {}
 if provider=="trakt":
  return "trakt",f"lists/{s['traktListId']}/items/{'movie' if mt=='movie' else 'show'}",{"extended":"full,images","page":1,"limit":50,"sort_by":s.get("sortBy") or "rank","sort_how":s.get("sortHow") or "asc"},None
 if kind=="LIST":return "tmdb",f"list/{id}",{"language":"pt-BR","page":1},"original" if sort=="popularity.desc" else sort
 if kind=="COLLECTION":return "tmdb",f"collection/{id}",{"language":"pt-BR"},"original" if sort=="popularity.desc" else sort
 if kind in ("PERSON","DIRECTOR"):return "tmdb",f"person/{id}/combined_credits",{"language":"pt-BR"},f"{kind}:{mt}:{sort}"
 if kind=="NETWORK":mt="tv"
 q={"language":"pt-BR","page":1,"sort_by":("primary_release_date.desc" if mt=="movie" and sort=="first_air_date.desc" else "first_air_date.desc" if mt=="tv" and sort=="primary_release_date.desc" else sort)}
 for k,v in FILTERS.items():
  if f.get(k) is not None and (k!="withNetworks" or mt=="tv"):q[v]=f[k]
 if kind=="COMPANY":q["with_companies"]=str(id)
 if kind=="NETWORK":q["with_networks"]=str(id);q["with_status"]="0|3|4"
 date="primary_release_date" if mt=="movie" else "first_air_date"
 if f.get("releaseDateGte"):q[date+".gte"]=f["releaseDateGte"]
 if f.get("releaseDateLte"):q[date+".lte"]=f["releaseDateLte"]
 elif kind=="NETWORK":q[date+".lte"]=TODAY
 if f.get("year") is not None:q["year" if mt=="movie" else "first_air_date_year"]=f["year"]
 if f.get("withWatchProviders") or f.get("withoutWatchProviders"):
  q["watch_region"]=f.get("watchRegion") or "US"
 else:q.pop("watch_region",None)
 if f.get("withWatchProviders"):q["with_watch_monetization_types"]="flatrate|free|ads|rent|buy"
 return "tmdb",f"discover/{mt}",q,None
def canonical(d):
 return json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def request_key(e):return canonical(e[:3])
def effective_key(e):
 service,path,q,post=e
 norm={k:("|".join(sorted(str(v).split("|"))) if "|" in str(v) and "," not in str(v) else ",".join(sorted(str(v).split(","))) if "," in str(v) and "|" not in str(v) else v) for k,v in q.items()}
 return canonical([service,path,norm,post])
rows=[]
for h in CFG:
 for f in h["folders"]:
  for i,s in enumerate(f["sources"],1):rows.append({"hub_id":h["id"],"hub":h["title"],"folder_id":f["id"],"folder":f["title"],"source_index":i,"source":s,"effective":effective(s)})
repair_summary=ROOT/'docs/collections-v2-functional-repair/summary.json'
expected=json.loads(repair_summary.read_text())['final_sources'] if repair_summary.exists() else 1318
editorial_summary=ROOT/'docs/collections-v2-editorial/summary.json'
if editorial_summary.exists():expected=json.loads(editorial_summary.read_text())['final_sources']
navigation_summary=ROOT/'docs/collections-v2-navigation/summary.json'
if navigation_summary.exists():expected=json.loads(navigation_summary.read_text())['final_sources']
assert len(rows)==expected
groups=collections.defaultdict(list)
for row in rows:groups[request_key(row["effective"])].append(row)
def compact(item,default):
 return {"id":item.get("id"),"title":item.get("title") or item.get("name") or item.get("original_title") or item.get("original_name"),"type":item.get("media_type") or default,"date":item.get("release_date") or item.get("first_air_date"),"language":item.get("original_language"),"genres":item.get("genre_ids"),"country":item.get("origin_country"),"vote_count":item.get("vote_count"),"vote_average":item.get("vote_average"),"job":item.get("job")}
def summarize(row,body,status,headers):
 s=row["source"];kind=s.get("tmdbSourceType");mt=s.get("mediaType","MOVIE").lower();e=row["effective"];rec={k:v for k,v in row.items() if k not in ("source","effective")}
 rec.update(provider=s["provider"],kind=kind,source_title=s["title"],tmdb_id=s.get("tmdbId"),trakt_id=s.get("traktListId"),media=mt,sort=s.get("sortBy"),params=e[2],endpoint=e[1],http=status)
 if status!=200 or body is None:rec.update(result="untested" if status=="credential_unavailable" else "error",total=None,page_items=0,sample=[]);return rec
 if s["provider"]=="trakt":
  raw=[i.get("movie" if mt=="movie" else "show") for i in body];raw=[{"id":i.get("ids",{}).get("trakt"),"title":i.get("title"),"release_date":i.get("released") or i.get("first_aired")} for i in raw if i]
  nums={k.lower():v for k,v in headers.items()};total=int(nums.get("x-pagination-item-count",len(raw)));pages=int(nums.get("x-pagination-page-count",1))
 elif kind=="LIST":
  raw=[i for i in body.get("items",[]) if i.get("title") or i.get("name") or i.get("original_title") or i.get("original_name")];total=body.get("item_count",len(raw));pages=body.get("total_pages",1)
  rec.update(entity_name=body.get("name"),media_counts=dict(collections.Counter(i.get("media_type") or "movie" for i in raw)))
 elif kind=="COLLECTION":
  raw=[i for i in body.get("parts",[]) if i.get("title")];total=len(raw);pages=1;rec["entity_name"]=body.get("name")
 elif kind in ("PERSON","DIRECTOR"):
  raw=body.get("crew" if kind=="DIRECTOR" else "cast",[])
  raw=[i for i in raw if i.get("media_type")==mt and (kind!="DIRECTOR" or str(i.get("job","")).lower()=="director") and (i.get("title") or i.get("name"))]
  total=len({i.get("id") for i in raw});pages=1
 else:
  raw=[i for i in body.get("results",[]) if i.get("title") or i.get("name") or i.get("original_title") or i.get("original_name")];total=body.get("total_results",len(raw));pages=body.get("total_pages",1)
 uniq={}
 for i in raw:uniq.setdefault((i.get("media_type") or mt,i.get("id")),i)
 samples=[compact(i,mt) for i in list(uniq.values())[:10]]
 rec.update(result="ok" if uniq else "empty",total=total,page_items=len(uniq),pages=pages,sample=samples,page_ids=[f"{key[0]}:{key[1]}" for key in uniq],missing_date=sum(not (i.get("release_date") or i.get("first_air_date")) for i in uniq.values()),future=sum((i.get("release_date") or i.get("first_air_date") or "0000-00-00")>TODAY for i in uniq.values()))
 return rec
def audit_group(group):
 e=group[0]["effective"];service,path,params,_=e;body,code,headers=request(service,path,params)
 return [summarize(row,body,code,headers) for row in group]
def metadata_job(task):
 kind,id,path,params=task;b,c,_=request("tmdb",path,params)
 if c!=200:return {"kind":kind,"id":id,"http":c}
 if kind in ("genre_movie","genre_tv"):return {"kind":kind,"http":c,"items":b.get("genres",[])}
 if kind in ("provider_movie_BR","provider_tv_BR"):return {"kind":kind,"http":c,"items":[{"provider_id":v.get("provider_id"),"provider_name":v.get("provider_name")} for v in b.get("results",[])]}
 return {"kind":kind,"id":id,"http":c,"name":b.get("name"),"department":b.get("known_for_department"),"origin_country":b.get("origin_country")}
metadata=set()
for row in rows:
 s=row["source"];f=s.get("filters") or {};k=s.get("tmdbSourceType");id=s.get("tmdbId")
 if s["provider"]!="tmdb":continue
 if k=="COMPANY":metadata.add(("company",id))
 if k=="NETWORK":metadata.add(("network",id))
 if k in ("PERSON","DIRECTOR"):metadata.add(("person",id))
 for key,type in (("withKeywords","keyword"),("withoutKeywords","keyword"),("withCompanies","company"),("withoutCompanies","company"),("withNetworks","network")):
  for i in str(f.get(key) or "").replace("|",",").split(","):
   if i.isdigit():metadata.add((type,int(i)))
tasks=[(k,i,f"{k}/{i}",{}) for k,i in sorted(metadata)]
tasks += [("genre_movie",None,"genre/movie/list",{"language":"pt-BR"}),("genre_tv",None,"genre/tv/list",{"language":"pt-BR"}),("provider_movie_BR",None,"watch/providers/movie",{"watch_region":"BR","language":"pt-BR"}),("provider_tv_BR",None,"watch/providers/tv",{"watch_region":"BR","language":"pt-BR"})]
results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
 for part in ex.map(audit_group,groups.values()):
  results.extend(part)
  if len(results)%100<3: print("Audited",len(results),"of",len(rows),flush=True)
 meta=list(ex.map(metadata_job,tasks))
assert len(results)==len(rows)
byhub=collections.defaultdict(list)
for r in results:byhub[r["hub_id"]].append(r)
details=OUT/"results";details.mkdir(exist_ok=True)
for hub,r in byhub.items():(details/(hub+".json")).write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
(OUT/"identity-metadata.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n")
def compact_result(r):
 return {k:r.get(k) for k in ("hub_id","folder_id","folder","source_index","source_title","provider","kind","http","result","endpoint","tmdb_id","trakt_id","media","total","entity_name")}
eff=collections.defaultdict(list)
for row in rows:eff[effective_key(row["effective"])].append({"folder_id":row["folder_id"],"folder":row["folder"],"source_index":row["source_index"],"title":row["source"]["title"]})
dups=[v for v in eff.values() if len(v)>1]
genre={x["kind"]:{str(i["id"]) for i in x["items"]} for x in meta if x["kind"].startswith("genre_") and x["http"]==200}
providers={x["kind"]:{str(i["provider_id"]):i["provider_name"] for i in x["items"]} for x in meta if x["kind"].startswith("provider_") and x["http"]==200}
invalid=[]
for row in rows:
 s=row["source"];f=s.get("filters") or {};mt=s.get("mediaType","MOVIE").lower()
 if row["effective"][1].startswith("discover/"):
  for k in ("withGenres","withoutGenres"):
   ids={i for i in str(f.get(k) or "").replace("|",",").split(",") if i}
   unknown=ids-genre.get("genre_"+mt,ids)
   if unknown:invalid.append({"folder_id":row["folder_id"],"source":s["title"],"media":mt,"field":k,"unlisted":sorted(unknown)})
  for k in ("withWatchProviders","withoutWatchProviders"):
   ids={i for i in str(f.get(k) or "").replace("|",",").split(",") if i}
   unknown=ids-set(providers.get("provider_"+mt+"_BR",dict.fromkeys(ids)))
   if unknown:invalid.append({"folder_id":row["folder_id"],"source":s["title"],"media":mt,"field":k,"unlisted":sorted(unknown)})
error=[compact_result(r) for r in results if r["result"] in ("error","untested","empty")]
small=[compact_result(r) for r in results if r["result"]=="ok" and isinstance(r["total"],int) and r["total"]<10]
future=[compact_result(r)|{"future_first_page":r["future"]} for r in results if r.get("future",0)>0]
# Separate API-level exact duplicate queries from intentional same-theme relations.
summary={"checked_at_brt":TODAY,"nuvio_resolver_pin":"29184842c62eedffd60082ff250f060303b7492e","sources":len(rows),"unique_http_requests":len(groups),"effective_query_count":len(eff),"effective_duplicate_groups":dups,"status_by_provider":{p:dict(collections.Counter(r["result"] for r in results if r["provider"]==p)) for p in ("tmdb","trakt")},"section_results":[{"section":h["title"],"id":h["id"],"counts":dict(collections.Counter(r["result"] for r in byhub[h["id"]]))} for h in CFG],"errors_empty_untested":error,"nonempty_under_10":small,"invalid_genre_provider_refs":invalid,"identity_metadata_counts":dict(collections.Counter(str(m["http"]) for m in meta)),"metadata_failed":[m for m in meta if m["http"]!=200],"watch_provider_BR":providers,"future_entries_first_page":len(future)}
(OUT/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
(OUT/"future-page-results.json").write_text(json.dumps(future,ensure_ascii=False,indent=2)+"\n")
with (OUT/"sources.csv").open("w",newline="",encoding="utf-8") as f:
 writer=csv.DictWriter(f,fieldnames=list(compact_result(results[0])));writer.writeheader();writer.writerows(compact_result(r) for r in results)
print(json.dumps({k:v for k,v in summary.items() if k in ["status_by_provider","sources","unique_http_requests","effective_query_count","identity_metadata_counts","section_results"]},ensure_ascii=False,indent=2))
