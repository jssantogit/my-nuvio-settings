import json, itertools, collections, re, csv, sys
# Uso: python scripts/audit-collections-v2.py config/collections-v2.json docs/collections-v2-audit
from pathlib import Path
d=json.load(open(sys.argv[1])); F={f['id']:(h,f) for h in d for f in h['folders']}
def canonical(v):
 if isinstance(v,str) and re.fullmatch(r'[\w-]+(?:[,|][\w-]+)+',v) and not (',' in v and '|' in v):
  sep=',' if ',' in v else '|'; return sep.join(sorted(v.split(sep)))
 return v
def signature(s,mode):
 a={k:canonical(v) for k,v in s.items() if k not in ('title','filters') and v is not None}
 # genre is descriptive on explicit ID sources; retain when it could select a catalogue.
 if s.get('tmdbId') is not None or s.get('traktListId') is not None:a.pop('genre',None)
 if mode!='exact':a.pop('sortBy',None);a.pop('sortHow',None)
 if mode=='core':
  omit={'voteCountGte','voteAverageGte','voteAverageLte','releaseDateGte','releaseDateLte'}
 else:omit=set()
 a['filters']={k:canonical(v) for k,v in (s.get('filters') or {}).items() if v is not None and k not in omit}
 return json.dumps(a,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def tags(f,mode):return {signature(s,mode) for s in f['sources']}
T={mode:{id:tags(f,mode) for id,(h,f) in F.items()} for mode in ('exact','predicate','core')}
def fmt(id):h,f=F[id];return h['title']+' / '+f['title']
out=Path(sys.argv[2] if len(sys.argv)>2 else 'docs/collections-v2-audit');out.mkdir(parents=True,exist_ok=True)
summary={}; pairs=[]
for mode,t in T.items():
 inv=collections.defaultdict(list)
 for id,ks in t.items():
  for k in ks:inv[k].append(id)
 comb=collections.Counter()
 for k,ids in inv.items():
  for a,b in itertools.combinations(sorted(ids),2):comb[a,b]+=1
 full=[(a,b,n) for (a,b),n in comb.items() if n==len(t[a])==len(t[b])]
 subset=[(a,b,n) for (a,b),n in comb.items() if n==min(len(t[a]),len(t[b])) and n>=2]
 multi=[(a,b,n) for (a,b),n in comb.items() if n>=2]
 cross=[(a,b,n) for (a,b),n in comb.items() if F[a][0]['id']!=F[b][0]['id']]
 summary[mode]={'distinct':len(inv),'repeated_signatures':sum(len(ids)>1 for ids in inv.values()),'pairs':len(comb),'cross':len(cross),'full':len(full),'subset2':len(subset),'multi':len(multi),'duplicate_folder_sources':sum(len(f['sources'])-len(t[id]) for id,(h,f) in F.items())}
 print('\n',mode,summary[mode]);print('full:',[(fmt(a),fmt(b),n) for a,b,n in full]);print('subset >=2:',[(fmt(a),fmt(b),n) for a,b,n in subset][:70])
 for (a,b),n in comb.items():
  if mode=='core' and n>=1 or mode!='core':
   pairs.append([mode,a,fmt(a),b,fmt(b),n,len(t[a]),len(t[b]),round(n/min(len(t[a]),len(t[b])),3),round(n/len(t[a]|t[b]),3)])
with (out/'query-overlap.csv').open('w',encoding='utf-8',newline='') as f:
 w=csv.writer(f);w.writerow(['mode','id_a','folder_a','id_b','folder_b','shared','queries_a','queries_b','containment','jaccard']);w.writerows(sorted(pairs,key=lambda r:(r[0],-r[5],-r[8],r[1],r[3])))
(out/'metrics.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
with (out/'folder-inventory.csv').open('w',encoding='utf-8',newline='') as f:
 w=csv.writer(f);w.writerow(['section_id','section','folder_id','folder','sources','unique_exact','unique_predicate','unique_core'])
 for id,(h,folder) in F.items():w.writerow([h['id'],h['title'],id,folder['title'],len(folder['sources']),*[len(T[mode][id]) for mode in T]])
