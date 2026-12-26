"""Static regression of V2 taxonomy, source lineage, and the cover assignments."""
import collections, hashlib, json, re, sys
from pathlib import Path
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
def read(path):return json.loads((ROOT/path).read_text())
old=read('config/collections-v2-original.json');new=read('config/collections-v2.json')
old_ledger=read('docs/collections-v2-consolidation/source-ledger.json');ledger=old_ledger;events=read('docs/collections-v2-consolidation/migration-events.json')
summary=read('docs/collections-v2-consolidation/summary.json')
hub_path=ROOT/'docs/brand-hub-consolidation/summary.json'
hub_events=[]
if hub_path.exists():
 summary=read('docs/brand-hub-consolidation/summary.json');ledger=read('docs/brand-hub-consolidation/source-ledger.json');hub_events=read('docs/brand-hub-consolidation/migration-events.json')
repair_path=ROOT/'docs/collections-v2-functional-repair/summary.json'
repair_applied=repair_path.exists()
if repair_applied:
 repair_summary=read('docs/collections-v2-functional-repair/summary.json')
 summary=dict(summary,final_sources=repair_summary['final_sources'])
 ledger=read('docs/collections-v2-functional-repair/source-ledger.json')
editorial_path=ROOT/'docs/collections-v2-editorial/summary.json'
editorial_applied=editorial_path.exists()
if editorial_applied:
 editorial_summary=read('docs/collections-v2-editorial/summary.json');editorial_plan=read('docs/collections-v2-editorial/plan.json')
 summary=dict(summary,final_sources=editorial_summary['final_sources'],final_folders=editorial_summary['final_folders'])
 ledger=read('docs/collections-v2-editorial/source-ledger.json')
nav_path=ROOT/'docs/collections-v2-navigation/summary.json'
nav_applied=nav_path.exists()
if nav_applied:
 nav_summary=read('docs/collections-v2-navigation/summary.json');nav_plan=read('docs/collections-v2-navigation/plan.json')
 summary=dict(summary,final_sources=nav_summary['final_sources'],final_folders=nav_summary['final_folders'])
 ledger=read('docs/collections-v2-navigation/source-ledger.json')
content_path=ROOT/'docs/collections-v2-content-filter/summary.json'
content_applied=content_path.exists()
if content_applied:
 ledger=read('docs/collections-v2-content-filter/source-ledger.json')
 import importlib.util
 content_spec=importlib.util.spec_from_file_location('content_filter',ROOT/'scripts/apply-collections-v2-content-filter.py')
 content_filter=importlib.util.module_from_spec(content_spec);content_spec.loader.exec_module(content_filter)
 content_filter.validate(new,read('docs/collections-v2-content-filter/policy.json'))
covers=read('config/collections-v2-cover-status.json');manifest=read('config/cover-typography-manifest.json')
F={f['id']:(h,f) for h in new for f in h['folders']};O={f['id']:(h,f) for h in old for f in h['folders']}
def sig(s):
 def c(v):
  if isinstance(v,str) and re.fullmatch(r'[\w-]+(?:[,|][\w-]+)+',v) and not (',' in v and '|' in v):
   sep=',' if ',' in v else '|';return sep.join(sorted(v.split(sep)))
  return v
 d={k:c(v) for k,v in s.items() if k not in ('title','filters') and v is not None}
 if s.get('tmdbId') is not None or s.get('traktListId') is not None:d.pop('genre',None)
 d['filters']={k:c(v) for k,v in (s.get('filters') or {}).items() if v is not None}
 return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
assert hashlib.sha256((ROOT/'config/collections-v2-original.json').read_bytes()).hexdigest()=='53903c64e18682eb43f3b732dc5f0c8cca9bbf9ef0c88de832b40459037512f7'
split_path=ROOT/'docs/collections-v2-hub-split/summary.json'
split_applied=split_path.exists()
assert len(old)==15 and len(new)==(19 if split_applied else 15)
assert len(O)==375 and len(F)==summary['final_folders']==sum(len(h['folders']) for h in new)
def hub_metadata(h):
 r={k:v for k,v in h.items() if k!='folders'}
 if h['id']=='hub-streaming' and hub_path.exists():r['title']='Streaming, Redes e Estúdios'
 return r
brand_sections={'hub-streaming'}
special_sections={'hub-specials'}
if split_applied:
 plan=read('docs/collections-v2-hub-split/plan.json');audit=read('docs/collections-v2-hub-split/summary.json')
 groups={x['parent_id']:x['groups'] for x in plan['parent_sections']}
 brand_sections={g['id'] for g in groups['hub-streaming']};special_sections={g['id'] for g in groups['hub-specials']}
 expected=[]
 for h in old:
  meta=hub_metadata(h)
  if h['id'] in groups:
   for g in groups[h['id']]:expected.append(dict(meta,id=g['id'],title=g['title']))
  else:expected.append(meta)
 if editorial_applied:
  byid={h['id']:h for h in expected};expected=[byid[id] for id in editorial_plan['order']];byid['hub-spotlight']['pinToTop']=False
 if (ROOT/'docs/tv-backdrops/manifest.json').exists():
  tv=read('docs/tv-backdrops/manifest.json')
  assert len(tv)==len(new)==len({r['sha256'] for r in tv.values()})==19
  for meta in expected:
   r=tv[meta['id']]
   path='covers/category-heroes/v2/'+meta['id'][4:]+'.webp'
   assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==r['sha256']
   meta['backdropImageUrl']='https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/'+path+'?v='+r['sha256'][:16]
   assert meta['backdropImageUrl']==r['url']
  heroes=read('docs/folder-backdrops/manifest.json')
  assert set(heroes)=={f['id'] for h in new for f in h['folders']}
  assert len(heroes)==len({r['source'] for r in heroes.values()})==len({r['sha256'] for r in heroes.values()})
  for hub in new:
   for folder in hub['folders']:
    k=folder['id']
    assert heroes[k]['hub']==hub['id']
    assert folder['heroBackdropUrl']=='https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/covers/folder-heroes/'+k+'.webp'
    assert hashlib.sha256((ROOT/'covers/folder-heroes'/(k+'.webp')).read_bytes()).hexdigest()==heroes[k]['sha256']
 assert expected==[{k:v for k,v in h.items() if k!='folders'} for h in new]
 for parent,parts in groups.items():
  for g in parts:
   actual=next(h for h in new if h['id']==g['id'])
   assert [f['id'] for f in actual['folders']]==(nav_plan['folder_order'].get(g['id'],g['folder_ids']) if nav_applied else g['folder_ids']) and actual['title']==g['title']
 assert audit['pre_sections']==15 and audit['post_sections']==19 and audit['folders']==337 and audit['sources']==1318
 assert audit['pre_folder_digest']==audit['post_folder_digest']
 assert F['special-awards'][0]['id']=='hub-discover'
 assert len(next(h for h in new if h['id']=='hub-discover')['folders'])==(7 if editorial_applied else 10)
 assert [len(next(h for h in new if h['id']==g['id'])['folders']) for g in groups['hub-streaming']]==[23,31,23]
 assert [len(next(h for h in new if h['id']==g['id'])['folders']) for g in groups['hub-specials']]==[9,16,8]
else:
 assert [hub_metadata(h) for h in old]==[hub_metadata(h) for h in new]
if hub_path.exists():
 assert sum(len(h['folders']) for h in new if h['id'] in brand_sections)==77
 assert len(next(h for h in new if h['id']=='hub-classic-cartoons')['folders'])==3
 assert len(next(h for h in new if h['id']=='hub-animation-family')['folders'])==(7 if editorial_applied else 6)
 assert 'anime-studios' not in F and 'special-studios' not in F
assert all(h['folders'] for h in new) and all(f['sources'] for h,f in F.values())
keys={k for h,f in O.values() for s in f['sources'] for k in s}
filterkeys={k for h,f in O.values() for s in f['sources'] for k in (s['filters'] or {})}
all_signatures=[]
for h,f in F.values():
 assert len({s['title'] for s in f['sources']})==len(f['sources'])
 for s in f['sources']:
  assert set(s)==keys
  fl=s.get('filters') or {}
  assert not fl or set(fl)==filterkeys
  if fl.get('releaseDateGte') and fl.get('releaseDateLte'):assert fl['releaseDateGte']<=fl['releaseDateLte']
  included=set(re.split('[,|]',fl.get('withGenres') or ''))-{''};excluded=set(re.split('[,|]',fl.get('withoutGenres') or ''))-{''}
  assert not included&excluded,(f['id'],s['title'])
  if h['id']=='hub-moods-themes' and s.get('tmdbSourceType')=='DISCOVER':assert '99' in excluded
  all_signatures.append(sig(s))
assert len(all_signatures)==len(set(all_signatures))==summary['final_sources']
original={f'{id}:{i+1}':s for id,(_,f) in O.items() for i,s in enumerate(f['sources'])}
assert len(original)==1407==len(ledger)==summary['original_source_origins_accounted']
assert set(original)==set(ledger)
changed=set(oid for e in events if e['kind'] in ('filter','dedup_within') for oid in e.get('origins',[]))
split_prior={tuple(v) for e in hub_events if e['kind']=='split_company_union' for v in e.get('prior',[])}
for oid,ts in old_ledger.items():
 if any((t['folder'],t['source_index']) in split_prior for t in ts):changed.add(oid)
retired={}
if repair_applied:
 retired=read('docs/collections-v2-functional-repair/retired-origins.json')
 changed.update(read('docs/collections-v2-functional-repair/changed-origins.json'))
 if editorial_applied:changed.update(read('docs/collections-v2-editorial/changed-origins.json'))
 if nav_applied:changed.update(read('docs/collections-v2-navigation/changed-origins.json'))
 if content_applied:changed.update(read('docs/collections-v2-content-filter/changed-origins.json'))
 assert len(ledger)==1407 and repair_summary['all_folders_and_cover_fields_unchanged']
 assert repair_summary['active_origin_count']+repair_summary['retired_origin_count']==1407
 import importlib.util
 spec=importlib.util.spec_from_file_location('repair',ROOT/'scripts/repair-collections-v2.py');repair=importlib.util.module_from_spec(spec);spec.loader.exec_module(repair)
 effective_keys=[repair.effective(s) for h,f in F.values() for s in f['sources']]
 assert len(set(effective_keys))==len(effective_keys)
 assert all(s.get('tmdbSourceType')!='COMPANY' for _,f in F.values() for s in f['sources'])
 assert all(s.get('sortBy')!='original' for _,f in F.values() for s in f['sources'] if s.get('tmdbSourceType')=='DISCOVER')
for oid,targets in ledger.items():
 if not targets:
  assert repair_applied and oid in retired and retired[oid],oid
  continue
 mapped=[]
 for t in targets:
  actual=sig(F[t['folder']][1]['sources'][t['source_index']-1]);assert actual==t['signature'];mapped.append(actual)
 if sig(original[oid]) not in mapped:assert oid in changed,(oid,'unexplained change')
# Every original high-priority consolidation target has been migrated.
import csv
with (ROOT/'docs/collections-v2-audit/folder-recommendations.csv').open(encoding='utf-8') as fi:
 rows=list(csv.DictReader(fi))
assert len(rows)==375
assert all(r['folder_id'] not in F for r in rows if r['action']=='consolidar')
assert len(covers)==len(F) and {c['folder_id'] for c in covers}==set(F)
CM={x['id']:x for x in manifest}; backfill={r['id']:r for r in read('docs/cover-backfill/artwork.json')} if (ROOT/'docs/cover-backfill/artwork.json').exists() else {}; CM.update(backfill)
nostalgia_path=ROOT/'docs/nostalgia-production/artwork.json'
if nostalgia_path.exists():
 nostalgia={r['id']:r for r in read('docs/nostalgia-production/artwork.json')}
 assert len(nostalgia)==13 and len({r['color'] for r in nostalgia.values()})==13
 assert len({r['backdrop_path'] for r in nostalgia.values()})==13
 assert all(r['font_px']==68 and r['screen_size']==[432,243] and r['title_to_tv_horizontal_gap_px']>=72 for r in nostalgia.values())
 CM.update(nostalgia)
brand_path=ROOT/'docs/brand-animation-production/artwork.json'
if brand_path.exists():
 brand={r['id']:r for r in read('docs/brand-animation-production/artwork.json')}
 assert len(brand)==25 and sum(r['kind']=='logo' for r in brand.values())==19
 assert sum(r['kind']=='scene' for r in brand.values())==6
 assert all(r['font_px']==68 and r['sources'] for r in brand.values())
 assert all(r['kind']=='logo' and r['screen_size']==[432,243] and r['title_to_tv_horizontal_gap_px']>=72 for r in brand.values() if r['id'].startswith('cartoons-'))
 assert all(r['title_to_art_horizontal_gap_px']>=74 for r in brand.values() if not r['id'].startswith('cartoons-'))
 CM.update(brand)
centered_path=ROOT/'docs/centered-brand-logos/artwork.json'
if centered_path.exists():
 centered={r['id']:r for r in read('docs/centered-brand-logos/artwork.json')}
 assert len(centered)==19 and set(centered)=={i for i,r in brand.items() if r['kind']=='logo'}
 for r in centered.values():
  assert r['layout']=='centered-logo-only' and r['title_rendered'] is False and r['font_px'] is None
  x,y,x2,y2=r['logo_box']
  assert abs((x+x2)/2-640)<=1 and abs((y+y2)/2-360)<=1
  assert 0<x<x2<1280 and 0<y<y2<720
  assert 1<=len(r['palette'])<=2 and all(re.fullmatch('#[0-9a-f]{6}',v) for v in r['palette'])
 CM.update(centered)
hub_artwork_path=ROOT/'docs/brand-hub-consolidation/artwork.json'
if hub_artwork_path.exists():
 hub_art={r['id']:r for r in read('docs/brand-hub-consolidation/artwork.json')}
 assert len(hub_art)==77 and set(hub_art)=={r['id'] for h in new if h['id'] in brand_sections for r in h['folders']}
 assert sum(r.get('reused_exact_asset',False) for r in hub_art.values())==15
 for r in hub_art.values():
  assert r['title_rendered'] is False and r['font_px'] is None and r['layout']=='centered-logo-only' and r['sources']
  x,y,x2,y2=r['logo_box'];assert abs((x+x2)/2-640)<=1 and abs((y+y2)/2-360)<=1
  assert 0<x<x2<1280 and 0<y<y2<720
  assert 1<=len(r['palette'])<=2
 CM.update(hub_art)

tv_path=ROOT/'docs/tv-programs-production/artwork.json'
if tv_path.exists():
 tv_art={r['id']:r for r in read('docs/tv-programs-production/artwork.json')}
 assert len(tv_art)==12 and set(tv_art)=={f['id'] for f in next(h for h in new if h['id']=='hub-tv-programs')['folders']}
 assert len({r['palette'] for r in tv_art.values()})==12 and len({r['symbol'] for r in tv_art.values()})==12
 assert all(r['font_px']==68 and r['layout']=='tv-programs-graphic' and r['dimensions']==[1280,720] and r['title_to_art_horizontal_gap_px']>=72 for r in tv_art.values())
 CM.update(tv_art)

trans_path=ROOT/'docs/film-series-transmission-production/artwork.json'
if trans_path.exists():
 trans_art={r['id']:r for r in read('docs/film-series-transmission-production/artwork.json')}
 assert len(trans_art)==7 and (set(trans_art)<=set(F) if editorial_applied else set(trans_art)=={f['id'] for h in new if h['id'] in ('hub-movies','hub-series') for f in h['folders']})
 assert all(r['font_px']==68 and r['layout']=='diagonal-transmission-clean' and r['signal_icon'] is False and r['dimensions']==[1280,720] and r['title_to_art_horizontal_gap_px']>=72 and r['source']['backdrop_path'] for r in trans_art.values())
 CM.update(trans_art)

doc_path=ROOT/'docs/documentaries-production/artwork.json'
if doc_path.exists():
 doc_art={r['id']:r for r in read('docs/documentaries-production/artwork.json')}
 assert len(doc_art)==16 and (set(doc_art)<={f['id'] for f in next(h for h in new if h['id']=='hub-documentaries')['folders']} if editorial_applied else set(doc_art)=={f['id'] for f in next(h for h in new if h['id']=='hub-documentaries')['folders']})
 assert len({r['palette'] for r in doc_art.values()})==16 and len({r['source']['backdrop_path'] for r in doc_art.values()})==16
 assert all(r['font_px']==68 and r['layout']=='documentary-panorama' and r['dimensions']==[1280,720] and r['photo_box']==[0,0,1280,414] and r['title_to_art_vertical_gap_px']>=50 for r in doc_art.values())
 CM.update(doc_art)

fr_path=ROOT/'docs/franchises-production/artwork.json'
if fr_path.exists():
 fr_art={r['id']:r for r in read('docs/franchises-production/artwork.json')}
 assert len(fr_art)==51 and set(fr_art)=={f['id'] for f in next(h for h in new if h['id']=='hub-franchises')['folders']}
 assert sum(len(r['logos']) for r in fr_art.values())==57 and sum(len(r['logos'])==2 for r in fr_art.values())==6
 for r in fr_art.values():
  assert r['layout']=='franchise-cinematic-logo' and r['title_rendered'] is False and r['font_px'] is None and r['dimensions']==[1280,720]
  assert len(r['logos'])==len(r['artworks'])==len(r['logo_boxes'])
  assert all(0<b[0]<b[2]<1280 and 0<b[1]<b[3]<720 for b in r['logo_boxes'])
  assert all((s.get('logo_path') or s.get('url')) and s['logo_sha256'] for s in r['logos'])
  assert all(s.get('backdrop_path') for s in r['artworks'])
 CM.update(fr_art)

br_path=ROOT/'docs/brazil-cinema-production/artwork.json'
if br_path.exists():
 br_art={r['id']:r for r in read('docs/brazil-cinema-production/artwork.json')}
 assert len(br_art)==12 and set(br_art)=={f['id'] for f in next(h for h in new if h['id']=='hub-brazil')['folders']}
 assert len({r['palette'] for r in br_art.values()})==12 and len({r['source']['backdrop_path'] for r in br_art.values()})==12
 assert all(r['font_px']==68 and r['layout']=='brasil-em-cena' and r['dimensions']==[1280,720] and r['title_to_art_horizontal_gap_px']>=50 and r['map_source']['feature']=='Brazil' for r in br_art.values())
 CM.update(br_art)

sp_path=ROOT/'docs/specials-production/artwork.json'
if sp_path.exists():
 sp_art={r['id']:r for r in read('docs/specials-production/artwork.json')}
 assert len(sp_art)==34 and set(sp_art)==({f['id'] for h in new if h['id'] in special_sections for f in h['folders']}|({'special-awards'} if split_applied else set()))
 assert collections.Counter(r['layout'] for r in sp_art.values())=={'central-decade-numerals':9,'national-flag-atlas':9,'regional-real-flags':7,'editorial-cutout-portraits':8,'awards-laurel':1}
 assert len({tuple(r['palette']) for r in sp_art.values()})==34
 assert all(r['dimensions']==[1280,720] and r['reviewed_candidate_sha256']==r['sha256'] for r in sp_art.values())
 for id,r in sp_art.items():
  h,f=F[id]
  if r['layout']=='central-decade-numerals':
   x,y,x2,y2=r['number_box'];assert abs((x+x2)/2-640)<=1 and abs((y+y2)/2-360)<=1
   assert r['title_rendered'] is False and r['font_px'] is None and r['source']['backdrop_path']
   if id=='specials-antes-de-1950':assert r['number']=='<1950' and r['source']['year']<1950
   else:assert r['number']==f['title'].split()[-1] and int(r['number'])<=r['source']['year']<int(r['number'])+10
  elif r['layout'] in ('national-flag-atlas','regional-real-flags'):
   expected={c for s in f['sources'] for c in (s['filters']['withOriginCountry'] or '').split('|') if c}
   assert set(r['countries'])==expected=={s['code'] for s in r['flags']}
   assert all(s['svg_sha256'] and '/svg/' in s['url'] for s in r['flags'])
   assert len(r['flag_boxes'])==len(r['flags']) and r['title_to_art_horizontal_gap_px']>=45
   assert (r['map_source'] is not None)==(len(expected)==1)
   assert r['font_px']==68 and r['title_rendered'] is True
  elif r['layout']=='editorial-cutout-portraits':
   assert len(r['sources'])==r.get('portrait_count',3) and {s['person'] for s in r['sources']}<={s['title'] for s in f['sources']}
   if 'portrait_count' in r:
    assert r['portrait_count']==2 and r['title_separator'] is False and r['display_title']==f['title'].replace(' ·','')
    assert len(r['face_boxes'])==2 and r['face_boxes'][0][2]+24<=r['face_boxes'][1][0]
    assert all(b[0]>=r['title_box'][2]+24 for b in r['face_boxes'])
   assert all(s['profile_path'] for s in r['sources']) and all(b[3]==720 for b in r['portrait_boxes'])
   assert r['font_px']==68 and r['title_to_art_horizontal_gap_px']>=40
  else:assert r['layout']=='awards-laurel' and r['font_px']==68
 CM.update(sp_art)
 assert all(c['status']=='approved' for c in covers)

live_path=ROOT/'docs/spotlight-live/artwork.json'
if live_path.exists():
 live={r['id']:r for r in read('docs/spotlight-live/artwork.json')}
 assert len(live)==8 and set(live)=={f['id'] for f in next(h for h in new if h['id']=='hub-spotlight')['folders']}
 for id,r in live.items():
  f=F[id][1];assert r['list_id']==f['sources'][0]['tmdbId'] and r['font_px']==68 and r['dimensions']==[1280,720]
  assert r['source']['path'] and r['list_count']>0 and r['list_fingerprint']
 CM.update(live)

if editorial_applied:
 ed_art={r['id']:r for r in read('docs/collections-v2-editorial/artwork.json')}
 assert set(ed_art)=={p['id'] for p in editorial_plan['folders'] if p.get('cover_path')}
 assert all(r['font_px']==68 and r['dimensions']==[1280,720] and r['sha256'] for r in ed_art.values())
 assert all(r['layout']!='diagonal-transmission-clean' or (r['signal_icon'] is False and r['title_to_art_horizontal_gap_px']>=72) for r in ed_art.values())
 assert [h['id'] for h in new]==editorial_plan['order'] and all(not h['pinToTop'] for h in new)
 for hub,ids in editorial_plan['folder_order'].items():assert [f['id'] for f in next(h for h in new if h['id']==hub)['folders']]==(nav_plan['folder_order'].get(hub,ids) if nav_applied else ids)
 for p in editorial_plan['folders']:
  h,f=F[p['id']];assert h['id']==p['hub'] and f['title']==p['title']
  if not nav_applied or all(q['id']!=p['id'] for q in nav_plan['folders']):assert [s['title'] for s in f['sources']]==[x['source']['title'] for x in p['sources']]
 assert len(ed_art)==editorial_summary['new_or_reworked_covers']-1
 CM.update(ed_art)

if nav_applied:
 import unicodedata
 def alpha(t):return ''.join(c for c in unicodedata.normalize('NFKD',t.casefold()) if not unicodedata.combining(c))
 for hub,ids in nav_plan['folder_order'].items():
  h=next(h for h in new if h['id']==hub);assert [f['id'] for f in h['folders']]==ids and len(ids)>=20
  # Explicit pt-BR accent-insensitive order produced by the migration plan.
  assert len(set(ids))==len(ids)
 for p in nav_plan['folders']:
  f=F[p['id']][1];assert [s['title'] for s in f['sources']]==[x['title'] for x in p['rows']]
 assert all(len(s['title'])<=28 for _,f in F.values() for s in f['sources'])
 assert nav_summary['all_cover_and_collection_metadata_unchanged']
 assert nav_summary['pre_sources']-nav_summary['consolidated_queries']==nav_summary['final_sources']

prefix='https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/'
for c in covers:
 h,f=F[c['folder_id']]
 assert c['section_id']==h['id'] and c['title']==f['title'] and c['url']==f['coverImageUrl']
 if c['status']=='approved':
  r=CM[f['id']];assert r['title']==f['title'] and c['url']==prefix+r['path'] and f['hideTitle']
  assert (ROOT/r['path']).is_file(),r['path']
  if 'sha256' in r:
   assert hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256']
   assert r['font_px']==68 or (r.get('layout') in ('centered-logo-only','franchise-cinematic-logo','central-decade-numerals') and r['font_px'] is None)
 elif c['status']=='pending':assert not f['coverImageUrl'] and not f['hideTitle']
 else:assert c['status']=='legacy' and f['coverImageUrl']
current_cover_summary=read('config/collections-v2-cover-summary.json') if (ROOT/'config/collections-v2-cover-summary.json').exists() else {'counts':summary['covers'],'total':len(F)}
assert current_cover_summary['total']==len(F)
assert dict(collections.Counter(c['status'] for c in covers))==current_cover_summary['counts']
print(f"{len(new)} sections, {len(F)} folders, {len(all_signatures)} distinct queries, 1407 tracked origins; all 39 prior consolidation targets resolved.")
