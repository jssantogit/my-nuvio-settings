"""Read-only live catalog audit; reproduce NuvioTV dev 2918484 resolver HTTP parameters.
Only metadata (no content streams), no credential or profile data is saved.
"""
import collections, concurrent.futures, csv, datetime, hashlib, json, os, threading, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/collections-v2-functional-audit";OUT.mkdir(parents=True,exist_ok=True)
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

import unicodedata
def norm(v):return "".join(c for c in unicodedata.normalize("NFKD",v.casefold()) if c.isalnum())
sources=json.loads((OUT/"results/hub-authors.json").read_text())
roles={"specials-diretores-grandes-mestres":"director","specials-diretores-cinema-contemporaneo":"director","specials-atores-grandes-nomes":"actor","specials-direcao-de-fotografia":"cinematography","specials-compositores-de-cinema":"composer","specials-roteiristas":"writer"}
jobs={"director":{"Director"},"cinematography":{"Director of Photography","Cinematography"},"composer":{"Original Music Composer","Composer"},"writer":{"Writer","Screenplay","Story","Teleplay","Adaptation"}}
def check_role(r):
 role=roles[r["folder_id"]];name=r["source_title"];b,c,_=request("tmdb","search/person",{"query":name,"language":"en-US","page":1})
 people=[i for i in (b or {}).get("results",[]) if norm(i.get("name",""))==norm(name)]
 if c!=200 or not people:return {"name":name,"role":role,"result":"identity_unverified"}
 person=people[0];id=person["id"];body,http,_=request("tmdb",f"person/{id}/combined_credits",{"language":"pt-BR"})
 if http!=200:return {"name":name,"role":role,"tmdb_id":id,"result":"credits_failed","http":http}
 target=body.get("cast" if role=="actor" else "crew",[]);target={i["id"] for i in target if i.get("media_type")=="movie" and (role=="actor" or i.get("job") in jobs[role])}
 other=collections.defaultdict(set)
 for section in ("cast","crew"):
  for x in body.get(section,[]):
   if x.get("media_type")=="movie":other[x["id"]].add(x.get("job") or "cast")
 page_ids={int(i.split(":")[-1]) for i in r["page_ids"] if i.startswith("movie:")}
 match=page_ids&target;off=page_ids-target
 return {"name":name,"role":role,"tmdb_id":id,"list_id":r["tmdb_id"],"list_total":r["total"],"first_page_movies":len(page_ids),"role_matched":len(match),"nonmatched":len(off),"native_role_credits":len(target),"other_roles_on_first_page":[{"id":i,"roles":sorted(other.get(i,set())),"title":next((v["title"] for v in r["sample"] if v["id"]==i),None)} for i in sorted(off)]}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:role_checks=list(ex.map(check_role,[r for r in sources if r["kind"]=="LIST" and r["folder_id"] in roles]))
spotlight=[];provenance=json.loads((ROOT/"docs/spotlight-artwork.json").read_text())
for f in next(h for h in CFG if h["id"]=="hub-spotlight")["folders"]:
 lid=f["sources"][0]["tmdbId"];b,c,_=request("tmdb",f"list/{lid}",{"language":"pt-BR","page":1})
 if c!=200:spotlight.append({"folder_id":f["id"],"http":c});continue
 items=list(b.get("items",[]));pages=b.get("total_pages",1) or 1;complete=True
 for page in range(2,min(pages,50)+1):
  n,status,_=request("tmdb",f"list/{lid}",{"language":"pt-BR","page":page})
  if status!=200:complete=False;continue
  items+=n.get("items",[])
 current={(i.get("media_type") or "movie",i["id"]) for i in items if i.get("id")}
 old=[a for a in provenance[f["id"]]["assets"] if a["type"] in ("movie","tv")]
 spotlight.append({"folder_id":f["id"],"folder":f["title"],"list_id":lid,"name":b.get("name"),"pages":pages,"complete":complete and pages<=50,"current_items":len(current),"old_work_assets":[a["id"] for a in old],"matches":[a["id"] for a in old if (a["type"],a["id"]) in current]})
entities=[]
for id in (1837010,1767969,535313,135498):
 b,c,_=request("tmdb",f"collection/{id}",{"language":"pt-BR"})
 entities.append({"id":id,"http":c,"name":(b or {}).get("name"),"items":[{"id":i.get("id"),"title":i.get("title")} for i in (b or {}).get("parts",[])]})
(OUT/"role-and-spotlight.json").write_text(json.dumps({"roles":role_checks,"spotlight":spotlight,"monsterverse_candidates":entities},ensure_ascii=False,indent=2)+"\n")
print("Role checks",len(role_checks),"complete spotlight",sum(x.get("complete",False) for x in spotlight))
