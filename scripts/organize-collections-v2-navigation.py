"""Consolidate redundant inner catalog tabs and sort extensive collections.
No cover, folder ID, collection ID, hero field or showAllTab setting is changed."""
import argparse,collections,copy,datetime,importlib.util,json,unicodedata
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/"docs/collections-v2-navigation";PLAN=DOC/"plan.json"
spec=importlib.util.spec_from_file_location("repair",ROOT/"scripts/repair-collections-v2.py");repair=importlib.util.module_from_spec(spec);spec.loader.exec_module(repair)
read,write,sig=repair.read,repair.write,repair.sig
def apply(prior,plan):
 d=copy.deepcopy(prior);H={h["id"]:h for h in d};F={f["id"]:f for h in d for f in h["folders"]}
 old={f'{f["id"]}:{i}':s for f in F.values() for i,s in enumerate(f["sources"],1)}
 b=plan["baseline"];assert (len(d),len(F),len(old))==(b["sections"],b["folders"],b["sources"])
 changed={f["id"]:f for f in plan["folders"]}
 retained={};removed=set(plan["trims"])
 for fid,f in F.items():
  original=copy.deepcopy(f["sources"]);p=changed.get(fid)
  if p:
   assert [s["title"] for s in original]==p["expected"],fid
   rows=p["rows"]
  else:rows=[{"from":i,"title":s["title"]} for i,s in enumerate(original,1)]
  new=[]
  for r in rows:
   k=f"{fid}:{r['from']}";assert k not in retained and k not in removed
   s=copy.deepcopy(original[r["from"]-1]);s["title"]=r["title"]
   if r.get("filters"):s["filters"].update(r["filters"])
   new.append(s);retained[k]=(fid,s["title"])
  assert new and len({s["title"] for s in new})==len(new),fid
  f["sources"]=new
 assert set(retained)|removed==set(old) and not set(retained)&removed
 for h in d:
  ordered=plan["folder_order"].get(h["id"])
  if ordered:
   assert set(ordered)=={f["id"] for f in h["folders"]}
   h["folders"]=[F[id] for id in ordered]
 repair.windows(d,plan,datetime.date.fromisoformat(plan["as_of"]))
 lookup={(f["id"],s["title"]):{"folder":f["id"],"source_index":i,"signature":sig(s)} for h in d for f in h["folders"] for i,s in enumerate(f["sources"],1)}
 mv={k:[lookup[v]] for k,v in retained.items()}
 for k,r in plan["trims"].items():
  assert r["reason"] and r["to"] and all(t in retained for t in r["to"]),k
  mv[k]=[lookup[retained[t]] for t in r["to"]]
 all_sources=[s for h in d for f in h["folders"] for s in f["sources"]]
 assert len(lookup)==len(all_sources)==len({repair.effective(s) for s in all_sources})==len({sig(s) for s in all_sources})
 # Mutable fields limited to title, order and the explicitly reviewed filter edits.
 origmeta={f["id"]:{k:v for k,v in f.items() if k!="sources"} for h in prior for f in h["folders"]}
 aftermeta={f["id"]:{k:v for k,v in f.items() if k!="sources"} for h in d for f in h["folders"]}
 assert origmeta==aftermeta
 assert [{k:v for k,v in h.items() if k!="folders"} for h in prior]==[{k:v for k,v in h.items() if k!="folders"} for h in d]
 return d,mv
def main():
 a=argparse.ArgumentParser();a.add_argument("input");a.add_argument("--output",required=True);a.add_argument("--publish",action="store_true");p=a.parse_args()
 prior=read(p.input);plan=read(PLAN);d,mapping=apply(prior,plan);write(p.output,d)
 if not p.publish:return
 before=read(ROOT/"docs/collections-v2-editorial/source-ledger.json");ledger={};changed=set(read(ROOT/"docs/collections-v2-editorial/changed-origins.json"))
 for oid,targets in before.items():
  mapped={}
  for t in targets:
   key=f'{t["folder"]}:{t["source_index"]}'
   for x in mapping[key]:
    mapped[(x["folder"],x["source_index"])]=x
    if x!=t:changed.add(oid)
  ledger[oid]=list(mapped.values())
 assert len(ledger)==1407 and sum(bool(v) for v in ledger.values())==1401
 old_labels={f'{f["id"]}:{i}':s["title"] for h in prior for f in h["folders"] for i,s in enumerate(f["sources"],1)}
 final_sources=sum(len(f["sources"]) for h in d for f in h["folders"])
 renamed=sum(r["title"]!=old_labels[f'{f["id"]}:{r["from"]}'] for f in plan["folders"] for r in f["rows"])
 summary={"sections":len(d),"final_folders":sum(len(h["folders"]) for h in d),"pre_sources":len(old_labels),"final_sources":final_sources,"consolidated_queries":len(plan["trims"]),"clarified_labels":renamed,"changed_folders":len(plan["folders"]),"broadened_queries":sum(bool(r.get("filters")) for f in plan["folders"] for r in f["rows"]),"alphabetical_hubs":plan["alphabetical_hubs"],"window_rules":len(plan["window_rules"]),"all_cover_and_collection_metadata_unchanged":True,"original_source_origins_accounted":1407,"active_origin_count":1401,"retired_origin_count":6}
 write(DOC/"summary.json",summary);write(DOC/"source-ledger.json",ledger);write(DOC/"prior-source-map.json",mapping);write(DOC/"changed-origins.json",sorted(changed));print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
