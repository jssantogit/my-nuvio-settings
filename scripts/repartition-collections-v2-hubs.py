"""Deterministically repartition the two approved large hubs, without changing folders."""
import argparse, collections, copy, hashlib, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PLAN=ROOT/"docs/collections-v2-hub-split/plan.json"
def read(p):return json.loads(Path(p).read_text(encoding="utf-8"))
def write(p,d):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def flatten(d):
 folders={f["id"]:f for h in d for f in h["folders"]}
 assert len(folders)==sum(len(h["folders"]) for h in d)
 return folders
def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
def partition(d,plan):
 old=flatten(d);assert len(d)==15 and len(old)==337
 d=copy.deepcopy(d);parents={h["id"]:h for h in d};groups={p["parent_id"]:p["groups"] for p in plan["parent_sections"]}
 for move in plan["moves"]:
  src=parents[move["from"]];dst=parents[move["to"]]
  f=next(f for f in src["folders"] if f["id"]==move["folder_id"]);src["folders"].remove(f);dst["folders"].append(f)
 result=[]
 for h in d:
  if h["id"] not in groups:result.append(h);continue
  by_id={f["id"]:f for f in h["folders"]};assigned=[i for g in groups[h["id"]] for i in g["folder_ids"]]
  assert len(assigned)==len(set(assigned)) and set(assigned)==set(by_id)
  for group in groups[h["id"]]:
   child=copy.deepcopy(h);child.update(id=group["id"],title=group["title"],folders=[by_id[i] for i in group["folder_ids"]]);result.append(child)
 assert len(result)==19 and len({h["id"] for h in result})==19
 assert flatten(result)==old
 assert all(h["folders"] for h in result)
 return result
def main():
 p=argparse.ArgumentParser();p.add_argument("input");p.add_argument("--output",required=True);p.add_argument("--status");p.add_argument("--summary");p.add_argument("--audit-dir");a=p.parse_args()
 prior=read(a.input);plan=read(PLAN);result=partition(prior,plan);write(a.output,result)
 old=flatten(prior);new=flatten(result)
 old_sec={f["id"]:h["id"] for h in prior for f in h["folders"]};new_sec={f["id"]:h["id"] for h in result for f in h["folders"]}
 if a.status:
  status=read(a.status);by={r["folder_id"]:r for r in status};assert set(by)==set(old)
  after=[dict(by[f["id"]],section_id=h["id"]) for h in result for f in h["folders"]]
  assert all(dict(r,section_id=by[r["folder_id"]]["section_id"])==by[r["folder_id"]] for r in after)
  write(a.status,after)
  if a.summary:
   summary={"total":len(after),"counts":dict(collections.Counter(r["status"] for r in after)),"sections":[{"id":h["id"],"title":h["title"],"counts":dict(collections.Counter(r["status"] for r in after if r["section_id"]==h["id"]))} for h in result]}
   assert summary["counts"]=={"approved":337};write(a.summary,summary)
 if a.audit_dir:
  path=Path(a.audit_dir)
  audit={"pre_sections":len(prior),"post_sections":len(result),"folders":len(new),"sources":sum(len(f["sources"]) for f in new.values()),"pre_folder_digest":digest(old),"post_folder_digest":digest(new),"original_queries_untouched":True,"cover_urls_untouched":True,"sections":[{"id":h["id"],"title":h["title"],"folders":len(h["folders"]),"sources":sum(len(f["sources"]) for f in h["folders"])} for h in result]}
  assert audit["pre_folder_digest"]==audit["post_folder_digest"] and audit["sources"]==1318
  write(path/"summary.json",audit)
  write(path/"moves.json",[{"folder_id":i,"from":old_sec[i],"to":new_sec[i]} for i in old if old_sec[i]!=new_sec[i]])
  print(json.dumps(audit,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
