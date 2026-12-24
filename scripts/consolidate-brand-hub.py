"""Centralize all explicitly named distribution, network and studio brands.
Keep the original query lineage and only deduplicate exact queries.
"""
import argparse,copy,collections,hashlib,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('prior_ledger');p.add_argument('cover_status');p.add_argument('output');a=p.parse_args()
D=json.loads(Path(a.input).read_text());prior=json.loads(Path(a.prior_ledger).read_text());oldcovers={r['folder_id']:r for r in json.loads(Path(a.cover_status).read_text())};out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
H={h['id']:h for h in D};F={f['id']:f for h in D for f in h['folders']};owner={f['id']:h['id'] for h in D for f in h['folders']};brandhub='hub-streaming'
original_count=len(F);original_q=sum(len(f['sources']) for f in F.values());events=[]
for id,f in F.items():
 for j,s in enumerate(f['sources']):s['_prior']=[(id,j+1)]
def event(kind,**kw):events.append({'kind':kind,**kw})
def move(id):
 if owner[id]==brandhub:return
 old=owner[id];H[old]['folders'].remove(F[id]);H[brandhub]['folders'].append(F[id]);owner[id]=brandhub;event('move',folder=id,old=old,new=brandhub)
def add(id,title,sources):
 f=copy.deepcopy(F['streaming-netflix']);f.update(id=id,title=title,sources=sources,coverImageUrl=None,hideTitle=False,coverEmoji=None,focusGifUrl=None,heroVideoUrl=None,titleLogoUrl=None,catalogSources=[],heroBackdropUrl=None,focusGifEnabled=False)
 H[brandhub]['folders'].append(f);F[id]=f;owner[id]=brandhub;event('create',folder=id,title=title)
def take(id,cond=lambda s:True):
 f=F[id];ss=[s for s in f['sources'] if cond(s)];f['sources']=[s for s in f['sources'] if not cond(s)];return ss
def route(src,dst,cond=lambda s:True,prefix=None):
 ss=take(src,cond)
 for s in ss:
  if prefix:s['title']=prefix+' · '+s['title']
 F[dst]['sources']+=ss;event('route',source=src,target=dst,count=len(ss))
def remove(id):
 assert not F[id]['sources'];H[owner[id]]['folders'].remove(F.pop(id));owner.pop(id);event('remove',folder=id)
def merge(src,dst,prefix=None):
 route(src,dst,prefix=prefix);remove(src)
def rename(id,title):
 if F[id]['title']!=title:event('rename',folder=id,old=F[id]['title'],title=title);F[id]['title']=title
# Keep provider/distributor identities independent of the studios that share a parent.
H[brandhub]['title']='Streaming, Redes e Estúdios'
existing=[r['folder_id'] for r in oldcovers.values() if r['section_id'] in ('hub-classic-cartoons','hub-animation-family')]
nostalgia=['cartoons-warner-looney','cartoons-hanna-barbera','cartoons-mgm-tex-avery','cartoons-lantz-depatie','cartoons-disney-classics','cartoons-disney-tv','cartoons-cartoon-network','cartoons-nickelodeon','cartoons-fox-kids-jetix','cartoons-dreamworks-tv']
animation=['animation-disney','animation-pixar','animation-dreamworks','animation-ghibli','animation-family-illumination','animation-family-warner-bros-animacoes','classic-cartoons-adult-swim','classic-cartoons-disney-junior','classic-cartoons-pbs-animacoes']
for id in nostalgia+animation:move(id)
# Disney Channel's classic source belongs with the Disney television identity, not the studio.
route('cartoons-disney-classics','cartoons-disney-tv',lambda s:(s.get('filters') or {}).get('withNetworks') is not None,'Acervo clássico')
merge('cartoons-disney-classics','animation-disney','Disney clássicos')
merge('cartoons-dreamworks-tv','animation-dreamworks','DreamWorks Television')
merge('cartoons-warner-looney','animation-family-warner-bros-animacoes','Warner e Looney Tunes')
route('special-studios','animation-family-warner-bros-animacoes',lambda s:s.get('tmdbId')==17,'Warner Bros. Pictures')
route('special-studios','animation-disney',lambda s:s.get('tmdbId')==2,'Walt Disney Pictures')
rename('animation-family-warner-bros-animacoes','Warner Bros.')
rename('cartoons-mgm-tex-avery','MGM')
# Two distinct companies should have distinct identity cards.
for id,title,cid in [('brand-walter-lantz','Walter Lantz Productions',8520),('brand-depatie-freleng','DePatie-Freleng',8402)]:
 add(id,title,take('cartoons-lantz-depatie',lambda s:s.get('tmdbId')==cid))
remove('cartoons-lantz-depatie')
# Individual studio identities from the two old umbrella folders.
studios={33:('brand-universal','Universal Pictures'),4:('brand-paramount-pictures','Paramount Pictures'),34:('brand-sony-pictures','Sony Pictures'),127928:('brand-20th-century','20th Century Studios'),3172:('brand-blumhouse','Blumhouse Productions')}
for cid,(id,title) in studios.items():add(id,title,take('special-studios',lambda s:s.get('tmdbId')==cid))
remove('special-studios')
anime_studios={5438:('brand-kyoto-animation','Kyoto Animation'),21444:('brand-mappa','MAPPA'),5887:('brand-ufotable','Ufotable'),3464:('brand-madhouse','Madhouse'),529:('brand-production-ig','Production I.G'),2849:('brand-bones','Bones'),31058:('brand-wit-studio','WIT Studio'),50908:('brand-trigger','Trigger')}
for cid,(id,title) in anime_studios.items():add(id,title,[])
for s in take('anime-studios'):
 company=s.get('tmdbId') or (s.get('filters') or {}).get('withCompanies');ids=[int(i) for i in str(company).split('|')]
 for cid in ids:
  id,title=anime_studios[cid];x=copy.deepcopy(s)
  if len(ids)>1:
   x['filters']['withCompanies']=str(cid);x['title']=title;x['genre']=None
   event('split_company_union',source='anime-studios',target=id,prior=x['_prior'],original=company,selected=cid)
  F[id]['sources'].append(x)
remove('anime-studios')
# Brand-specific company sources go to brand owners; cinema independent keeps its curated lists.
for cid,(id,title) in {41077:('brand-a24','A24'),43:('brand-searchlight','Searchlight Pictures'),10146:('brand-focus','Focus Features')}.items():
 add(id,title,take('movies-independent',lambda s:s.get('tmdbId')==cid))
# Normalize source signature exactly like the previous static audit.
def key(s):
 def norm(v):
  if isinstance(v,str) and re.fullmatch(r'[\w-]+(?:[,|][\w-]+)+',v) and not (',' in v and '|' in v):
   k=',' if ',' in v else '|';return k.join(sorted(v.split(k)))
  return v
 x={k:norm(v) for k,v in s.items() if k not in ('title','filters','_prior') and v is not None}
 if s.get('tmdbId') is not None or s.get('traktListId') is not None:x.pop('genre',None)
 x['filters']={k:norm(v) for k,v in (s.get('filters') or {}).items() if v is not None}
 return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
g=collections.defaultdict(list)
for id,f in F.items():
 for s in f['sources']:g[key(s)].append((id,s))
for group in g.values():
 if len(group)<=1:continue
 id0,keep=min(group,key=lambda x:(owner[x[0]]!=brandhub,x[0]))
 for id,s in group:
  if s is keep:continue
  keep['_prior']+=s['_prior'];F[id]['sources'].remove(s);event('dedup_exact',source=id,target=id0,count=1)
# Unique source display titles; keep informative source label where possible.
for id,f in F.items():
 assert f['sources'],id
 seen=set()
 for s in f['sources']:
  title=s['title'];n=2
  while s['title'] in seen:s['title']=f'{title} · {n}';n+=1
  seen.add(s['title'])
# Preserve the original order of existing platform/network entries, then alphabetical studios.
b=H[brandhub];f0=b['folders'];initial=[f for f in f0 if f['id'] not in nostalgia+animation and not f['id'].startswith('brand-')]
rest=[f for f in f0 if f not in initial];b['folders']=initial+sorted(rest,key=lambda f:f['title'].casefold())
# Map every prior finalized row to one or more new query rows.
mapprior=collections.defaultdict(list)
for h in D:
 for f in h['folders']:
  for j,s in enumerate(f['sources']):
   for p in {tuple(x) for x in s.pop('_prior')}:mapprior[f'{p[0]}:{p[1]}'].append({'folder':f['id'],'source_index':j+1,'signature':hashlib.sha256(key(s).encode()).hexdigest()})
ledger={}
for oid,targets in prior.items():
 mapped={}
 for t in targets:
  for v in mapprior[f'{t["folder"]}:{t["source_index"]}']:mapped[(v['folder'],v['source_index'])]=v
 assert mapped,oid;ledger[oid]=list(mapped.values())
assert len(mapprior)==original_q and len(ledger)==1407
allq=[key(s) for f in F.values() for s in f['sources']];assert len(allq)==len(set(allq))
# Derive source-based identity spec; exact parent-brand exceptions are explicit.
specs=[]
existing_logo=set(nostalgia+animation)-{'cartoons-warner-looney','cartoons-lantz-depatie','cartoons-disney-classics','cartoons-dreamworks-tv'}
for f in b['folders']:
 id=f['id'];title=f['title']
 if id in existing_logo:
  old=oldcovers[id];assert old['status']=='approved'
  specs.append({'id':id,'title':title,'kind':'reuse','url':old['url']});continue
 # Provider IDs represent the same commercial brand; choose first verified provider.
 wp=sorted({int(v) for s in f['sources'] for v in str((s.get('filters') or {}).get('withWatchProviders') or '').split('|') if v})
 net=sorted({int(v) for s in f['sources'] for v in str((s.get('filters') or {}).get('withNetworks') or '').split('|') if v})
 comp=sorted({int(v) for s in f['sources'] for v in ([s.get('tmdbId')] if s.get('tmdbSourceType')=='COMPANY' else str((s.get('filters') or {}).get('withCompanies') or '').split('|')) if v})
 if wp:kind='provider';ids=wp
 elif net:kind='network';ids=net
 else:kind='company';ids=comp
 assert ids,(id,title)
 if id=='brand-depatie-freleng':specs.append({'id':id,'title':title,'kind':'cached-logo','key':'depatie','ids':ids})
 elif id=='brand-walter-lantz':specs.append({'id':id,'title':title,'kind':'cached-logo','key':'lantz','ids':ids})
 else:specs.append({'id':id,'title':title,'kind':kind,'ids':ids})
# Keep valid cover URLs; new brands are pending. Reused logos are already centered.
coverstatus=[]
for h in D:
 for f in h['folders']:
  id=f['id'];old=oldcovers.get(id)
  if old:
   c=copy.deepcopy(old);c.update(section_id=h['id'],title=f['title']);coverstatus.append(c)
  else:coverstatus.append({'section_id':h['id'],'folder_id':id,'title':f['title'],'status':'pending','url':None})
summary={'original_folders':375,'original_sources':1407,'pre_brand_folders':original_count,'pre_brand_sources':original_q,'final_folders':len(F),'final_sources':len(allq),'original_source_origins_accounted':len(ledger),'exact_duplicate_queries_remaining':0,'covers':dict(collections.Counter(r['status'] for r in coverstatus)),'brand_folders':len(b['folders']),'brand_reused':sum(x['kind']=='reuse' for x in specs),'sections':[{'id':h['id'],'title':h['title'],'folders':len(h['folders']),'sources':sum(len(f['sources']) for f in h['folders']),'covers':dict(collections.Counter(r['status'] for r in coverstatus if r['section_id']==h['id']))} for h in D],'events':dict(collections.Counter(r['kind'] for r in events))}
def save(n,data): (out/n).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
save('collections-v2.json',D);save('source-ledger.json',ledger);save('migration-events.json',events);save('prior-source-map.json',mapprior);save('cover-status.json',coverstatus);save('summary.json',summary);save('brand-spec.json',specs)
print(json.dumps(summary,ensure_ascii=False,indent=2))
