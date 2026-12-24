"""Review multiple authentic TMDB portrait sources for each professional."""
import importlib.util, json, os, io, concurrent.futures, math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"])
OUT=ROOT/"docs/professional-portrait-source-review";OUT.mkdir(parents=True,exist_ok=True)
GROUPS=json.loads("[{\"id\":\"special-directors\",\"title\":\"Diretores essenciais\",\"sources\":[{\"person\":\"Christopher Nolan\",\"tmdb_id\":525,\"profile_path\":\"/xuAIuYSmsUzKlUMBFGVZaWsY3DZ.jpg\"},{\"person\":\"Denis Villeneuve\",\"tmdb_id\":137427,\"profile_path\":\"/433lXlkdMGXzrpwnKM4Ul1sln15.jpg\"},{\"person\":\"Martin Scorsese\",\"tmdb_id\":1032,\"profile_path\":\"/g3DjfKsgZQWZiw30I20hZVk1oMX.jpg\"}]},{\"id\":\"special-actors\",\"title\":\"Atores em destaque\",\"sources\":[{\"person\":\"Margot Robbie\",\"tmdb_id\":234352,\"profile_path\":\"/rvkpaosyMm5tyVIs7mkmBNT0xx2.jpg\"},{\"person\":\"Leonardo DiCaprio\",\"tmdb_id\":6193,\"profile_path\":\"/wo2hJpn04vbtmh0B9utCFdsQhxM.jpg\"},{\"person\":\"Denzel Washington\",\"tmdb_id\":5292,\"profile_path\":\"/jj2Gcobpopokal0YstuCQW0ldJ4.jpg\"}]},{\"id\":\"specials-diretores-grandes-mestres\",\"title\":\"Diretores · grandes mestres\",\"sources\":[{\"person\":\"Alfred Hitchcock\",\"tmdb_id\":2636,\"profile_path\":\"/osE39XteDT85B6sML8uTXFFv1sb.jpg\"},{\"person\":\"Stanley Kubrick\",\"tmdb_id\":240,\"profile_path\":\"/yFT0VyIelI9aegZrsAwOG5iVP4v.jpg\"},{\"person\":\"Akira Kurosawa\",\"tmdb_id\":5026,\"profile_path\":\"/ca8fRqLDfTJTCamLKHp70up23ET.jpg\"}]},{\"id\":\"specials-diretores-cinema-contemporaneo\",\"title\":\"Diretores · cinema contemporâneo\",\"sources\":[{\"person\":\"Guillermo del Toro\",\"tmdb_id\":10828,\"profile_path\":\"/gldeyCtKcaqnK1v4Vu9vqayhzUQ.jpg\"},{\"person\":\"Wes Anderson\",\"tmdb_id\":5655,\"profile_path\":\"/s03CeUeC5yAXyB1acqP0zGNo2SC.jpg\"},{\"person\":\"Alfonso Cuarón\",\"tmdb_id\":11218,\"profile_path\":\"/gaHhrzPfxfc3cbQLkDt54gtP3n1.jpg\"}]},{\"id\":\"specials-atores-grandes-nomes\",\"title\":\"Atores · grandes nomes\",\"sources\":[{\"person\":\"Meryl Streep\",\"tmdb_id\":5064,\"profile_path\":\"/g5cVxQBAQ3AXt3LhdBXtbbN47Uc.jpg\"},{\"person\":\"Al Pacino\",\"tmdb_id\":1158,\"profile_path\":\"/m8HAAjq1T75JypKk0v1FFQn4ysZ.jpg\"},{\"person\":\"Robert De Niro\",\"tmdb_id\":380,\"profile_path\":\"/cT8htcckIuyI1Lqwt1CvD02ynTh.jpg\"}]},{\"id\":\"specials-direcao-de-fotografia\",\"title\":\"Direção de fotografia\",\"sources\":[{\"person\":\"Emmanuel Lubezki\",\"tmdb_id\":4185,\"profile_path\":\"/v5reoqVqGobAVAq4RploSoWD3DZ.jpg\"},{\"person\":\"Roger Deakins\",\"tmdb_id\":151,\"profile_path\":\"/y6tSqoDvl705BnLELyCuUqQujfv.jpg\"},{\"person\":\"Hoyte van Hoytema\",\"tmdb_id\":74401,\"profile_path\":\"/y2HXvac1oPzciwxfdyWc5syThRk.jpg\"}]},{\"id\":\"specials-compositores-de-cinema\",\"title\":\"Compositores de cinema\",\"sources\":[{\"person\":\"Hans Zimmer\",\"tmdb_id\":947,\"profile_path\":\"/tpQnDeHY15szIXvpnhlprufz4d.jpg\"},{\"person\":\"John Williams\",\"tmdb_id\":491,\"profile_path\":\"/wswitHP5jQNvsIxd6Yypa1Crmn1.jpg\"},{\"person\":\"Ennio Morricone\",\"tmdb_id\":1259,\"profile_path\":\"/lMID2Ovs2PUPLfHhA4YgBbiQJEW.jpg\"}]},{\"id\":\"specials-roteiristas\",\"title\":\"Roteiristas\",\"sources\":[{\"person\":\"Nora Ephron\",\"tmdb_id\":9248,\"profile_path\":\"/5m0iu8lT0TVu0nKk5eWOR7w2K0a.jpg\"},{\"person\":\"Aaron Sorkin\",\"tmdb_id\":13520,\"profile_path\":\"/rcRPzHLGQIKZ6BWu5EVeDFDy75Y.jpg\"},{\"person\":\"Charlie Kaufman\",\"tmdb_id\":202,\"profile_path\":\"/75aOpLBpvdtQM3BkWGFUvMs6LvH.jpg\"}]}]")
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf";F=ImageFont.truetype(FONT,19)
def photo(path):
 for size in ("w780","w500"):
  try:
   data=m.download("https://image.tmdb.org/t/p/"+size+path)
   with Image.open(io.BytesIO(data)) as f:return f.convert("RGB")
  except RuntimeError:continue
 raise RuntimeError(path)
def options(s):
 path=s["profile_path"];res=api.get(f"person/{s['tmdb_id']}/images").get("profiles",[])
 picks=[dict(s,profile_path=path)]
 for p in sorted(res,key=lambda a:(a.get("vote_count",0),a.get("width",0)),reverse=True):
  if p["file_path"]==path or p.get("width",0)<300 or p.get("height",0)<400:continue
  if any(p["file_path"]==x["profile_path"] for x in picks):continue
  picks.append(dict(s,profile_path=p["file_path"]))
  if len(picks)>=5:break
 arr=[]
 for i,p in enumerate(picks):
  try:im=photo(p["profile_path"])
  except RuntimeError:continue
  arr.append((dict(p,candidate=i+1),im))
 assert arr,s
 return arr
def review(group):
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:arr=list(ex.map(options,group["sources"]))
 panel=Image.new("RGB",(5*224+6*8,3*304+4*8+3*28),(12,13,16));d=ImageDraw.Draw(panel)
 records=[]
 for row,opts in enumerate(arr):
  y=8+row*(304+8+28);d.text((8,y),opts[0][0]["person"],font=F,fill="white")
  for s,im in opts:
   x=8+(s["candidate"]-1)*232;thumb=ImageOps.contain(im,(224,304),Image.Resampling.LANCZOS)
   panel.paste(thumb,(x+(224-thumb.width)//2,y+28+(304-thumb.height)//2))
   d.text((x+5,y+34),str(s["candidate"]),font=F,fill="white",stroke_width=2,stroke_fill="black");records.append(dict(s,folder_id=group["id"]))
 panel.save(OUT/(group["id"]+".jpg"),quality=92,optimize=True);return records
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:result=list(ex.map(review,GROUPS))
(OUT/"sources.json").write_text(json.dumps([r for group in result for r in group],ensure_ascii=False,indent=2)+"\n")
