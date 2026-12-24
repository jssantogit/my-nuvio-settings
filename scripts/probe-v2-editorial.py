"""Read-only discovery of explicit metadata tags; no guessed keyword IDs."""
import importlib.util,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"])
out={}
for q,kind in [("directorial debut","movie"),("director debut","movie"),("feature film debut","movie"),("hidden gem","movie"),("underrated","movie"),("miniseries","tv"),("limited series","tv"),("independent film","movie"),("cult film","movie"),("low budget","movie"),("microbudget","movie"),("art house","movie"),("arthouse","movie"),("experimental film","movie"),("obscure","movie"),("first feature","movie"),("debut film","movie"),("independent cinema","movie"),("film noir","movie")]:
 candidates=api.get("search/keyword",query=q).get("results",[])[:8]
 rows=[]
 for k in candidates:
  r=api.get("discover/"+kind,with_keywords=k["id"],include_adult="false",sort_by="vote_average.desc",**{"vote_count.gte":10})
  rows.append(dict(k,total=r.get("total_results"),sample=[{"id":x["id"],"title":x.get("title") or x.get("name"),"votes":x.get("vote_count"),"genres":x.get("genre_ids")} for x in r.get("results",[])[:10]]))
 out[q]=rows
for id in [8660201,8658982,8658958,8658983,8687275]:
 r=api.get("list/"+str(id));out[str(id)]={"name":r.get("name"),"description":r.get("description"),"count":r.get("item_count"),"sample":[x.get("title") or x.get("name") for x in r.get("items",[])[:10]]}
path=ROOT/"docs/collections-v2-editorial/keyword-probes.json";path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
