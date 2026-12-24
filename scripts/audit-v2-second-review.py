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

TERMS=["star wars","star wars universe","monsterverse","godzilla","king kong","kaiju","cult film","cult classic","machine learning","pawnshop","forensic","cold case","historical documentary","engineering","vehicle","automobile","car customization"]
SEARCH={
 "collection":["Star Trek","Dragon Ball Z","Dragon Ball Super","Dragon Ball","Naruto Shippuden","Naruto","Pokémon","Pokemon","Transformers","Bumblebee","Minions","How to Train Your Dragon","Alien vs Predator","Prometheus","Marvel Spider-Man","Godzilla"],
 "company":["20th Century Fox","20th Century Studios","Warner Bros. Television","Sony Pictures Animation"],
 "keyword":TERMS
}
def discover(task):
 k,q=task;b,c,_=request("tmdb","search/"+k,{"query":q,"page":1,"language":"en-US"})
 return {"kind":k,"query":q,"http":c,"hits":[{"id":i.get("id"),"name":i.get("name") or i.get("title"),"original_name":i.get("original_name")} for i in (b or {}).get("results",[])[:15]]}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:searched=list(ex.map(discover,[(k,q) for k,v in SEARCH.items() for q in v]))
tasks={}
for r in searched:
 if r["kind"]=="collection":
  for i in r["hits"][:8]:
   # Search results alone are not proof of contents. Inspect every candidate collection.
   ident=i["id"]
   if ident:tasks[ident]=i["name"]
def collection(ident):
 b,c,_=request("tmdb",f"collection/{ident}",{"language":"pt-BR"})
 return {"id":ident,"http":c,"name":(b or {}).get("name"),"parts":[{"id":i.get("id"),"title":i.get("title"),"original_title":i.get("original_title"),"date":i.get("release_date")} for i in (b or {}).get("parts",[])]}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:checked=list(ex.map(collection,tasks))
# Source intent checks with verified exact keyword identity; keep source paths data-only.
kw={}
for r in searched:
 if r["kind"]=="keyword":
  x=next((i for i in r["hits"] if (i.get("name") or "").casefold()==r["query"].casefold()),None)
  if x:kw[r["query"]]=x["id"]
cases=[]
if "star wars" in kw:
 for media in ("movie","tv"):
  cases.append(("Star Wars only",media,{"with_keywords":str(kw["star wars"]),"sort_by":"popularity.desc","without_genres":"99"}))
  cases.append(("Star Wars + Lucasfilm",media,{"with_keywords":str(kw["star wars"]),"with_companies":"1","sort_by":"popularity.desc","without_genres":"99"}))
if "monsterverse" in kw:cases.append(("MonsterVerse","movie",{"with_keywords":str(kw["monsterverse"]),"sort_by":"popularity.desc"}))
if "godzilla" in kw:cases.append(("Godzilla","movie",{"with_keywords":str(kw["godzilla"]),"sort_by":"popularity.desc"}))
if "cult film" in kw:cases.append(("Cinema cult","movie",{"with_keywords":"|".join(str(kw[t]) for t in ("cult film","cult classic") if t in kw),"sort_by":"popularity.desc","vote_count.gte":10,"without_genres":"99"}))
def probe(case):
 name,media,q=case;b,c,_=request("tmdb","discover/"+media,dict(q,language="pt-BR",page=1))
 return {"case":name,"media":media,"params":q,"http":c,"total":(b or {}).get("total_results"),"sample":[{"id":i.get("id"),"title":i.get("title") or i.get("name"),"genre_ids":i.get("genre_ids")} for i in (b or {}).get("results",[])[:10]]}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:probes=list(ex.map(probe,cases))
(OUT/"second-pass.json").write_text(json.dumps({"checked_at_brt":TODAY,"searches":searched,"collections":checked,"probes":probes},ensure_ascii=False,indent=2)+"\n")
print("Verified",len(checked),"collection identities;",len(probes),"targeted source probes.")
