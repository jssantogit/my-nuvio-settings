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

# Discover actual keyword and studio identities before constructing candidate filters.
TERMS=["auction","storage auction","storage unit","antiques","antique","antique dealer","collector","collecting","pawn shop","restoration","antique restoration","upcycling","car customization","custom car","auto mechanic","mechanic","cars","engineering","machine","machinery","mechanical engineering","animal rescue","animal shelter","veterinarian","veterinary medicine","animal rehabilitation","animal behavior","wild animal","predator","marine life","politics","political documentary","social issues","society","human rights","government","social documentary","military history","military","war","culture","cultural heritage","customs","ethnography","travel","unsolved crime","unsolved murder","cold case","forensic science","forensics","crime investigation","criminal investigation","exploration","science","kaiju","giant monster","cult film","excavation","archaeology"]
def search_keyword(term):
 b,c,_=request("tmdb","search/keyword",{"query":term,"page":1})
 hits=[{"id":x["id"],"name":x["name"]} for x in (b or {}).get("results",[]) if x.get("id") and x.get("name")]
 exact=next((x for x in hits if x["name"].strip().casefold()==term.casefold()),None)
 return {"term":term,"http":c,"exact":exact,"top":hits[:6]}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:kw=list(ex.map(search_keyword,TERMS))
byterm={x["term"]:x["exact"]["id"] for x in kw if x.get("exact")}
def orids(*terms,known=()):
 return "|".join(dict.fromkeys([str(i) for i in known]+[str(byterm[t]) for t in terms if t in byterm]))
def search_entity(task):
 typ,q=task;b,c,_=request("tmdb","search/"+typ,{"query":q,"page":1})
 return {"type":typ,"query":q,"http":c,"results":[{"id":i.get("id"),"name":i.get("name") or i.get("title"),"original_name":i.get("original_name"),"origin_country":i.get("origin_country"),"poster_path":i.get("poster_path")} for i in (b or {}).get("results",[])[:12]]}
companies=["Warner Bros. Animation","Warner Bros. Cartoons","Warner Bros. Television","DreamWorks Animation","DreamWorks Animation Television","DreamWorks Television"]
collection_queries=["MonsterVerse","Godzilla","Godzilla vs Kong","King Kong"]
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:identities=list(ex.map(search_entity,[("company",x) for x in companies]+[("collection",x) for x in collection_queries]))
network,net_status,_=request("tmdb","network/91",{})
animal=91 if net_status==200 and network.get("name","").casefold()=="animal planet" else None
def exact_company(name):
 for x in identities:
  if x["type"]=="company" and x["query"]==name:
   exact=next((i for i in x["results"] if (i.get("name") or "").casefold()==name.casefold()),None)
   if exact:return exact["id"]
 return None
warner_anim=[str(i) for i in [exact_company("Warner Bros. Animation"),exact_company("Warner Bros. Cartoons")] if i]
dreamworks_anim=[str(i) for i in [exact_company("DreamWorks Animation"),exact_company("DreamWorks Animation Television")] if i]
warner_tv=exact_company("Warner Bros. Television")
F={f["id"]:f for h in CFG for f in h["folders"]};V=[]
def variant(fid,index,label,filters=None,**source_changes):
 import copy
 f=F[fid];s=copy.deepcopy(f["sources"][index-1]);s.update(source_changes)
 if filters is not None:s["filters"].update(filters)
 V.append({"folder_id":fid,"folder":f["title"],"source_index":index,"source_title":f["sources"][index-1]["title"],"variant":label,"candidate":s})
# Only recommend alternative IDs whose official metadata matched their actual entity.
for fid,p in (("streaming-telecine","2156"),("streaming-discovery","584")):
 for j in range(1,len(F[fid]["sources"])+1):
  variant(fid,j,"verified BR partner provider",{"withWatchProviders":p})
# Broader correct studio identity, retaining the original relevant filters.
if warner_anim:
 for j in (4,5,6,7,8,9):
  variant("animation-family-warner-bros-animacoes",j,"verified Warner animation companies",{"withCompanies":"|".join(warner_anim),"withOriginalLanguage":None},tmdbSourceType="DISCOVER",tmdbId=None)
if dreamworks_anim:
 for j in range(1,8):
  variant("animation-dreamworks",j,"verified DreamWorks Animation companies",{"withCompanies":"|".join(dreamworks_anim),"withGenres":"16","withOriginalLanguage":None},tmdbSourceType="DISCOVER",tmdbId=None,sortBy=("popularity.desc" if F["animation-dreamworks"]["sources"][j-1]["sortBy"]=="original" else F["animation-dreamworks"]["sources"][j-1]["sortBy"]))
for j in (5,6):variant("animation-family-illumination",j,"lower votes for tiny genuine TV catalogue",{"voteCountGte":None})
# Confirm semantically coherent filters and separately sample their actual results.
car=orids("car customization","custom car","auto mechanic","mechanic",known=(208454,))
eng=orids("engineering","machine","machinery","mechanical engineering",known=(1576,))
auction=orids("auction","storage auction","storage unit","pawn shop")
antique=orids("antiques","antique","antique dealer","collector","collecting","pawn shop")
rest=orids("restoration","antique restoration","upcycling","antiques")
if car:variant("tv-cars-machines",2,"actual automotive keywords",{"withKeywords":car})
if eng:
 variant("tv-cars-machines",3,"actual technology and engineering keywords",{"withKeywords":eng})
 variant("tv-cars-machines",4,"actual technology and engineering keywords",{"withKeywords":eng,"withGenres":"99|10764"})
if antique:variant("tv-auctions-restoration",1,"actual antiques and collecting keywords",{"withKeywords":antique})
if auction:variant("tv-auctions-restoration",2,"actual auction keywords",{"withKeywords":auction})
if rest:variant("tv-auctions-restoration",3,"actual object restoration keywords",{"withKeywords":rest,"withGenres":"99|10764"})
if antique or auction:variant("tv-auctions-restoration",4,"constrain popularity to topic",{"withKeywords":"|".join(dict.fromkeys((antique+"|"+auction).strip("|").split("|")))})
wild=orids("animal behavior","wild animal",known=(9902,221355))
vet=orids("animal rescue","animal shelter","veterinarian","veterinary medicine","animal rehabilitation")
pred=orids("predator","marine life","wild animal",known=(9902,270))
for i,keywords,genre in [(5,wild,"99"),(6,vet,"99|10764"),(7,pred,"99"),(8,wild,"99")]:
 if keywords:variant("docs-nature",i,"verified wildlife/veterinary keywords",{"withKeywords":keywords,"withGenres":genre})
 if animal and keywords:variant("docs-nature",i,"Animal Planet + coherent keywords",{"withKeywords":keywords,"withGenres":genre,"withNetworks":str(animal)})
pol=orids("politics","political documentary","social issues","society","human rights","government","social documentary")
if pol:
 for j in range(1,5):variant("docs-society-politics",j,"politics/society only",{"withKeywords":pol})
crime=orids("unsolved crime","unsolved murder","cold case",known=(33722,))
forens=orids("forensic science","forensics","crime investigation","criminal investigation",known=(5340,33722))
if crime:
 for j in (3,5):variant("docs-true-crime",j,"verified true crime / unresolved cases",{"withKeywords":crime})
if forens:
 for j in (4,6):variant("docs-true-crime",j,"verified true crime investigations",{"withKeywords":forens})
mil=orids("military history","military","war",known=(1956,162365,273967))
if mil:
 for j in (3,4):variant("docs-war-conflicts",j,"actual military/war keywords",{"withKeywords":mil})
cul=orids("culture","cultural heritage","customs","ethnography","travel",known=(9935,))
if cul:
 for j in (2,4):variant("docs-culture-travel",j,"actual culture and travel keywords",{"withKeywords":cul})
variant("tv-national-geographic",3,"science/exploration rather than love triangle",{"withKeywords":orids("science","exploration",known=(9882,287067,9935))})
variant("franchise-monsterverse",3,"kaiju rather than general monsters",{"withKeywords":orids("kaiju","giant monster",known=(161791,11100))})
# A provider alias may be unlisted but still return sparse titles; test modern aliases.
for fid,prov in (("streaming-prime","119|2100"),("streaming-max","1899|1825"),("streaming-paramount","531|2303|582")):
 for j in (1,4):variant(fid,j,"modern verified BR aliases",{"withWatchProviders":prov})
# Explicitly test original sorting against named popularity, without guessing that HTTP 200 implies semantics.
for f in F.values():
 for j,s in enumerate(f["sources"],1):
  if s.get("provider")=="tmdb" and s.get("tmdbSourceType") in ("COMPANY","NETWORK","DISCOVER") and s.get("sortBy")=="original":
   variant(f["id"],j,"explicit supported popularity sort",sortBy="popularity.desc")
def probe(v):
 e=effective(v["candidate"]);b,c,_=request(*e[:3]);raw=(b or {}).get("results",[])
 result={k:z for k,z in v.items() if k!="candidate"}
 result.update(http=c,params=e[2],total=(b or {}).get("total_results"),items=[{"id":i.get("id"),"title":i.get("title") or i.get("name"),"date":i.get("release_date") or i.get("first_air_date")} for i in raw[:10]])
 result["folder_input"]=v["candidate"]
 return result
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:checks=list(ex.map(probe,V))
# Verify actual public image delivery without using any credential.
urls=[]
for h in CFG:
 if h.get("backdropImageUrl"):urls.append({"kind":"hub_hero","id":h["id"],"url":h["backdropImageUrl"]})
 for f in h["folders"]:
  for k in ("coverImageUrl","heroBackdropUrl","titleLogoUrl","focusGifUrl"):
   if f.get(k):urls.append({"kind":k,"id":f["id"],"url":f[k]})
def head(url):
 for attempt in range(3):
  pace()
  try:
   with urllib.request.urlopen(urllib.request.Request(url,method="HEAD",headers={"User-Agent":"CollectionsV2-Audit/1.0"}),timeout=20) as r:
    return {"http":r.status,"content_type":r.headers.get("Content-Type"),"final_url":r.geturl(),"size":r.headers.get("Content-Length")}
  except urllib.error.HTTPError as e:
   if e.code not in (429,500,502,503,504):return {"http":e.code}
  except urllib.error.URLError:pass
  time.sleep(2**attempt)
 return {"http":"network_error"}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:asset_results=dict(zip(set(r["url"] for r in urls),[])) if False else {}
unique=list(dict.fromkeys(r["url"] for r in urls))
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:asset_results=dict(zip(unique,ex.map(head,unique)))
asset_records=[dict(r,**asset_results[r["url"]]) for r in urls]
# Read all current Spotlight list pages and compare real published cover provenance.
spotlight=[]
provenance=json.loads((ROOT/"docs/spotlight-artwork.json").read_text())
for f in next(h for h in CFG if h["id"]=="hub-spotlight")["folders"]:
 source=f["sources"][0];lid=source["tmdbId"];b,c,_=request("tmdb",f"list/{lid}",{"language":"pt-BR","page":1})
 if c!=200:spotlight.append({"folder_id":f["id"],"http":c});continue
 items=list(b.get("items",[]));pages=b.get("total_pages",1) or 1;complete=True
 for page in range(2,min(pages,50)+1):
  n,status,_=request("tmdb",f"list/{lid}",{"language":"pt-BR","page":page})
  if status!=200:complete=False;continue
  items+=n.get("items",[])
 current={(i.get("media_type") or "movie",i["id"]) for i in items if i.get("id")}
 old=[a for a in provenance[f["id"]]["assets"] if a["type"] in ("movie","tv")]
 matches=[a["id"] for a in old if (a["type"],a["id"]) in current]
 spotlight.append({"folder_id":f["id"],"folder":f["title"],"list_id":lid,"name":b.get("name"),"pages":pages,"complete":complete and pages<=50,"current_items":len(current),"old_work_assets":[a["id"] for a in old],"matches":matches})
(OUT/"spotlight-freshness.json").write_text(json.dumps(spotlight,ensure_ascii=False,indent=2)+"\n")
(OUT/"targeted-diagnostics.json").write_text(json.dumps({"checked_at_brt":TODAY,"keyword_search":kw,"entity_search":identities,"animal_planet":{"id":91,"name":(network or {}).get("name"),"http":net_status},"candidate_checks":checks,"asset_delivery":asset_records},ensure_ascii=False,indent=2)+"\n")
print("Candidate probes",len(checks),"asset URLs",len(asset_records),"HTTP outcomes",collections.Counter(x["http"] for x in asset_records))
