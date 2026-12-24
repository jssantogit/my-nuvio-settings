"""Verify a safe like-for-like alternative before replacing the external credit source."""
import importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/"docs/collections-v2-content-filter"
spec=importlib.util.spec_from_file_location("audit",ROOT/"scripts/audit-v2-content-filter.py");a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
def get(path,q={}):return a.get(path,q)
def write(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
raw=get("person/138/combined_credits",{"language":"pt-BR"})["crew"]
works={i["id"]:i for i in raw if i.get("media_type")=="movie" and i.get("job","").lower()=="director"}
assert all("adult" in i for i in works.values())
safe={id for id,i in works.items() if i["adult"] is False}
list_id=8659082;body=get(f"list/{list_id}",{"language":"pt-BR","page":1});items=body.get("items",[])
for page in range(2,(body.get("total_pages") or 1)+1):items+=get(f"list/{list_id}",{"language":"pt-BR","page":page}).get("items",[])
assert all(i.get("adult") is False and i.get("media_type","movie")=="movie" for i in items)
assert {i["id"] for i in items}==safe and len(items)==len(safe)
policy=json.loads((DOC/"policy.json").read_text())
# Check precise keyword exclusions for each retained work as well.
blocked=set(policy["keyword_ids"])
for item in items:
 ks=get(f"movie/{item['id']}/keywords").get("keywords",[])
 assert not blocked&{k["id"] for k in ks},"Targeted keyword match in replacement list"
policy["external_replacement"]={"folder":"special-directors","source":"Quentin Tarantino","old_tmdb_id":138,"list_id":list_id,"verified_safe_credits":len(safe)}
write(DOC/"policy.json",policy)
write(DOC/"external-repair.json",{"source":"Quentin Tarantino","old_type":"DIRECTOR","new_type":"LIST","list_id":list_id,"original_count":len(works),"safe_credits_retained":len(safe),"flagged_excluded":len(works)-len(safe),"keyword_matches":0,"adult_flagged_after":0,"unrelated_works_added":0,"safe_works_lost":0,"current_other_sources_unchanged":True})
print("Verified complete safe filmography:",len(safe),"credits; removed flag count:",len(works)-len(safe))
