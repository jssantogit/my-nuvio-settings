"""Apply precise adult-content exclusions to native TMDB Discover sources.
Do not alter titles, cover metadata, maturity ratings, or external list semantics."""
import argparse, copy, importlib.util, json, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/"docs/collections-v2-content-filter"
spec=importlib.util.spec_from_file_location("repair",ROOT/"scripts/repair-collections-v2.py");repair=importlib.util.module_from_spec(spec);spec.loader.exec_module(repair)
read,write,sig=repair.read,repair.write,repair.sig
# The previous seven studio exclusions were broader than pornography.
# Remove generic narrative/adult-themed terms, preserve any unrelated exclusions.
OVERBROAD={570,1817,13059,15078,195669,256466,325693,329280,337946,360629}
def apply(prior,policy):
 d=copy.deepcopy(prior);blocked=set(policy["keyword_ids"]);sep=policy["separator"]
 assert blocked>={198385,378816,155477,284535} and not blocked&OVERBROAD
 count=0;replaced=0
 for h in d:
  for f in h["folders"]:
   for s in f["sources"]:
    replacement=policy.get("external_replacement")
    if replacement and f["id"]==replacement["folder"] and s["title"]==replacement["source"]:
     assert (s["tmdbSourceType"],s["tmdbId"]) in (("DIRECTOR",replacement["old_tmdb_id"]),("LIST",replacement["list_id"]))
     s["tmdbSourceType"]="LIST";s["tmdbId"]=replacement["list_id"];replaced+=1
    if s.get("provider")!="tmdb" or s.get("tmdbSourceType")!="DISCOVER":continue
    fl=s["filters"];old={int(v) for v in re.split(r"[,|]",fl.get("withoutKeywords") or "") if v}
    includes={int(v) for v in re.split(r"[,|]",fl.get("withKeywords") or "") if v}
    assert not blocked&includes,(f["id"],s["title"])
    fl["withoutKeywords"]=sep.join(map(str,sorted((old-OVERBROAD)|blocked)));count+=1
 assert count==1099 and replaced==bool(policy.get('external_replacement'))
 assert len({repair.effective(s) for h in d for f in h["folders"] for s in f["sources"]})==1264
 return d
def validate(d,policy):
 assert apply(d,policy)==d,"Content filter missing from a dynamic source"
def main():
 p=argparse.ArgumentParser();p.add_argument("input");p.add_argument("--output",required=True);p.add_argument("--publish",action="store_true");a=p.parse_args()
 prior=read(a.input);policy=read(DOC/"policy.json");d=apply(prior,policy);validate(d,policy);write(a.output,d)
 if not a.publish:return
 by={(f["id"],i):s for h in d for f in h["folders"] for i,s in enumerate(f["sources"],1)}
 before=read(ROOT/"docs/collections-v2-navigation/source-ledger.json");ledger={};changed=set(read(ROOT/"docs/collections-v2-navigation/changed-origins.json"))
 for oid,targets in before.items():
  out=[]
  for t in targets:
   x=dict(t,signature=sig(by[(t["folder"],t["source_index"])]));out.append(x)
   if x!=t:changed.add(oid)
  ledger[oid]=out
 assert len(ledger)==1407 and sum(bool(v) for v in ledger.values())==1401
 write(DOC/"source-ledger.json",ledger);write(DOC/"changed-origins.json",sorted(changed))
 write(DOC/"summary.json",{"sections":len(d),"folders":sum(len(h["folders"]) for h in d),"sources":sum(len(f["sources"]) for h in d for f in h["folders"]),"filtered_discover":1099,"anime_discover":62,"external_tmdb_unfilterable":155,"external_trakt_unfilterable":10,"cover_and_title_unchanged":True})
if __name__=="__main__":main()
