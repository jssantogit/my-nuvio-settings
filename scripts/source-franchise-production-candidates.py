"""Resolve 57 genuine franchise marks and artwork candidates; audit before publication."""
import concurrent.futures, hashlib, importlib.util, io, json, math, os, re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"])
OUT=ROOT/"docs/franchises-source-candidates";OUT.mkdir(parents=True,exist_ok=True)
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
M=json.loads("{\"franchise-marvel\":{\"parts\":[[\"marvel\",[\"movie\",\"The Avengers\",2012],[\"company\",\"Marvel\",420]]],\"color\":[174,46,51]},\"franchise-dc\":{\"parts\":[[\"dc\",[\"movie\",\"The Dark Knight\",2008],[\"company\",\"DC Comics\",429]]],\"color\":[72,128,183]},\"franchise-star-wars\":{\"parts\":[[\"star-wars\",[\"movie\",\"Star Wars\",1977],[\"movie\",\"Star Wars\",1977]]],\"color\":[190,155,75],\"pilot\":\"star-wars\"},\"franchise-star-trek\":{\"parts\":[[\"star-trek\",[\"movie\",\"Star Trek\",2009],[\"movie\",\"Star Trek\",2009]]],\"color\":[105,147,193]},\"franchise-middle-earth\":{\"parts\":[[\"lotr\",[\"movie\",\"The Lord of the Rings: The Fellowship of the Ring\",2001],[\"movie\",\"The Lord of the Rings: The Fellowship of the Ring\",2001]],[\"hobbit\",[\"movie\",\"The Hobbit: An Unexpected Journey\",2012],[\"movie\",\"The Hobbit: An Unexpected Journey\",2012]]],\"color\":[167,137,83],\"modifier\":\"TERRA-MÉDIA\"},\"franchise-wizarding-world\":{\"parts\":[[\"harry-potter\",[\"movie\",\"Harry Potter and the Philosopher's Stone\",2001],[\"movie\",\"Harry Potter and the Philosopher's Stone\",2001]],[\"fantastic-beasts\",[\"movie\",\"Fantastic Beasts and Where to Find Them\",2016],[\"movie\",\"Fantastic Beasts and Where to Find Them\",2016]]],\"color\":[165,134,91],\"modifier\":\"MUNDO BRUXO\"},\"franchise-jurassic\":{\"parts\":[[\"jurassic-park\",[\"movie\",\"Jurassic Park\",1993],[\"movie\",\"Jurassic Park\",1993]],[\"jurassic-world\",[\"movie\",\"Jurassic World\",2015],[\"movie\",\"Jurassic World\",2015]]],\"color\":[170,128,67]},\"franchise-alien-predator\":{\"parts\":[[\"alien\",[\"movie\",\"Alien\",1979],[\"movie\",\"Alien\",1979]],[\"predator\",[\"movie\",\"Predator\",1987],[\"movie\",\"Predator\",1987]]],\"color\":[108,151,113]},\"franchise-monsterverse\":{\"parts\":[[\"godzilla\",[\"movie\",\"Godzilla\",2014],[\"movie\",\"Godzilla\",2014]],[\"kong\",[\"movie\",\"Kong: Skull Island\",2017],[\"movie\",\"King Kong\",2005]]],\"color\":[108,136,157],\"modifier\":\"MONSTERVERSE\"},\"franchise-spy\":{\"parts\":[[\"007\",[\"movie\",\"Casino Royale\",2006],[\"movie\",\"Casino Royale\",2006]],[\"mission-impossible\",[\"movie\",\"Mission: Impossible\",1996],[\"movie\",\"Mission: Impossible\",1996]]],\"color\":[137,154,170],\"modifier\":\"ESPIONAGEM\"},\"franchise-indiana-jones\":{\"parts\":[[\"indiana-jones\",[\"movie\",\"Raiders of the Lost Ark\",1981],[\"movie\",\"Raiders of the Lost Ark\",1981]]],\"color\":[192,139,63]},\"franchises-avatar\":{\"parts\":[[\"avatar\",[\"movie\",\"Avatar\",2009],[\"movie\",\"Avatar\",2009]]],\"color\":[74,147,190]},\"franchises-de-volta-para-o-futuro\":{\"parts\":[[\"de-volta-para-o-futuro\",[\"movie\",\"Back to the Future\",1985],[\"movie\",\"Back to the Future\",1985]]],\"color\":[193,120,50]},\"franchises-blade-runner\":{\"parts\":[[\"blade-runner\",[\"movie\",\"Blade Runner\",1982],[\"movie\",\"Blade Runner\",1982]]],\"color\":[150,113,170]},\"franchises-duna\":{\"parts\":[[\"duna\",[\"movie\",\"Dune\",2021],[\"movie\",\"Dune\",2021]]],\"color\":[184,126,80]},\"franchises-velozes-e-furiosos\":{\"parts\":[[\"velozes-e-furiosos\",[\"movie\",\"The Fast and the Furious\",2001],[\"movie\",\"The Fast and the Furious\",2001]]],\"color\":[147,148,154]},\"franchises-john-wick\":{\"parts\":[[\"john-wick\",[\"movie\",\"John Wick\",2014],[\"movie\",\"John Wick\",2014]]],\"color\":[130,111,160]},\"franchises-matrix\":{\"parts\":[[\"matrix\",[\"movie\",\"The Matrix\",1999],[\"movie\",\"The Matrix\",1999]]],\"color\":[83,158,122],\"pilot\":\"matrix\"},\"franchises-transformers\":{\"parts\":[[\"transformers\",[\"movie\",\"Transformers\",2007],[\"movie\",\"Transformers\",2007]]],\"color\":[127,145,174]},\"franchises-o-poderoso-chefao\":{\"parts\":[[\"o-poderoso-chefao\",[\"movie\",\"The Godfather\",1972],[\"movie\",\"The Godfather\",1972]]],\"color\":[167,133,96]},\"franchises-jogos-vorazes\":{\"parts\":[[\"jogos-vorazes\",[\"movie\",\"The Hunger Games\",2012],[\"movie\",\"The Hunger Games\",2012]]],\"color\":[195,119,65]},\"franchises-maze-runner\":{\"parts\":[[\"maze-runner\",[\"movie\",\"The Maze Runner\",2014],[\"movie\",\"The Maze Runner\",2014]]],\"color\":[113,139,113]},\"franchises-piratas-do-caribe\":{\"parts\":[[\"piratas-do-caribe\",[\"movie\",\"Pirates of the Caribbean: The Curse of the Black Pearl\",2003],[\"movie\",\"Pirates of the Caribbean: The Curse of the Black Pearl\",2003]]],\"color\":[148,140,89]},\"franchises-as-cronicas-de-narnia\":{\"parts\":[[\"as-cronicas-de-narnia\",[\"movie\",\"The Chronicles of Narnia: The Lion, the Witch and the Wardrobe\",2005],[\"movie\",\"The Chronicles of Narnia: The Lion, the Witch and the Wardrobe\",2005]]],\"color\":[159,139,185]},\"franchises-invocacao-do-mal\":{\"parts\":[[\"invocacao-do-mal\",[\"movie\",\"The Conjuring\",2013],[\"movie\",\"The Conjuring\",2013]]],\"color\":[143,122,98]},\"franchises-jogos-mortais\":{\"parts\":[[\"jogos-mortais\",[\"movie\",\"Saw\",2004],[\"movie\",\"Saw\",2004]]],\"color\":[159,89,86]},\"franchises-panico\":{\"parts\":[[\"panico\",[\"movie\",\"Scream\",1996],[\"movie\",\"Scream\",1996]]],\"color\":[148,129,144]},\"franchises-halloween\":{\"parts\":[[\"halloween\",[\"movie\",\"Halloween\",1978],[\"movie\",\"Halloween\",1978]]],\"color\":[182,112,61]},\"franchises-premonicao\":{\"parts\":[[\"premonicao\",[\"movie\",\"Final Destination\",2000],[\"movie\",\"Final Destination\",2000]]],\"color\":[132,142,159]},\"franchises-mad-max\":{\"parts\":[[\"mad-max\",[\"movie\",\"Mad Max\",1979],[\"movie\",\"Mad Max\",1979]]],\"color\":[189,123,67]},\"franchises-o-exterminador-do-futuro\":{\"parts\":[[\"o-exterminador-do-futuro\",[\"movie\",\"The Terminator\",1984],[\"movie\",\"The Terminator\",1984]]],\"color\":[114,145,181]},\"franchises-rocky\":{\"parts\":[[\"rocky\",[\"movie\",\"Rocky\",1976],[\"movie\",\"Rocky\",1976]]],\"color\":[169,142,102]},\"franchises-creed\":{\"parts\":[[\"creed\",[\"movie\",\"Creed\",2015],[\"movie\",\"Creed\",2015]]],\"color\":[129,142,169]},\"franchises-jason-bourne\":{\"parts\":[[\"jason-bourne\",[\"movie\",\"The Bourne Identity\",2002],[\"movie\",\"The Bourne Identity\",2002]]],\"color\":[122,144,155]},\"franchises-kingsman\":{\"parts\":[[\"kingsman\",[\"movie\",\"Kingsman: The Secret Service\",2014],[\"movie\",\"Kingsman: The Secret Service\",2014]]],\"color\":[177,145,87]},\"franchises-planeta-dos-macacos-reinicio\":{\"parts\":[[\"planeta-dos-macacos-reinicio\",[\"movie\",\"Rise of the Planet of the Apes\",2011],[\"movie\",\"Rise of the Planet of the Apes\",2011]]],\"color\":[137,157,107],\"modifier\":\"REINÍCIO\"},\"franchises-shrek\":{\"parts\":[[\"shrek\",[\"movie\",\"Shrek\",2001],[\"movie\",\"Shrek\",2001]]],\"color\":[124,165,78],\"pilot\":\"shrek\"},\"franchises-toy-story\":{\"parts\":[[\"toy-story\",[\"movie\",\"Toy Story\",1995],[\"movie\",\"Toy Story\",1995]]],\"color\":[80,150,194]},\"franchises-como-treinar-o-seu-dragao\":{\"parts\":[[\"como-treinar-o-seu-dragao\",[\"movie\",\"How to Train Your Dragon\",2010],[\"movie\",\"How to Train Your Dragon\",2010]]],\"color\":[117,157,133]},\"franchises-kung-fu-panda\":{\"parts\":[[\"kung-fu-panda\",[\"movie\",\"Kung Fu Panda\",2008],[\"movie\",\"Kung Fu Panda\",2008]]],\"color\":[192,127,61]},\"franchises-a-era-do-gelo\":{\"parts\":[[\"a-era-do-gelo\",[\"movie\",\"Ice Age\",2002],[\"movie\",\"Ice Age\",2002]]],\"color\":[119,173,199]},\"franchises-meu-malvado-favorito\":{\"parts\":[[\"meu-malvado-favorito\",[\"movie\",\"Despicable Me\",2010],[\"movie\",\"Despicable Me\",2010]]],\"color\":[185,155,76]},\"franchises-sonic\":{\"parts\":[[\"sonic\",[\"movie\",\"Sonic the Hedgehog\",2020],[\"movie\",\"Sonic the Hedgehog\",2020]]],\"color\":[80,149,219]},\"franchises-dragon-ball-filmes\":{\"parts\":[[\"dragon-ball\",[\"movie\",\"Dragon Ball Super: Broly\",2018],[\"tv\",\"Dragon Ball\",1986]]],\"color\":[199,130,63],\"modifier\":\"FILMES\",\"pilot\":\"dragon-ball\"},\"franchises-naruto-filmes\":{\"parts\":[[\"naruto\",[\"movie\",\"Naruto the Movie: Ninja Clash in the Land of Snow\",2004],[\"tv\",\"Naruto\",2002]]],\"color\":[191,132,66],\"modifier\":\"FILMES\"},\"franchises-one-piece-filmes\":{\"parts\":[[\"one-piece\",[\"movie\",\"One Piece Film Red\",2022],[\"tv\",\"One Piece\",1999]]],\"color\":[169,98,89],\"modifier\":\"FILMES\"},\"franchises-demon-slayer-filmes\":{\"parts\":[[\"demon-slayer\",[\"movie\",\"Demon Slayer: Kimetsu no Yaiba - The Movie: Mugen Train\",2020],[\"tv\",\"Demon Slayer: Kimetsu no Yaiba\",2019]]],\"color\":[167,100,103],\"modifier\":\"FILMES\"},\"franchises-evangelion-filmes\":{\"parts\":[[\"evangelion\",[\"movie\",\"Evangelion: 1.0 You Are (Not) Alone\",2007],[\"tv\",\"Neon Genesis Evangelion\",1995]]],\"color\":[150,112,180],\"modifier\":\"FILMES\"},\"franchises-pokemon-filmes\":{\"parts\":[[\"pokemon\",[\"movie\",\"Pokémon: The First Movie\",1998],[\"tv\",\"Pokémon\",1997]]],\"color\":[184,160,65],\"modifier\":\"FILMES\"},\"franchises-detective-conan-filmes\":{\"parts\":[[\"detective-conan\",[\"movie\",\"Detective Conan: The Time Bombed Skyscraper\",1997],[\"tv\",\"Detective Conan\",1996]]],\"color\":[103,141,192],\"modifier\":\"FILMES\"},\"franchises-my-hero-academia-filmes\":{\"parts\":[[\"my-hero-academia\",[\"movie\",\"My Hero Academia: Two Heroes\",2018],[\"tv\",\"My Hero Academia\",2016]]],\"color\":[164,147,74],\"modifier\":\"FILMES\"}}")
EXTRA=json.loads("{\"lotr\":[[\"movie\",\"The Lord of the Rings: The Two Towers\",2002]],\"hobbit\":[[\"movie\",\"The Hobbit: The Desolation of Smaug\",2013]],\"harry-potter\":[[\"movie\",\"Harry Potter and the Chamber of Secrets\",2002]],\"fantastic-beasts\":[[\"movie\",\"Fantastic Beasts: The Crimes of Grindelwald\",2018]],\"007\":[[\"movie\",\"Skyfall\",2012],[\"movie\",\"Dr. No\",1962],[\"movie\",\"No Time to Die\",2021]],\"indiana-jones\":[[\"movie\",\"Indiana Jones and the Temple of Doom\",1984],[\"movie\",\"Indiana Jones and the Last Crusade\",1989]],\"piratas-do-caribe\":[[\"movie\",\"Pirates of the Caribbean: Dead Man's Chest\",2006]],\"as-cronicas-de-narnia\":[[\"movie\",\"The Chronicles of Narnia: Prince Caspian\",2008]],\"jason-bourne\":[[\"movie\",\"Jason Bourne\",2016]],\"planeta-dos-macacos-reinicio\":[[\"movie\",\"Planet of the Apes\",1968],[\"movie\",\"Planet of the Apes\",2001]],\"evangelion\":[[\"movie\",\"Evangelion: 1.0 You Are (Not) Alone\",2007]],\"kingsman\":[[\"movie\",\"Kingsman: The Golden Circle\",2017]],\"velozes-e-furiosos\":[[\"movie\",\"Fast & Furious\",2009]]}")
PILOT={r["sample"]:r for r in json.loads((ROOT/"docs/franchises-pilot/artwork.json").read_text()) if r["variant"]=="01-logo-cinematografico"}
cfg=json.loads((ROOT/"config/collections-v2.json").read_text())
F={f["id"]:f for h in cfg if h["id"]=="hub-franchises" for f in h["folders"]}
assert len(F)==len(M)==51 and set(F)==set(M)
def norm(s):return "".join(c for c in s.casefold() if c.isalnum())
def exact(work):
 mt,q,year=work
 if mt=="company":return mt,year
 params={"year" if mt=="movie" else "first_air_date_year":year}
 hits=api.get("search/"+mt,query=q,language="en-US",include_adult="false",**params).get("results",[])
 for item in hits:
  names=[item.get(k,"") for k in ("title","original_title","name","original_name")]
  if norm(q) in [norm(x) for x in names] and str(item.get("release_date" if mt=="movie" else "first_air_date",""))[:4]==str(year):return mt,item["id"]
 # A uniquely corroborated same-year exact title after removing punctuation only.
 return None
def collection_works(folder):
 for src in folder["sources"]:
  if src["tmdbSourceType"]!="COLLECTION":continue
  try:items=api.get(f"collection/{src['tmdbId']}",language="en-US").get("parts",[])
  except RuntimeError:continue
  for item in sorted(items,key=lambda x:(x.get("release_date","9999"),x.get("id",0))):
   if item.get("release_date","") and item.get("title"):yield ("movie",item["id"]),["movie",item["title"],item.get("release_date","")[:4]]
def art_candidates(work,folder):
 target=exact(work);tries=[]
 if target:tries.append((target,work))
 tries.extend(collection_works(folder))
 seen=set()
 for (mt,id),name in tries:
  if (mt,id) in seen:continue
  seen.add((mt,id))
  try:imgs=api.get(f"{mt}/{id}/images",include_image_language="null").get("backdrops",[])
  except RuntimeError:continue
  rows=[{"work":name[1],"year":name[2],"media_type":mt,"tmdb_id":id,"backdrop_path":b["file_path"]} for b in sorted(imgs,key=lambda x:(x.get("vote_count",0),x.get("width",0)),reverse=True) if b.get("iso_639_1") is None and b.get("width",0)>=960]
  if rows:return rows[:4]
 return []
def download_logo(path):
 if not path or not re.fullmatch(r"/[A-Za-z0-9_.-]+",path):return None
 for size in ("w500","original"):
  try:
   im=Image.open(io.BytesIO(m.download("https://image.tmdb.org/t/p/"+size+path))).convert("RGBA")
   a=im.getchannel("A");box=a.getbbox()
   if box and a.getextrema()[0]<255:return im.crop(box)
  except Exception:continue
 return None
def candidates_for(target,work):
 mt,id=target
 if mt=="company":
  try:d=api.get(f"company/{id}")
  except RuntimeError:return []
  return [{"kind":"company","work":d.get("name",work[1]),"media_type":"company","tmdb_id":id,"logo_path":d.get("logo_path"),"language":None}]
 try:logos=api.get(f"{mt}/{id}/images",include_image_language="pt,en,null").get("logos",[])
 except RuntimeError:return []
 eligible=[b for b in logos if b.get("width",0)>=240]
 def score(b):return (b.get("vote_count",0),b.get("width",0))
 # Take voted Portuguese and English marks; alternate geometry often separates subtitles.
 groups=[sorted([b for b in eligible if b.get("iso_639_1")==lang],key=score,reverse=True) for lang in ("pt","en",None)]
 result=[]
 for i in range(8):
  for group in groups:
   if i<len(group):
    b=group[i];result.append({"kind":"title-logo","work":work[1],"year":work[2],"media_type":mt,"tmdb_id":id,"logo_path":b.get("file_path"),"language":b.get("iso_639_1")})
 return result
def company_targets(work):
 mt,q,id=work;out=[((mt,id),work)]
 names={"marvel","marvel studios","marvel entertainment","marvel comics","dc","dc comics","dc entertainment","dc studios"}
 for item in api.get("search/company",query=q).get("results",[]):
  if item.get("name","").casefold() in names and item.get("id")!=id:
   out.append((("company",item["id"]),["company",item["name"],item["id"]]))
 return out
def gather(job):
 fid,part=job;key,art_work,logo_work=part;folder=F[fid]
 if M[fid].get("pilot")==key:
  p=PILOT[key];src=p["logo_source"];im=download_logo(src["logo_path"])
  assert im is not None
  return {"folder_id":fid,"key":key,"artworks":[p["source"]],"logos":[dict(src,kind="title-logo",index=1)]},[im]
 arts=art_candidates(art_work,folder)
 if not arts:raise RuntimeError("No backdrop candidates "+key)
 targets=[]
 if logo_work[0]=="company":targets=company_targets(logo_work)
 else:
  for work in [logo_work]+EXTRA.get(key,[]):
   t=exact(work)
   if t:targets.append((t,work))
  if not targets:targets.extend(collection_works(folder))
 # Interleave base and supplementary works, so a franchise-wide mark is not buried.
 pools=[candidates_for(t,w) for t,w in targets[:5]]
 raw=[]
 for i in range(max([len(x) for x in pools],default=0)):
  for pool in pools:
   if i<len(pool):raw.append(pool[i])
 marks=[];images=[];seen=set();signatures=set()
 def add(rows,limit):
  for r in rows:
   path=r.get("logo_path")
   if not path or path in seen:continue
   seen.add(path);im=download_logo(path)
   if im is None:continue
   sig=hashlib.sha256(im.resize((90,50),Image.Resampling.LANCZOS).tobytes()).hexdigest()
   if sig in signatures:continue
   signatures.add(sig);r["index"]=len(marks)+1;marks.append(r);images.append(im)
   if len(marks)>=limit:break
 add(raw,8 if key in EXTRA else 6)
 if not marks:
  for t,w in collection_works(folder):
   add(candidates_for(t,w),6)
   if marks:break
 return {"folder_id":fid,"key":key,"artworks":arts,"logos":marks},images
jobs=[(fid,part) for fid,v in M.items() for part in v["parts"]]
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:results=list(ex.map(gather,jobs))
records=[r for r,_ in results]
# Eight options per part row, grouped in boards of six rows for readable inspection.
font=ImageFont.truetype(FONT,15);small=ImageFont.truetype(FONT,13)
for k in range(math.ceil(len(results)/6)):
 group=results[k*6:k*6+6];sheet=Image.new("RGB",(8*180+9*6,len(group)*138+6),(12,13,15));d=ImageDraw.Draw(sheet)
 for i,(r,imgs) in enumerate(group):
  y=6+i*138;d.text((6,y),r["key"]+"   |   "+F[r["folder_id"]]["title"],font=font,fill="white")
  if not imgs:d.text((6,y+35),"NO LOGO CANDIDATE — needs source",font=font,fill=(255,100,100))
  for j,(mark,record) in enumerate(zip(imgs,r["logos"])):
   x=6+j*186;scale=min(168/mark.width,87/mark.height);mark=mark.resize((round(mark.width*scale),round(mark.height*scale)),Image.Resampling.LANCZOS)
   sheet.paste(mark,(x+(180-mark.width)//2,y+21+(87-mark.height)//2),mark)
   d.text((x+3,y+110),f"{record['index']} / {record.get('language') or '–'}",font=small,fill=(235,235,235))
 sheet.save(OUT/f"logos-{k+1}.jpg",quality=90,optimize=True)
(OUT/"candidates.json").write_text(json.dumps(records,ensure_ascii=False,indent=2)+"\n")
(OUT/"spec.json").write_text(json.dumps(M,ensure_ascii=False,indent=2)+"\n")
print(f"{len(records)} parts, {sum(bool(x['logos']) for x in records)} with candidates")
