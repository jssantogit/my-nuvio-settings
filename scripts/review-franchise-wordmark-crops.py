"""Inspect exact wordmark isolation crops: no redrawing or reconstruction."""
import importlib.util,io,json,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
OUT=ROOT/"docs/franchise-wordmark-crops";OUT.mkdir(parents=True,exist_ok=True)
RECORDS=json.loads("[{\"key\":\"lotr\",\"kind\":\"title-logo\",\"work\":\"The Lord of the Rings: The Fellowship of the Ring\",\"year\":2001,\"media_type\":\"movie\",\"tmdb_id\":120,\"logo_path\":\"/9d3QoKCi45Du2Xr9051FqocHIeh.png\",\"language\":\"pt\",\"index\":1},{\"key\":\"hobbit\",\"kind\":\"title-logo\",\"work\":\"The Hobbit: An Unexpected Journey\",\"year\":2012,\"media_type\":\"movie\",\"tmdb_id\":49051,\"logo_path\":\"/2ZrwluEqNzfHUrjBPgdGksb0nP1.png\",\"language\":\"pt\",\"index\":1},{\"key\":\"harry-potter\",\"kind\":\"title-logo\",\"work\":\"Harry Potter and the Chamber of Secrets\",\"year\":2002,\"media_type\":\"movie\",\"tmdb_id\":672,\"logo_path\":\"/2XZ3UvbJlWLhpjKXhn685E3d2mI.png\",\"language\":\"pt\",\"index\":2},{\"key\":\"fantastic-beasts\",\"kind\":\"title-logo\",\"work\":\"Fantastic Beasts and Where to Find Them\",\"year\":2016,\"media_type\":\"movie\",\"tmdb_id\":259316,\"logo_path\":\"/fdNIgUPYr7infIXXhtZZVKm0a9x.png\",\"language\":\"en\",\"index\":3},{\"key\":\"007\",\"kind\":\"title-logo\",\"work\":\"Casino Royale\",\"year\":2006,\"media_type\":\"movie\",\"tmdb_id\":36557,\"logo_path\":\"/betBPBLH37MJVZrDatCfhjJrz7v.png\",\"language\":\"pt\",\"index\":1},{\"key\":\"indiana-jones\",\"kind\":\"title-logo\",\"work\":\"Raiders of the Lost Ark\",\"year\":1981,\"media_type\":\"movie\",\"tmdb_id\":85,\"logo_path\":\"/v5I31MLWEblSHXevSNdoE8F0ic.png\",\"language\":\"pt\",\"index\":1},{\"key\":\"piratas-do-caribe\",\"kind\":\"title-logo\",\"work\":\"Pirates of the Caribbean: The Curse of the Black Pearl\",\"year\":2003,\"media_type\":\"movie\",\"tmdb_id\":22,\"logo_path\":\"/hwcdOXOgWybdoyiN5UGU4zOV8f5.png\",\"language\":\"pt\",\"index\":1},{\"key\":\"as-cronicas-de-narnia\",\"kind\":\"title-logo\",\"work\":\"The Chronicles of Narnia: The Lion, the Witch and the Wardrobe\",\"year\":2005,\"media_type\":\"movie\",\"tmdb_id\":411,\"logo_path\":\"/d81WwS2ETzpkLW6CBqqFf2ETKdq.png\",\"language\":\"pt\",\"index\":5},{\"key\":\"kingsman\",\"kind\":\"title-logo\",\"work\":\"Kingsman: The Golden Circle\",\"year\":2017,\"media_type\":\"movie\",\"tmdb_id\":343668,\"logo_path\":\"/dmZqdheNaFBbK1RLJnkTJs9XtDA.png\",\"language\":\"pt\",\"index\":1},{\"key\":\"sonic\",\"kind\":\"title-logo\",\"work\":\"Sonic the Hedgehog\",\"year\":2020,\"media_type\":\"movie\",\"tmdb_id\":454626,\"logo_path\":\"/nR9ULD1fl2EMVX1FKkUTCIvAPcK.png\",\"language\":\"pt\",\"index\":1}]")
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def boxcrop(im,box):
 w,h=im.size;out=im.crop(tuple(round(n*v) for n,v in zip(box,(w,h,w,h))))
 return out.crop(out.getchannel("A").getbbox())
def isolate(im,mode,box):
 if mode=="crop":return boxcrop(im,box)
 w,h=im.size;mask=Image.new("L",(w,h),255);d=ImageDraw.Draw(mask)
 d.rectangle(tuple(round(n*v) for n,v in zip(box,(w,h,w,h))),fill=0)
 from PIL import ImageChops
 out=im.copy();out.putalpha(ImageChops.multiply(im.getchannel("A"),mask))
 return out.crop(out.getchannel("A").getbbox())
def variants(key):
 if key=="007":return [("crop",[.48,.57,.89,1]),("crop",[.52,.63,.87,1]),("crop",[.55,.68,.86,1]),("crop",[.44,.53,.92,1])]
 if key in ("indiana-jones","harry-potter","fantastic-beasts"):
  return [("erase",[.30,.61,1,1]),("erase",[.35,.67,1,1]),("erase",[.40,.73,1,1]),("crop",[0,0,1,.71])]
 if key=="piratas-do-caribe":return [("crop",[0,0,1,.68]),("crop",[0,0,1,.73]),("crop",[0,0,1,.79]),("crop",[0,.15,1,.75])]
 return [("crop",[0,0,1,k]) for k in (.60,.68,.76,.84)]
rows=[];all_records=[]
for r in RECORDS:
 orig=Image.open(io.BytesIO(m.download("https://image.tmdb.org/t/p/original"+r["logo_path"]))).convert("RGBA");orig=orig.crop(orig.getchannel("A").getbbox())
 images=[orig]
 for i,(mode,box) in enumerate(variants(r["key"]),1):
  try:mark=isolate(orig,mode,box)
  except Exception:mark=orig
  images.append(mark);all_records.append({"key":r["key"],"variant":i,"mode":mode,"box":box,"source_size":list(orig.size)})
 rows.append((r,images))
font=ImageFont.truetype(FONT,18)
for k in range(2):
 group=rows[k*5:k*5+5];panel=Image.new("RGB",(5*284+6*8,len(group)*168+8),(13,14,16));d=ImageDraw.Draw(panel)
 for i,(r,imgs) in enumerate(group):
  y=8+i*168;d.text((8,y),r["key"],font=font,fill="white")
  for j,im in enumerate(imgs):
   scale=min(272/im.width,113/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);x=8+j*292
   panel.paste(im,(x+(284-im.width)//2,y+24+(113-im.height)//2),im);d.text((x+5,y+141),"ORIG" if j==0 else str(j),font=font,fill="white")
 panel.save(OUT/f"crops-{k+1}.jpg",quality=93,optimize=True)
(OUT/"crops.json").write_text(json.dumps(all_records,indent=2)+"\n")
