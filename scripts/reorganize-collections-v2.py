"""Reproduce the user-approved post-smoke editorial migration, with full lineage."""
import argparse, collections, copy, datetime, importlib.util, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/"docs/collections-v2-editorial"
PLAN=DOC/"plan.json"
PREFIX="https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/"
spec=importlib.util.spec_from_file_location("repair",ROOT/"scripts/repair-collections-v2.py")
repair=importlib.util.module_from_spec(spec);spec.loader.exec_module(repair)
read,write,sig=repair.read,repair.write,repair.sig
def apply(prior,plan):
 d=copy.deepcopy(prior);H={h["id"]:h for h in d};F={f["id"]:(h["id"],f) for h in d for f in h["folders"]}
 old={f'{f["id"]}:{i+1}':s for _,f in F.values() for i,s in enumerate(f["sources"])}
 assert (len(H),len(F),len(old))==(19,337,1328)
 affected=set(plan["replaced_folders"])
 assert {k:v for k,v in old.items() if k.rsplit(":",1)[0] in affected}==plan["prior_sources"]
 final={id:(h,f) for id,(h,f) in F.items() if id not in affected}
 origins={k:[k.rsplit(":",1)[0],s["title"]] for k,s in old.items() if k.rsplit(":",1)[0] not in affected}
 added=[]
 for p in plan["folders"]:
  id,hub=p["id"],p["hub"];assert id not in final
  oldhub,base=F[p["base_id"]];f=copy.deepcopy(base);f.update(id=id,title=p["title"],sources=[])
  if oldhub!=hub:
   f["heroBackdropUrl"]=H[hub]["folders"][0]["heroBackdropUrl"]
  if p.get("cover_path"):f.update(coverImageUrl=PREFIX+p["cover_path"],hideTitle=True,tileShape="LANDSCAPE")
  for s in p["sources"]:
   row=copy.deepcopy(s["source"]);f["sources"].append(row)
   target=[id,row["title"]]
   if s.get("from"):
    k=s["from"];assert k not in origins and k in old, k;origins[k]=target
   else:added.append(target)
  assert f["sources"] and len({s["title"] for s in f["sources"]})==len(f["sources"]),id
  final[id]=(hub,f)
 for k,target in plan["redirects"].items():
  assert k not in origins and k in old and target["reason"],k
  origins[k]=[target["folder"],target["title"]]
 assert set(origins)==set(old)
 for h in d:
  hub=h["id"]
  if hub=="hub-spotlight":h["pinToTop"]=False
  expected=plan["folder_order"].get(hub,[f["id"] for f in h["folders"]])
  assert set(expected)=={id for id,(hid,f) in final.items() if hid==hub},hub
  h["folders"]=[final[id][1] for id in expected]
 d=[H[id] for id in plan["order"]]
 repair.windows(d,plan,datetime.date.fromisoformat(plan["as_of"]))
 lookup={(f["id"],s["title"]):{"folder":f["id"],"source_index":i,"signature":sig(s)} for h in d for f in h["folders"] for i,s in enumerate(f["sources"],1)}
 all_sources=[s for h in d for f in h["folders"] for s in f["sources"]]
 assert len(lookup)==len(all_sources)==len({repair.effective(s) for s in all_sources})==len({sig(s) for s in all_sources})
 mapping={k:[lookup[tuple(t)]] for k,t in origins.items()}
 return d,mapping,[lookup[tuple(t)] for t in added]
def main():
 a=argparse.ArgumentParser();a.add_argument("input");a.add_argument("--output",required=True);a.add_argument("--publish",action="store_true");p=a.parse_args()
 prior=read(p.input);plan=read(PLAN);d,mapping,added=apply(prior,plan);write(p.output,d)
 if not p.publish:return
 before=read(ROOT/"docs/collections-v2-functional-repair/source-ledger.json")
 ledger={};changed=set(read(ROOT/"docs/collections-v2-functional-repair/changed-origins.json"))
 for oid,ts in before.items():
  targets={}
  for t in ts:
   key=f'{t["folder"]}:{t["source_index"]}'
   for x in mapping[key]:
    targets[(x["folder"],x["source_index"])]=x
    if x!=t:changed.add(oid)
  ledger[oid]=list(targets.values())
 assert len(ledger)==1407 and sum(bool(x) for x in ledger.values())==1401
 covers=[{"section_id":h["id"],"folder_id":f["id"],"title":f["title"],"status":"approved","url":f["coverImageUrl"]} for h in d for f in h["folders"]]
 total=sum(len(f["sources"]) for h in d for f in h["folders"])
 summary={"pre_folders":337,"pre_sources":1328,"final_folders":len(covers),"final_sources":total,"sections":len(d),"original_source_origins_accounted":1407,"active_origin_count":1401,"retired_origin_count":6,"redirected_queries":len(plan["redirects"]),"added_queries":len(added),"window_rules":len(plan["window_rules"]),"effective_duplicate_queries":0,"new_or_reworked_covers":sum(bool(x.get("style")) for x in plan["folders"]),"section_counts":[{"id":h["id"],"title":h["title"],"folders":len(h["folders"])} for h in d]}
 write(DOC/"summary.json",summary);write(DOC/"source-ledger.json",ledger);write(DOC/"prior-source-map.json",mapping);write(DOC/"changed-origins.json",sorted(changed));write(DOC/"added-sources.json",added)
 write(ROOT/"config/collections-v2-cover-status.json",covers)
 write(ROOT/"config/collections-v2-cover-summary.json",{"total":len(covers),"counts":{"approved":len(covers)},"sections":[{"id":h["id"],"title":h["title"],"counts":{"approved":len(h["folders"])}} for h in d]})
 print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
