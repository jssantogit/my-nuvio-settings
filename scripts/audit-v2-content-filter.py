"""Read-only live catalog audit; reproduce NuvioTV dev 2918484 resolver HTTP parameters.
Only metadata (no content streams), no credential or profile data is saved.
"""
import collections, concurrent.futures, csv, datetime, hashlib, json, os, threading, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/collections-v2-content-filter";OUT.mkdir(parents=True,exist_ok=True)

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

# Metadata-only; never retain adult titles, descriptions, artwork or streams.
def write(name,value):
 (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n")
def get(path,q):
 b,c,_=request("tmdb",path,q);assert c==200,(path,c);return b
def probe():
 # Exact, narrow labels only. Do not block films about the industry, mature
 # ratings, ecchi, nudity, sexual violence or sexuality in general.
 known={198385:"hentai",378816:"animated porn",155477:"softcore",284535:"adult video"}
 for id,name in known.items():assert get(f"keyword/{id}",{}).get("name","").casefold()==name,(id,name)
 terms=["pornographic film","pornographic movie","pornographic animation","pornographic anime","hardcore porn","hardcore pornography","porn film","hentai anime"]
 for term in terms:
  b=get("search/keyword",{"query":term,"page":1})
  for r in b.get("results",[]):
   if r.get("name","").casefold()==term:known[r["id"]]=term
 controls=[]
 for media in ("movie","tv"):
  for id in known:
   base={"with_keywords":str(id),"include_adult":"true"}
   n=get("discover/"+media,base).get("total_results",0)
   controls.append((media,id,n))
 assert any(n for _,_,n in controls),"No positive controls"
 tests=[]
 chosen=None
 for sep in ("|",","):
  exclusion=sep.join(map(str,sorted(known)))
  results=[]
  for media,id,n in controls:
   q={"with_keywords":str(id),"without_keywords":exclusion,"include_adult":"true"}
   rem=get("discover/"+media,q).get("total_results",0)
   results.append({"media":media,"id":id,"baseline":n,"remaining":rem})
  tests.append({"separator":sep,"results":results})
  if not any(r["remaining"] for r in results):chosen=sep;break
 write("keyword-controls.json",tests)
 assert chosen,"No verified exclusion operator"
 write("policy.json",{"keyword_ids":sorted(known),"keyword_names":{str(k):v for k,v in known.items()},"separator":chosen,"scope":"pornography-specific keyword exclusions, not age classification; native TMDB Discover adult default false","metadata_only":True})
def audit():
 cfg=json.loads((ROOT/"config/collections-v2.json").read_text())
 policy=json.loads((OUT/"policy.json").read_text())
 sources=[(h["id"],f["id"],s) for h in cfg for f in h["folders"] for s in f["sources"]]
 def inspect(row):
  hub,fid,s=row;kind=s.get("tmdbSourceType");service,path,q,_=effective(s)
  r={"hub":hub,"folder":fid,"source":s["title"],"kind":kind or "TRAKT","provider":service}
  b,c,_=request(service,path,q)
  if c!=200:return dict(r,status="untested" if c=="credential_unavailable" else "error",http=c)
  if service=="trakt":
   items=[i.get("movie") or i.get("show") or {} for i in b];return dict(r,status="ok" if items else "empty",items=len(items),adult_flagged=None,scope="first page; Trakt lacks equivalent TMDB flags")
  if kind=="DISCOVER":
   raw=b.get("results",[]);pages=1
   assert set(map(int,s["filters"]["withoutKeywords"].split(policy["separator"])))>=set(policy["keyword_ids"])
  elif kind=="LIST":
   raw=b.get("items",[]);pages=b.get("total_pages") or 1
   for page in range(2,pages+1):
    p=get(path,dict(q,page=page));raw+=p.get("items",[])
  elif kind=="COLLECTION":raw=b.get("parts",[]);pages=1
  elif kind in ("PERSON","DIRECTOR"):
   raw=[i for i in b.get("crew" if kind=="DIRECTOR" else "cast",[]) if i.get("media_type")==s.get("mediaType","MOVIE").lower() and (kind!="DIRECTOR" or i.get("job","").lower()=="director")];pages=1
  else:raise AssertionError(kind)
  raw=[i for i in raw if i.get("id") and (i.get("title") or i.get("name"))]
  return dict(r,status="ok" if raw else "empty",items=len(raw),pages_checked=pages,adult_flagged=sum(i.get("adult") is True for i in raw),adult_flag_missing=sum("adult" not in i for i in raw),scope="first page" if kind=="DISCOVER" else "all returned items")
 with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:rows=list(ex.map(inspect,sources))
 write("query-audit.json",rows)
 summary={"sources":len(rows),"statuses":dict(collections.Counter((r["provider"]+"/"+r["status"]) for r in rows)),"discover":sum(r["kind"]=="DISCOVER" for r in rows),"anime_discover":sum(r["hub"]=="hub-anime" and r["kind"]=="DISCOVER" for r in rows),"discover_adult_flagged":sum(r.get("adult_flagged") or 0 for r in rows if r["kind"]=="DISCOVER"),"external_tmdb_adult_flagged":sum(r.get("adult_flagged") or 0 for r in rows if r["provider"]=="tmdb" and r["kind"]!="DISCOVER"),"external_tmdb_flag_missing":sum(r.get("adult_flag_missing",0) for r in rows if r["provider"]=="tmdb" and r["kind"]!="DISCOVER"),"external_tmdb_items":sum(r.get("items",0) for r in rows if r["provider"]=="tmdb" and r["kind"]!="DISCOVER"),"external_tmdb_pages":sum(r.get("pages_checked",0) for r in rows if r["provider"]=="tmdb" and r["kind"]!="DISCOVER"),"nonok":[r for r in rows if r["status"]!="ok"],"external_flagged_sources":[r for r in rows if r["kind"]!="DISCOVER" and (r.get("adult_flagged") or 0)>0],"scope":"Discover first page; TMDB external lists all pages, collections all parts, credits matching role/media; no per-work keyword coverage for external sources."}
 write("live-audit-summary.json",summary);print(json.dumps(summary,ensure_ascii=False))
 assert summary["statuses"].get("tmdb/ok")==1254
 assert not summary["discover_adult_flagged"]
if __name__=="__main__":
 import sys
 if sys.argv[1]=="probe":probe()
 elif sys.argv[1]=="audit":audit()
 else:raise SystemExit(2)
