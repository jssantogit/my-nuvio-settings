"""Build a fresh distribution candidate from V2 on the currently authorized branch."""
import datetime, json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
today=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date().isoformat()
out=ROOT/"exports/collections-v2.json";out.parent.mkdir(exist_ok=True)
subprocess.run([sys.executable,str(ROOT/"scripts/refresh-collections-v2-windows.py"),str(ROOT/"config/collections-v2.json"),"--date",today,"--output",str(out)],check=True)
d=json.loads(out.read_text());live=json.loads((ROOT/"docs/spotlight-live/artwork.json").read_text())
by={r["id"]:r for r in live}
# The underlying path stays live; a content hash query token forces a fresh cache
# if the person later imports this export, not a claim about automatic account sync.
for h in d:
 for f in h["folders"]:
  if f["id"] in by:f["coverImageUrl"]=f["coverImageUrl"]+"?v="+by[f["id"]]["sha256"][:16]
out.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
(ROOT/"exports/metadata.json").write_text(json.dumps({"as_of_brt":today,"folders":sum(len(h["folders"]) for h in d),"sources":sum(len(f["sources"]) for h in d for f in h["folders"]),"sections":len(d),"automatic_account_import":False,"live_spotlight":True,"branch_ref":"collections-v2-spotlight-covers"},ensure_ascii=False,indent=2)+"\n")
