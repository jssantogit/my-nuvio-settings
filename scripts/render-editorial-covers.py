"""Render the new editorial covers with the already approved visual families.
Artwork is real TMDB metadata or the exact previously approved anime character art."""
import hashlib, importlib.util, itertools, json, math, os
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import numpy as np, cv2
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/"docs/collections-v2-editorial"
def load(name):
 spec=importlib.util.spec_from_file_location(name,ROOT/"scripts"/(name+".py"));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m=load("render-moods-tmdb");disc=load("render-discover");anime=load("render-anime");std=load("render-standardized-typography");anim=load("render-brand-animation-production")
api=m.TMDB(os.environ["TMDB_API_KEY"]);F=ImageFont.truetype(std.FONT,68);W,H=1280,720
read=lambda p:json.loads((ROOT/p).read_text())
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n")
cfg=read("config/collections-v2.json");P=read("docs/collections-v2-editorial/plan.json");Folders={f["id"]:f for h in cfg for f in h["folders"]}
FILTERS={"withGenres":"with_genres","withoutGenres":"without_genres","voteAverageGte":"vote_average.gte","voteAverageLte":"vote_average.lte","voteCountGte":"vote_count.gte","withOriginalLanguage":"with_original_language","withOriginCountry":"with_origin_country","withKeywords":"with_keywords","withoutKeywords":"without_keywords","withCompanies":"with_companies","withoutCompanies":"without_companies","withNetworks":"with_networks","watchRegion":"watch_region","withWatchProviders":"with_watch_providers","withoutWatchProviders":"without_watch_providers"}
def query(s,page=1):
 typ=s["mediaType"].lower();f=s.get("filters") or {}
 if s["tmdbSourceType"]=="LIST":
  r=api.get(f"list/{s['tmdbId']}",language="pt-BR",page=page)
  return r.get("item_count",len(r.get("items",[]))),r.get("items",[])
 assert s["tmdbSourceType"]=="DISCOVER"
 params={v:f[k] for k,v in FILTERS.items() if f.get(k) is not None and (k!="withNetworks" or typ=="tv")}
 date="primary_release_date" if typ=="movie" else "first_air_date"
 if f.get("releaseDateGte"):params[date+".gte"]=f["releaseDateGte"]
 if f.get("releaseDateLte"):params[date+".lte"]=f["releaseDateLte"]
 if f.get("withWatchProviders"):params["with_watch_monetization_types"]="flatrate|free|ads|rent|buy"
 if f.get("year"):params["year" if typ=="movie" else "first_air_date_year"]=f["year"]
 params.update(language="pt-BR",page=page,sort_by=s["sortBy"],include_adult="false")
 r=api.get("discover/"+typ,**params)
 return r.get("total_results",0),r.get("results",[])
def background(c,center=(1110,170)):
 small=Image.new("RGB",(160,90));small.putdata([tuple(round(b+.18*math.exp(-2*(((x*8-center[0])/640)**2+((y*8-center[1])/520)**2))*v) for b,v in zip((15,16,19),c)) for y in range(90) for x in range(160)])
 return small.resize((W,H),Image.Resampling.BICUBIC)
def footer(im,text,limit=550):
 lines=std.balanced(text,limit);t="\n".join(lines);d=ImageDraw.Draw(im);b=d.multiline_textbbox((0,0),t,font=F,spacing=10)
 d.multiline_text((80-b[0],625-b[3]),t,font=F,spacing=10,fill=(246,244,241))
 return [80,625-(b[3]-b[1]),80+b[2]-b[0],625],lines
CAS=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml")
def face(im):
 boxes=CAS.detectMultiScale(cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2GRAY),scaleFactor=1.10,minNeighbors=4,minSize=(35,35))
 return max(boxes,key=lambda b:b[2]*b[3]) if len(boxes) else None
def horizontal(im):
 b=face(im);cw=im.height*596/720
 if b is None or im.width<=cw:return .5
 x,y,w,h=map(float,b);return max(0,min(1,(x+w/2-cw*.60)/(im.width-cw)))
def transmission(t,photo,c):
 im=background(c);cx=horizontal(photo)
 art=ImageOps.fit(photo,(596,720),Image.Resampling.LANCZOS,centering=(cx,.5))
 mask=Image.new("L",(596,720));ImageDraw.Draw(mask).polygon([(115,0),(595,0),(595,719),(0,719)],fill=255)
 im.paste(art,(684,0),mask);ImageDraw.Draw(im).line([(799,0),(684,719)],fill=tuple(round(v*.85) for v in c),width=4)
 b,lines=footer(im,t);gap=round(799-(799-684)*625/719-b[2]);assert gap>=72
 return im,{"layout":"diagonal-transmission-clean","signal_icon":False,"title_box":b,"title_lines":lines,"title_to_art_horizontal_gap_px":gap,"crop_centering":cx}
used=set()
def photo_for(f):
 # Select a genuine still from the actual DISCOVER result pool, not a search
 # match or improvised artwork. Prefer textless backdrops, distinct per card.
 for s in f["sources"]:
  if s["provider"]!="tmdb" or s["tmdbSourceType"] not in ("DISCOVER","LIST"):continue
  for page in range(1,4):
   total,items=query(s,page)
   if not items:break
   for item in items:
    kind=item.get("media_type") or s["mediaType"].lower();path=item.get("backdrop_path");ident=(kind,item["id"])
    if not path or path in used or ident in used or item.get("adult"):continue
    try:im=api.art(path)
    except RuntimeError:continue
    if im.width<640 or im.height<360:continue
    used.update([ident,path]);return im,{"work":item.get("title") or item.get("name"),"media_type":kind,"tmdb_id":item["id"],"date":item.get("release_date") or item.get("first_air_date"),"backdrop_path":path,"query_title":s["title"],"page":page}
   if page*20>=total:break
 raise RuntimeError("No real, relevant backdrop for "+f["id"])
def discovery(t,p):
 c=tuple(p["palette"]);im=disc.base(c);disc.motif(im,p["motif"],c)
 lines=std.balanced(t,600,3,2);im=std.draw_centered(im,lines,scale=2).resize((W,H),Image.Resampling.LANCZOS)
 return im,{"layout":"discovery-graphic","motif":p["motif"],"title_lines":lines}
def anime_cover(f,p):
 # Reuse the exact real Denji artwork previously approved for the anime
 # premiere folder; the title region alone is rebuilt, not the character.
 original="covers/v2/anime/anime-upcoming-v1.4-type68.webp";raw=Image.open(ROOT/original).convert("RGB")
 c=tuple(p["palette"]);bg=anime.backdrop(c).convert("RGB")
 im=std.clear_anime_title(raw,bg,"anime-upcoming");lines=std.balanced(f["title"],510);std.draw_footer(im,lines)
 prov=read("docs/anime-artwork.json")["anime-upcoming"]
 return im,{"layout":"anime-outline-approved","source":{"character":prov["character"],"character_id":prov["character_id"],"image_url":prov["image_url"],"representative_work":prov["representative_work"],"prior_cover":original,"prior_sha256":hashlib.sha256((ROOT/original).read_bytes()).hexdigest()}}
manifest=[];checks=[]
for p in P["folders"]:
 f=Folders[p["id"]]
 for s in f["sources"]:
  if s["provider"]!="tmdb":continue
  if s["tmdbSourceType"] not in ("DISCOVER","LIST"):continue
  total,items=query(s);checks.append({"folder":f["id"],"title":s["title"],"total":total,"sample":[i.get("title") or i.get("name") for i in items[:5]]})
  if total<=0 or not items:raise AssertionError(("empty new editorial source",f["id"],s["title"]))
write(DOC/"targeted-live-checks.json",checks)
print("Targeted metadata checks",len(checks),flush=True)
for p in P["folders"]:
 if not p.get("cover_path"):continue
 f=Folders[p["id"]];t=f["title"];col=tuple(p["palette"]);style=p["style"];record={}
 if style=="discover":im,record=discovery(t,p)
 elif style=="anime":im,record=anime_cover(f,p)
 else:
  photo,src=photo_for(f)
  if style=="transmission":im,record=transmission(t,photo,col)
  elif style=="moods":
   im=m.background(photo,col);lines=std.balanced(t,980);std.draw_centered(im,lines,align="center");record={"layout":"moods-real-backdrop","title_lines":lines}
  elif style=="animation":
   im,lines,gap=anim.animation_scene(photo,t,col);record={"layout":"animation-open-scene","title_lines":lines,"title_to_art_horizontal_gap_px":gap}
  elif style=="documentary":
   im=background(col,(930,565));art=ImageOps.fit(photo,(1280,414),Image.Resampling.LANCZOS,centering=(.5,.5));im.paste(art,(0,0));ImageDraw.Draw(im).line((0,414,1280,414),fill=tuple(round(v*.65) for v in col),width=3);b,lines=footer(im,t,1100);assert b[1]-414>=50;record={"layout":"documentary-panorama","title_lines":lines,"title_box":b,"photo_box":[0,0,1280,414],"title_to_art_vertical_gap_px":b[1]-414}
  else:raise AssertionError(style)
  record["source"]=src
 path=ROOT/p["cover_path"];path.parent.mkdir(parents=True,exist_ok=True);im.convert("RGB").save(path,"WEBP",quality=93,method=5)
 with Image.open(path) as ck:assert ck.size==(1280,720) and ck.format=="WEBP";ck.verify()
 manifest.append(dict(record,id=f["id"],title=t,path=p["cover_path"],palette=list(col),font_px=68,dimensions=[1280,720],sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
 print("Rendered",f["id"],record.get("source",{}).get("work","graphic"),flush=True)
write(DOC/"artwork.json",manifest)
for hub in {p["hub"] for p in P["folders"] if p.get("cover_path")}:
 ids={p["id"] for p in P["folders"] if p["hub"]==hub and p.get("cover_path")}
 rows=[r for r in manifest if r["id"] in ids]
 grid=Image.new("RGB",(2*480+30,math.ceil(len(rows)/2)*270+(math.ceil(len(rows)/2)+1)*10),(9,10,12))
 for i,r in enumerate(rows):grid.paste(Image.open(ROOT/r["path"]).resize((480,270),Image.Resampling.LANCZOS),(10+i%2*490,10+i//2*280))
 grid.save(DOC/(hub+".jpg"),quality=92,optimize=True)
print("New fixed covers:",len(manifest),flush=True)
