"""Consolidate the preserved Collections V2 export without changing live settings.
Run: python scripts/consolidate-collections-v2.py ORIGINAL.json config/cover-typography-manifest.json OUTDIR --as-of 2026-12-24
"""
from pathlib import Path
import argparse, collections, copy, datetime, hashlib, json, re
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('covers');p.add_argument('out');p.add_argument('--as-of',default='2026-12-24');a=p.parse_args()
D=json.loads(Path(a.source).read_text()); C=json.loads(Path(a.covers).read_text()); out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
H={h['id']:h for h in D}; F={f['id']:f for h in D for f in h['folders']}; owner={f['id']:h['id'] for h in D for f in h['folders']}
ORIG={}; events=[]; archives={}; renamed=set(); moved=set()
for i,f in F.items():
 for n,s in enumerate(f['sources']):
  oid=f'{i}:{n+1}';ORIG[oid]={'folder':i,'source':copy.deepcopy(s)};s['_origin']=[oid]
def event(kind,**kwargs):events.append({'kind':kind,**kwargs})
def add_folder(id,title,hub,template='mood-romance'):
 assert id not in F
 f=copy.deepcopy(F[template]);f.update(id=id,title=title,sources=[],coverImageUrl=None,hideTitle=False,coverEmoji=None,focusGifUrl=None,heroVideoUrl=None,titleLogoUrl=None,heroBackdropUrl=None,focusGifEnabled=False,catalogSources=[])
 H[hub]['folders'].append(f);F[id]=f;owner[id]=hub;event('create',folder=id,title=title)
 return f
def rename(id,title):
 f=F[id]
 if f['title']!=title:
  event('rename',folder=id,old=f['title'],new=title);f['title']=title;renamed.add(id);f['coverImageUrl']=None;f['hideTitle']=False
def move(id,hub):
 old=owner[id]
 if old==hub:return
 H[old]['folders'].remove(F[id]);H[hub]['folders'].append(F[id]);owner[id]=hub;moved.add(id);F[id]['coverImageUrl']=None;F[id]['hideTitle']=False;event('move',folder=id,old=old,new=hub)
def take(id,predicate=lambda s:True):
 old=F[id]['sources'];selected=[s for s in old if predicate(s)];F[id]['sources']=[s for s in old if not predicate(s)];return selected
def append(dst,items,prefix=None):
 for s in items:
  if prefix:s['title']=prefix+' · '+s['title']
  F[dst]['sources'].append(s)
def route(src,dst,predicate=lambda s:True,prefix=None):
 ss=take(src,predicate);append(dst,ss,prefix);event('route',source=src,target=dst,count=len(ss))
def remove_empty(id):
 assert not F[id]['sources'],(id,len(F[id]['sources']))
 old=owner.pop(id);H[old]['folders'].remove(F.pop(id));event('remove',folder=id,section=old)
def merge(src,dst,prefix=None):
 assert src!=dst
 route(src,dst,prefix=prefix);remove_empty(src)
def update(s,reason,**fields):
 s['filters']=s.get('filters') or {}
 for k,v in fields.items():s['filters'][k]=v
 event('filter',origins=s['_origin'],reason=reason,changes=fields);return s
def split_genres(src,targets):
 for s in take(src):
  codes=s['filters']['withGenres'].split('|')
  assert set(codes)==set(targets),(src,codes,targets)
  for c in codes:
   t=copy.deepcopy(s);update(t,'Distribute original OR across mutually labelled theme owners',withGenres=c);append(targets[c],[t])
 remove_empty(src)
def find_hub(s):return owner[s]
def network_folder(id,title,items):
 if id not in F:add_folder(id,title,'hub-streaming','streaming-hbo-rede')
 append(id,items)
def filter_genre(s,genre,reason):
 old=(s.get('filters') or {}).get('withGenres')
 if old and ',' in old: return s if genre in old.split(',') else update(s,reason,withGenres=genre+','+old)
 return update(s,reason,withGenres=genre)
def copy_query(s,reason,**filters):
 t=copy.deepcopy(s);t['_origin']=[];update(t,reason,**filters);return t
def as_of(days):return (datetime.date.fromisoformat(a.as_of)+datetime.timedelta(days=days)).isoformat()
def recent_window(id,days=180):
 for s in F[id]['sources']:
  if s['provider']=='tmdb' and s['tmdbSourceType']=='DISCOVER':
   update(s,'Bound the stated recent-release window',releaseDateGte=as_of(-(120 if s['mediaType']=='TV' else days)),releaseDateLte=a.as_of)
# ---- Primary ownership of thematic genres ----
for id,title in [('mood-action-adventure','Ação e aventura'),('mood-science-fiction','Ficção científica'),('mood-drama','Drama'),('mood-horror','Terror'),('mood-suspense','Suspense'),('mood-crime','Crime e investigação'),('mood-history','História e política'),('mood-sports','Esportes')]:
 add_folder(id,title,'hub-moods-themes')
# place new anchors before the subthemes
mh=H['hub-moods-themes'];newids=['mood-action-adventure','mood-science-fiction','mood-drama','mood-horror','mood-suspense','mood-crime','mood-history','mood-sports'];mh['folders']=[F[i] for i in newids]+[f for f in mh['folders'] if f['id'] not in newids]
for src,dst,pref in [
 ('movies-romance','mood-romance','Filmes'),('series-romance','mood-romance','Séries'),
 ('movies-romance-e-comedia','mood-romance','Comédia romântica'),
 ('movies-fantasy','mood-fantasy','Filmes'),('series-scifi-fantasy','mood-fantasy','Séries · ficção e fantasia'),
 ('movies-scifi','mood-science-fiction','Filmes'),('movies-action-adventure','mood-action-adventure','Filmes'),
 ('series-action-adventure','mood-action-adventure','Séries'),('movies-aventura','mood-action-adventure','Aventura'),
 ('movies-horror','mood-horror','Filmes'),('movies-thriller','mood-suspense','Filmes'),
 ('movies-misterio','mood-mystery-investigation','Filmes'),('series-mystery-thriller','mood-mystery-investigation','Séries'),
 ('series-series-de-misterio','mood-mystery-investigation','Séries'),('movies-crime-mafia','mood-crime','Filmes'),
 ('movies-drama','mood-drama','Filmes'),('series-drama','mood-drama','Séries'),
 ('movies-comedy','mood-comedy','Filmes'),('series-comedy','mood-comedy','Séries'),
 ('movies-historia-e-biografias','mood-history','Filmes históricos'),('movies-sports','mood-sports','Filmes'),
 ('series-series-historicas-e-de-guerra','mood-history','Séries · guerra e política'),
 ('movies-cinema-de-animacao','animation-great','Filmes de animação'),('series-series-de-animacao','animation-great','Séries de animação'),
 ('movies-cinema-familiar','animation-family','Filmes'),('series-series-familiares','animation-family','Séries')]:
 merge(src,dst,pref)
split_genres('movies-war-history',{'10752':'mood-war','36':'mood-history'})
split_genres('movies-thriller-mystery',{'53':'mood-suspense','9648':'mood-mystery-investigation'})
split_genres('series-crime-investigation',{'80':'mood-crime','9648':'mood-mystery-investigation'})
# This old "terror e sobrenatural" query was mystery OR sci-fi/fantasy, not terror.
split_genres('series-horror-supernatural',{'9648':'mood-mystery-investigation','10765':'mood-fantasy'})
# Add accurate genre anchors from existing predicates, never invent external keyword IDs.
# In TV, genre 10765 joins sci-fi and fantasy, hence its broad rows reside in Fantasia.
for id in ['mood-fantasy','mood-science-fiction','mood-horror','mood-suspense','mood-crime','mood-drama','mood-action-adventure','mood-history','mood-sports']:
 for s in F[id]['sources']:
  if s['mediaType']=='TV' and (s.get('filters') or {}).get('withGenres')=='10765':
   if not s['title'].startswith('Séries'):s['title']='Séries · ficção e fantasia · '+s['title']
# ---- Anime: maintain medium-specific concepts, not generic duplicate genres ----
merge('anime-romance-slice','anime-shoujo-josei')
route('anime-shoujo-josei','mood-romance',lambda s:s['title'] in ('Romance','Filmes de romance'),'Anime')
route('anime-shoujo-josei','mood-drama',lambda s:s['title']=='Drama','Anime')
route('anime-shoujo-josei','anime-vida-escolar',lambda s:s['title']=='Vida escolar')
remove_empty('anime-shoujo-josei')
merge('anime-shounen','anime-action-adventure')
route('anime-action-adventure','anime-artes-marciais-e-torneios',lambda s:(s.get('filters') or {}).get('withKeywords')=='779')
route('anime-action-adventure','mood-fantasy',lambda s:(s.get('filters') or {}).get('withGenres')=='16,10765','Anime')
merge('anime-action-adventure','mood-action-adventure','Anime')
merge('anime-upcoming','anime-current-season','Estreias por gênero')
recent_window('anime-current-season')
route('anime-popular','mood-action-adventure',lambda s:s['title']=='Ação e aventura','Anime')
route('anime-popular','mood-fantasy',lambda s:s['title']=='Fantasia','Anime')
# Distinguish true general rankings versus a generic genre/medium combination.
route('anime-seinen','mood-drama',lambda s:s['title'] in ('Drama','Filmes dramáticos'),'Anime')
route('anime-seinen','mood-mystery-investigation',lambda s:s['title']=='Mistério','Anime')
merge('anime-seinen','mood-fantasy','Anime')
route('anime-horror-psychological','mood-mystery-investigation',lambda s:s['title']=='Mistério','Anime')
route('anime-horror-psychological','mood-drama',lambda s:s['title']=='Drama psicológico','Anime')
merge('anime-horror-psychological','mood-horror','Anime')
route('anime-isekai-fantasy','mood-fantasy',lambda s:s['title'] in ('Fantasia e magia','Filmes de fantasia'),'Anime')
merge('anime-isekai-fantasy','anime-isekai-e-mundos-de-jogo')
# ---- Asia: geography owns the regional catalogue; genre goes to Climas ----
merge('special-asia','asia-cinema')
for s in take('asia-romance'):
 fl=s['filters'];kw=fl.get('withKeywords');lang=fl.get('withOriginalLanguage')
 if kw=='9840':append('mood-romance',[s],'Doramas')
 else:append({'ko':'asia-kdramas','zh':'asia-cdramas','ja':'asia-jdramas'}[lang],[s])
remove_empty('asia-romance')
for s in take('asia-historical'):
 fl=s['filters']
 if s['mediaType']=='MOVIE':append('mood-history',[s],'Cinema asiático')
 else:
  place={'ko':'asia-kdramas','zh':'asia-cdramas','ja':'asia-jdramas'}[fl.get('withOriginalLanguage')]
  assert fl['withGenres']=='18|10768'
  dr=copy.deepcopy(s);update(dr,'Drama geral cannot be called historical; preserve country drama query',withGenres='18');append(place,[dr])
  update(s,'TV war/politics is not an attestation of historical doramas',withGenres='10768');append('mood-history',[s],'Doramas · guerra e política')
remove_empty('asia-historical')
merge('asia-crime-thriller','mood-crime','Ásia')
merge('asia-fantasy','mood-fantasy','Ásia')
# ---- Discovery: editorial shortcuts should be distinct, not mirrored catalogs ----
merge('discover-community','special-awards')
merge('discover-classicos-para-redescobrir','discover-rediscovered')
merge('special-classics','discover-rediscovered','Cinema clássico')
route('discover-hidden-gems','discover-cinema-mundial-em-alta',lambda s:s['tmdbSourceType']=='DISCOVER')
merge('discover-hidden-gems','movies-independent')
for s in take('discover-animacao-em-evidencia'):
 append('animation-recent' if 'release_date' in s['sortBy'] or 'air_date' in s['sortBy'] else 'animation-great',[s])
remove_empty('discover-animacao-em-evidencia')
# Preserve the cross-platform overview as two combined, genuinely different release cuts;
# original platform sources are moved to their respective catalog owners.
stream=take('discover-streaming-new');providers=[]
for s in stream:
 fl=s['filters'];st=fl['withWatchProviders'];providers+=st.split('|') if s['mediaType']=='MOVIE' else []
 dest={'8|1796':'streaming-netflix','9|119':'streaming-prime','337':'streaming-disney','384|1899|1825':'streaming-max','350':'streaming-apple','531|2303|2616':'streaming-paramount','307':'streaming-globoplay','283':'streaming-crunchyroll'}[st]
 append(dest,[s])
# Use known provider ids and the existing release dates fields. Source is a new aggregate, not platform-added date.
for mv in ('MOVIE','TV'):
 proto=next(s for s in stream if s['mediaType']=='MOVIE')
 t=copy_query(proto,'Cross-provider recent theatrical/TV release available in BR',withWatchProviders='|'.join(dict.fromkeys(providers+(['283'] if mv=='TV' else []))),releaseDateGte=as_of(-120 if mv=='TV' else -180),releaseDateLte=a.as_of)
 t['mediaType']=mv;t['sortBy']='primary_release_date.desc' if mv=='MOVIE' else 'first_air_date.desc';t['title']='Filmes recentes disponíveis' if mv=='MOVIE' else 'Séries recentes disponíveis';append('discover-streaming-new',[t])
rename('discover-streaming-new','Lançamentos disponíveis no streaming')
# The published refresh routine already uses real future windows for anticipated entries.
for s in F['discover-anticipated']['sources']:update(s,'Upcoming release window; existing project uses this contract',releaseDateGte=as_of(1),releaseDateLte=as_of(365),voteCountGte=None)
rename('discover-anticipated','Próximas estreias')
recent_window('discover-new-releases')
# Distinct source list selection only: exact overlaps dedup below.
route('discover-cult-favorites','movies-independent',lambda s:s.get('tmdbId')==8658958)
for s in F['series-airing']['sources']:
 update(s,'Séries atuais must have an explicit recent window',releaseDateGte=as_of(-365),releaseDateLte=a.as_of)
for s in F['series-completed']['sources']:
 # Keep fixed classic/consagradas cutoffs; prevent overlap with current window.
 old=(s.get('filters') or {}).get('releaseDateLte')
 if not old or old>as_of(-366):update(s,'Separate classics from recent-release period',releaseDateLte=as_of(-366))
# "Para maratonar" was not a duration/episode-count filter; move awarded miniseries to the dedicated owner.
route('discover-binge','series-miniseries',lambda s:s['provider']=='trakt')
# Remaining highly rated series are appropriate for a consagradas collection; not duration/length.
merge('discover-binge','series-completed','Seleções aclamadas')
for s in F['series-completed']['sources']:
 if s.get('tmdbSourceType')=='DISCOVER':
  old=(s.get('filters') or {}).get('releaseDateLte')
  if not old or old>as_of(-366):update(s,'Preserve disjoint current and established catalog windows',releaseDateLte=as_of(-366))
  if 'curtas' in s['title']:s['title']='Séries aclamadas desde 2010'
# ---- Animation and nostalgic TV ----
merge('classic-cartoons-nickelodeon-acervo-classico','cartoons-nickelodeon')
for s in F['cartoons-nickelodeon']['sources']:filter_genre(s,'16','Cartoon network must select animation, not live action')
merge('cartoons-brazilian','brazil-animacao-brasileira')
merge('animation-family-walt-disney-studios','animation-disney')
# Walt Disney Pictures includes nonanimation. Retain original studio catalogue under studio index,
# rather than pretending it is animation.
route('animation-disney','special-studios',lambda s:s.get('tmdbId')==2)
for i in ['cartoons-disney-classics','cartoons-disney-tv','cartoons-dreamworks-tv','cartoons-warner-looney']:
 for s in F[i]['sources']:
  filter_genre(s,'16','Cartoons and nostalgic catalogue requires animation')
  if i=='cartoons-disney-classics':update(s,'Classic Disney temporal cut',releaseDateLte='2009-12-31')
for i in ('classic-cartoons-adult-swim','classic-cartoons-disney-junior','classic-cartoons-pbs-animacoes'):move(i,'hub-animation-family')
for i in ('animation-family-aventura-em-familia','animation-family-comedia-para-toda-a-familia','animation-family-fantasia-para-toda-a-familia'):
 merge(i,'animation-family',F[i]['title'])
# Separate recency from acclaim and keep generic formats in one hub.
for i in ('MOVIE','TV'):
 route('animation-great','animation-recent',lambda s:s['mediaType']==i and ('release_date' in s['sortBy'] or 'air_date' in s['sortBy']))
recent_window('animation-recent')
rename('animation-great','Animações populares e aclamadas')
for s in F['animation-recent']['sources']:
 if s['title']=='Curtas e especiais':s['title']='Séries de animação recentes'
# ---- Program format vs network identities ----
for i in ('tv-programs-a-e','tv-programs-mtv','tv-programs-bravo','tv-programs-travel-channel','tv-programs-science-channel','tv-programs-motortrend','tv-programs-smithsonian-channel','tv-programs-oxygen','tv-programs-cooking-channel','tv-programs-game-show-network','tv-history-channel','tv-national-geographic'):
 move(i,'hub-streaming')
merge('tv-animal-planet','docs-nature','Animal Planet / vida selvagem')
# Brand/network rows go to the network catalogue; theme rows remain in programs.
for src,net,title,nw in [('tv-food-network','streaming-food-network-rede','Food Network · rede','143'),('tv-tlc-lifestyle','streaming-tlc-rede','TLC · rede','84'),('tv-hgtv-homes','streaming-hgtv-rede','HGTV · rede','210'),('tv-discovery-science','streaming-discovery-rede','Discovery Channel · rede','64')]:
 ss=take(src,lambda s:(s.get('filters') or {}).get('withNetworks')==nw)
 network_folder(net,title,ss)
for src,title in [('tv-food-network','Culinária e gastronomia'),('tv-tlc-lifestyle','Transformações e estilo de vida'),('tv-hgtv-homes','Casas e reformas')]:rename(src,title)
merge('tv-discovery-science','tv-cars-machines','Ciência e engenharia')
# Retain network as its own catalogue, documentary genre goes to documentary owner.
network_folder('streaming-investigation-discovery','Investigation Discovery · rede',take('tv-investigation-id',lambda s:(s.get('filters') or {}).get('withNetworks') is not None))
merge('tv-investigation-id','docs-true-crime','Investigações televisivas')
merge('tv-programs-imoveis-e-estilo-de-vida','tv-hgtv-homes','Imóveis')
merge('tv-programs-talentos-e-conhecimentos','tv-game-shows','Talentos e conhecimentos')
route('tv-talk-late-night','brazil-programas-brasileiros',lambda s:(s.get('filters') or {}).get('withOriginCountry')=='BR')
rename('tv-talk-late-night','Talk shows e entrevistas')
# ---- Documentary, Brazilian, studio and provider owners ----
merge('documentaries-biografias-e-historias-reais','docs-biographies','Histórias reais')
merge('brazil-globoplay-brasil','streaming-globoplay')
rename('brazil-cinema-de-outros-tempos','Cinema brasileiro de 1990–2009')
rename('streaming-max','Max')
route('special-studios','movies-independent',lambda s:s.get('tmdbId') in (41077,43,10146))
route('special-studios','animation-pixar',lambda s:s.get('tmdbId')==3)
# Resolve mixed OR genres into explicit separate owners, preserving each input origin.
def split_mixed(id, predicate, variants):
 for s in take(id,predicate):
  for dst,genres,label in variants:
   t=copy.deepcopy(s);update(t,'Split ambiguous union into explicit named genre',withGenres=genres);t['title']=label;append(dst,[t])
split_mixed('mood-crime',lambda s:(s.get('filters') or {}).get('withGenres')=='80|9648',[
 ('mood-crime','80','Doramas policiais'),('mood-mystery-investigation','9648','Doramas de mistério')])
split_mixed('mood-crime',lambda s:(s.get('filters') or {}).get('withGenres')=='80|53',[
 ('mood-crime','80','Cinema asiático policial'),('mood-suspense','53','Cinema asiático de suspense')])
split_mixed('mood-action-adventure',lambda s:(s.get('filters') or {}).get('withGenres')=='16,10759|10765',[
 ('mood-action-adventure','16,10759','Anime · Ação e aventura'),('mood-fantasy','16,10765','Anime · Fantasia')])
split_mixed('mood-drama',lambda s:(s.get('filters') or {}).get('withGenres')=='16,18|9648',[
 ('mood-drama','16,18','Anime · Drama'),('mood-mystery-investigation','16,9648','Anime · Mistério')])
split_mixed('mood-horror',lambda s:(s.get('filters') or {}).get('withGenres')=='16,9648|27',[
 ('mood-horror','16,27','Filmes de anime · Terror'),('mood-mystery-investigation','16,9648','Filmes de anime · Mistério')])
# The sports classics row omitted its sports keyword, admitting every classic.
for s in F['mood-sports']['sources']:
 if not s['filters'].get('withKeywords'):update(s,'Use same 6075 sports predicate as its original popular/recent/best rows',withKeywords='6075')
# TV sci-fi/fantasy is a merged TMDB genre. Make specific TV sci-fi and horror
# routes from keyword IDs already used by the original themed collections.
t=copy_query(F['mood-fantasy']['sources'][1],'TV science fiction from existing space/alien/AI keywords',withGenres='10765',withKeywords='9882|9951|310|14544|803|679',voteCountGte=10)
t['mediaType']='TV';t['sortBy']='popularity.desc';t['title']='Séries · Sci-fi espacial e tecnológica';append('mood-science-fiction',[t])
t=copy_query(F['mood-supernatural-horror']['sources'][1],'TV horror from existing supernatural and psychological keywords',withKeywords='256183|12565|2340')
t['title']='Séries · Terror sobrenatural e psicológico';append('mood-horror',[t])
# For a general movie/TV row in the principal themed folders, exclude documentary
# and animation only if the folder has a separate anime branch already.
for id in ('mood-romance','mood-fantasy','mood-comedy','mood-action-adventure','mood-drama','mood-mystery-investigation','mood-horror'):
 for s in F[id]['sources']:
  fl=s.get('filters') or {};gs=(fl.get('withGenres') or '').replace('|',',').split(',')
  if s['mediaType']=='MOVIE' and '16' not in gs and not fl.get('withoutGenres') and s['tmdbSourceType']=='DISCOVER' and fl.get('withGenres') and not fl.get('withOriginCountry'):
   update(s,'Separate general live-action route from explicit animation subroutes',withoutGenres='16,99')
# The Climas route is fiction-oriented; actual factual documentaries and TV
# programs have dedicated owners. Apply this consistently without excluding anime.
for f in H['hub-moods-themes']['folders']:
 for s in f['sources']:
  if s['tmdbSourceType']!='DISCOVER':continue
  fl=s.get('filters') or {};ex=set(filter(None,(fl.get('withoutGenres') or '').split(',')))
  needed={'99'} if s['mediaType']=='MOVIE' else {'99','10763','10764','10767'}
  if not needed.issubset(ex):update(s,'Separate fictional themes from documentaries, news, reality and talk formats',withoutGenres=','.join(sorted(ex|needed,key=int)))
# Romance has separate Japanese animation and country rows. Consolidate the
# redundant general drama/comedy constraint; country aggregate retains only
# Taiwan/Thailand, not countries already explicitly represented.
for s in F['mood-romance']['sources']:
 fl=s['filters']
 if s['mediaType']=='TV' and fl.get('withKeywords')=='9840':
  if not fl.get('withOriginCountry') and '16' not in (fl.get('withGenres') or '').replace('|',',').split(','):
   ex=set((fl.get('withoutGenres') or '').split(','))|{'16'}
   update(s,'One live-action series romance predicate instead of general plus genre-restricted copy',withGenres=None,withoutGenres=','.join(sorted(filter(None,ex),key=int)))
  if fl.get('withOriginCountry')=='KR|JP|CN|TW|TH':update(s,'KR/JP/CN are represented as separate existing rows',withOriginCountry='TW|TH');s['title']='Doramas · Taiwan e Tailândia'
  if fl.get('withOriginCountry')=='JP' and fl.get('withGenres')=='18' and not fl.get('withoutGenres','').startswith('16'):
   update(s,'Same verified romance keyword and Japan scope, avoid duplicate drama-only branch',withGenres=None)
# Sports is a theme across film and TV, but documentary sports remains separate.
t=copy_query(F['mood-sports']['sources'][1],'TV fiction sports uses original sports keyword 6075',withGenres=None,withoutGenres='16,99,10763,10764,10767',voteCountGte=5)
t['mediaType']='TV';t['sortBy']='popularity.desc';t['title']='Séries de ficção esportiva';append('mood-sports',[t])
# Source rows routed into new theme owners must still have human-readable, distinct labels.
# Use exact normalized signature and a second within-folder redundancy rule (only different vote floors).
def canonical(v):
 if isinstance(v,str) and re.fullmatch(r'[\w-]+(?:[,|][\w-]+)+',v) and not (',' in v and '|' in v):
  sep=',' if ',' in v else '|';return sep.join(sorted(v.split(sep)))
 return v
def key(s,ignore_votes=False):
 d={k:canonical(v) for k,v in s.items() if k not in ('title','filters','_origin') and v is not None}
 if s.get('tmdbId') is not None or s.get('traktListId') is not None:d.pop('genre',None)
 d['filters']={k:canonical(v) for k,v in (s.get('filters') or {}).items() if v is not None and (not ignore_votes or k!='voteCountGte')}
 return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def priority(id,s):
 h=owner[id];fl=s.get('filters') or {}
 # Stable specialist owners take precedence over a copied discovery shortcut.
 if fl.get('withWatchProviders'):return 0 if h=='hub-streaming' else 9
 if s.get('provider')=='trakt' and id=='special-awards':return 0
 if id=='series-miniseries':return 1
 if id=='discover-weekly-top' and s.get('tmdbSourceType')=='LIST':return 0
 if id.startswith('mood-'):return 2
 if h=='hub-documentaries' and '99' in (fl.get('withGenres') or '').replace('|',',').split(','):return 1
 if h=='hub-anime' and fl.get('withOriginalLanguage')=='ja':return 1
 if h in ('hub-asia','hub-brazil','hub-animations','hub-animation-family'):return 2
 if h=='hub-discover':return 8
 if h=='hub-specials' and id in ('special-latin-america','special-europe'):return 7
 return 4
# Coalesce within each folder, choosing higher quality floors for rating and broadest
# coverage for popularity/date. This only matches identical other predicates and sort.
for id,f in list(F.items()):
 g=collections.defaultdict(list)
 for s in f['sources']:g[key(s,True)].append(s)
 final=[]
 for group in g.values():
  if len(group)==1:final+=group;continue
  def vote(s):return (s.get('filters') or {}).get('voteCountGte') or 0
  kept=max(group,key=vote) if group[0].get('sortBy')=='vote_average.desc' else min(group,key=vote)
  for x in group:
   if x is kept:continue
   kept['_origin']+=x['_origin'];event('dedup_within',folder=id,origins=x['_origin'],kept=kept['title'],reason='Same query/sort with only voting minimum different; preserve broad availability or quality floor.')
  final.append(kept)
 f['sources']=final
g=collections.defaultdict(list)
for id,f in F.items():
 for s in f['sources']:g[key(s)].append((id,s))
for group in g.values():
 if len(group)<2:continue
 best,keep=min(group,key=lambda x:(priority(x[0],x[1]),x[0]))
 for id,s in group:
  if s is keep:continue
  keep['_origin']+=s['_origin']; F[id]['sources'].remove(s); event('dedup_global',folder=id,target=best,origins=s['_origin'],query=keep['title'])
# Empty folders can occur only if all their queries are preserved in owner locations.
for id in list(F):
 if not F[id]['sources']:remove_empty(id)
# Normalize labels within each final folder without changing query semantics.
for id,f in F.items():
 seen=collections.Counter()
 for s in f['sources']:
  parts=s['title'].strip().split(' · ');parts=list(dict.fromkeys(parts))
  title=' · '.join(parts)
  if title in ('Recentes','Populares','Melhores','Clássicos','Clássicas') and id.startswith('mood-'):title=('Filmes' if s['mediaType']=='MOVIE' else 'Séries')+' · '+title
  s['title']=title;seen[title]+=1
  if seen[title]>1:
   suffix='Filmes' if s['mediaType']=='MOVIE' else 'Séries'
   s['title']=f'{title} · {suffix} {seen[title]}'
# Only published new art with unchanged titles and section is final.
CM={r['id']:r for r in C};prefix='https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/'
cover_status=[];ledger=collections.defaultdict(list)
for id,f in F.items():
 r=CM.get(id);status='pending'
 if r and r['title']==f['title'] and id not in moved and id not in renamed:
  f['coverImageUrl']=prefix+r['path'];f['hideTitle']=True;f['tileShape']='LANDSCAPE';status='approved'
 elif id in renamed or id in moved or not f.get('coverImageUrl'):
  f['coverImageUrl']=None;f['hideTitle']=False
 else:status='legacy'
 cover_status.append({'section_id':owner[id],'folder_id':id,'title':f['title'],'status':status,'url':f['coverImageUrl']})
 for k,s in enumerate(f['sources']):
  for oid in set(s.pop('_origin')):
   ledger[oid].append({'folder':id,'source_index':k+1,'signature':hashlib.sha256(key(s).encode()).hexdigest()})
assert set(ledger)==set(ORIG),(set(ORIG)-set(ledger))
assert len({id for id in F})==sum(len(h['folders']) for h in D)
assert all(h['folders'] for h in D) and all(f['sources'] for f in F.values())
allq=[key(s) for f in F.values() for s in f['sources']]
assert len(allq)==len(set(allq))
assert all(f['hideTitle'] is False or f['coverImageUrl'] for f in F.values())
def save(name,data): (out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
save('collections-v2.json',D);save('migration-events.json',events);save('source-ledger.json',dict(ledger));save('cover-status.json',cover_status)
stats={'as_of':a.as_of,'original_folders':375,'original_sources':len(ORIG),'final_folders':len(F),'final_sources':len(allq),'original_source_origins_accounted':len(ledger),'exact_duplicate_queries_remaining':len(allq)-len(set(allq)),'covers':dict(collections.Counter(r['status'] for r in cover_status)),'sections':[{'id':h['id'],'title':h['title'],'folders':len(h['folders']),'sources':sum(len(f['sources']) for f in h['folders']),'covers':dict(collections.Counter(r['status'] for r in cover_status if r['section_id']==h['id']))} for h in D],'events':dict(collections.Counter(e['kind'] for e in events))}
save('summary.json',stats);print(json.dumps(stats,ensure_ascii=False,indent=2))
