"""Read-only live catalog audit; reproduce NuvioTV dev 2918484 resolver HTTP parameters.
Only metadata (no content streams), no credential or profile data is saved.
"""
import collections, concurrent.futures, csv, datetime, hashlib, json, os, threading, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/collections-v2-second-review";OUT.mkdir(parents=True,exist_ok=True)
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

terms=["jedi","sith","lightsaber","galactic empire","space opera","star wars rebels","transformers","transforming robot","midnight movie","b movie","cult following","cult movie","cult favorite","cult cinema","cult classic","cult film","surrealism","independent film"]
def keyword(term):
 b,c,_=request("tmdb","search/keyword",{"query":term,"page":1})
 hits=[{"id":x["id"],"name":x["name"]} for x in (b or {}).get("results",[]) if "id" in x and "name" in x]
 return {"term":term,"http":c,"exact":next((i for i in hits if i["name"].casefold()==term),None),"top":hits[:5]}
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:ks=list(ex.map(keyword,terms))
k={r["term"]:str(r["exact"]["id"]) for r in ks if r["exact"]}
def ids(*names):return "|".join(dict.fromkeys(k[n] for n in names if n in k))
cases=[]
for media in ("movie","tv"):
 if ids("jedi","sith","lightsaber","galactic empire","space opera","star wars rebels"):
  for sort in ("popularity.desc","vote_average.desc"):
   cases.append(("star-wars-"+media,media,{"with_companies":"1","with_keywords":ids("jedi","sith","lightsaber","galactic empire","space opera","star wars rebels"),"without_genres":"99","sort_by":sort,"vote_count.gte":15 if sort=="vote_average.desc" else None}))
 if ids("transformers","transforming robot"):
  cases.append(("transformers-"+media,media,{"with_companies":"4","with_keywords":ids("transformers","transforming robot"),"sort_by":"popularity.desc"}))
if ids("midnight movie","b movie","cult following","cult movie","cult favorite","cult cinema","cult classic","cult film"):
 cases.append(("cult","movie",{"with_keywords":ids("midnight movie","b movie","cult following","cult movie","cult favorite","cult cinema","cult classic","cult film"),"sort_by":"popularity.desc","vote_count.gte":10,"without_genres":"99"}))
def query(r):
 n,mt,p=r;p={k:v for k,v in p.items() if v is not None};b,c,_=request("tmdb","discover/"+mt,dict(p,language="pt-BR",page=1))
 return {"name":n,"media":mt,"params":p,"http":c,"total":(b or {}).get("total_results"),"sample":[{"id":i.get("id"),"title":i.get("title") or i.get("name")} for i in (b or {}).get("results",[])[:20]]}
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:probes=list(ex.map(query,cases))
(OUT/"identity-probes.json").write_text(json.dumps({"keywords":ks,"probes":probes},ensure_ascii=False,indent=2)+"\n")
