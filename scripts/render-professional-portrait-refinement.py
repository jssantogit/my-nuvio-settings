"""Cinema Brasileiro pilot: authentic film art and Brazil's actual Natural Earth outline."""
import importlib.util, json, math, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"])
OUT=ROOT/"docs/professional-portrait-refinement";OUT.mkdir(parents=True,exist_ok=True)
W,H=1280,720;FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf";F=ImageFont.truetype(FONT,68)
def background(color,center=(1010,250)):
 small=Image.new("RGB",(160,90)); pixels=[]
 for y in range(90):
  for x in range(160):
   r=((x*8-center[0])/640)**2+((y*8-center[1])/520)**2
   g=math.exp(-2*r)*.18
   pixels.append(tuple(round(b+g*c) for b,c in zip((15,16,19),color)))
 small.putdata(pixels)
 return small.resize((W,H),Image.Resampling.BICUBIC)
def title(im,t,base=625):
 d=ImageDraw.Draw(im)
 b=d.multiline_textbbox((0,0),t,font=F,spacing=10)
 assert b[2]-b[0]<=620,(t,b)
 d.multiline_text((80-b[0],base-b[3]),t,font=F,spacing=10,fill=(246,244,241))
 # The right-hand artwork begins at x=680 or later; typography stays clear.
def accent(color,k=.9):return tuple(round(c*k) for c in color)



def norm(s):return "".join(c for c in s.casefold() if c.isalnum())
def source(works):
 for mt,q,year in works:
  params={"year" if mt=="movie" else "first_air_date_year":year}
  items=api.get("search/"+mt,query=q,language="en-US",include_adult="false",**params).get("results",[])
  for item in items:
   names=[item.get(k,"") for k in ("title","original_title","name","original_name")]
   if norm(q) not in [norm(x) for x in names] or str(item.get("release_date" if mt=="movie" else "first_air_date",""))[:4]!=str(year):continue
   bgs=api.get(f"{mt}/{item['id']}/images",include_image_language="null").get("backdrops",[])
   for b in sorted(bgs,key=lambda x:(x.get("vote_count",0),x.get("width",0)),reverse=True):
    if b.get("iso_639_1") is not None or b.get("width",0)<960:continue
    try:im=api.art(b["file_path"])
    except RuntimeError:continue
    return im,{"work":q,"year":year,"tmdb_id":item["id"],"media_type":mt,"backdrop_path":b["file_path"]}
 raise RuntimeError("No documentary artwork "+str(works))


import io, concurrent.futures

import hashlib, collections, concurrent.futures, functools
import numpy as np, cv2
from scipy import ndimage
from PIL import ImageFilter, ImageChops, ImageStat
from rembg import remove,new_session
os.environ.setdefault("OMP_NUM_THREADS","2")
R=Image.Resampling.LANCZOS
def title_box(t):
 d=ImageDraw.Draw(Image.new("RGB",(1,1)));b=d.multiline_textbbox((0,0),t,font=F,spacing=10)
 return [80,625-b[3]+b[1],80+b[2]-b[0],625]
def display_title(t):return t.replace("-\n","-").replace("\n"," ")

PICKS=json.loads("{\"special-directors\":[3,2,2],\"special-actors\":[3,3,5],\"specials-diretores-grandes-mestres\":[1,1,3],\"specials-diretores-cinema-contemporaneo\":[2,4,1],\"specials-atores-grandes-nomes\":[2,3,2],\"specials-direcao-de-fotografia\":[1,1,1],\"specials-compositores-de-cinema\":[1,1,1],\"specials-roteiristas\":[2,2,1]}")
ROWS=json.loads("[[\"special-directors\",\"Diretores\\nessenciais\",[161,140,107],[\"Christopher Nolan\",\"Denis Villeneuve\",\"Martin Scorsese\"]],[\"special-actors\",\"Atores em\\ndestaque\",[164,119,147],[\"Margot Robbie\",\"Leonardo DiCaprio\",\"Denzel Washington\"]],[\"specials-diretores-grandes-mestres\",\"Diretores\\ngrandes\\nmestres\",[179,152,120],[\"Alfred Hitchcock\",\"Stanley Kubrick\",\"Akira Kurosawa\"]],[\"specials-diretores-cinema-contemporaneo\",\"Diretores\\ncinema\\ncontemporâneo\",[119,159,152],[\"Guillermo del Toro\",\"Wes Anderson\",\"Alfonso Cuarón\"]],[\"specials-atores-grandes-nomes\",\"Atores\\ngrandes\\nnomes\",[114,152,177],[\"Meryl Streep\",\"Al Pacino\",\"Robert De Niro\"]],[\"specials-direcao-de-fotografia\",\"Direção de\\nfotografia\",[151,128,177],[\"Emmanuel Lubezki\",\"Roger Deakins\",\"Hoyte van Hoytema\"]],[\"specials-compositores-de-cinema\",\"Compositores\\nde cinema\",[122,152,181],[\"Hans Zimmer\",\"John Williams\",\"Ennio Morricone\"]],[\"specials-roteiristas\",\"Roteiristas\",[175,128,131],[\"Nora Ephron\",\"Aaron Sorkin\",\"Charlie Kaufman\"]]]")
OLD=json.loads((ROOT/"docs/specials-production/artwork.json").read_text())
OPTIONS=json.loads((ROOT/"docs/professional-portrait-source-review/sources.json").read_text())
CASCADE=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml")
def photo(p):
 for size in ("w780","w500"):
  try:
   data=m.download("https://image.tmdb.org/t/p/"+size+p)
   with Image.open(io.BytesIO(data)) as f:return f.convert("RGB")
  except RuntimeError:continue
 raise RuntimeError(p)
def facebox(img):
 g=cv2.cvtColor(np.asarray(img),cv2.COLOR_RGB2GRAY)
 found=CASCADE.detectMultiScale(g,scaleFactor=1.08,minNeighbors=4,minSize=(max(55,img.width//5),max(55,img.width//5)))
 valid=[(int(x),int(y),int(w),int(h)) for x,y,w,h in found if .16<img.width**-1*(x+w/2)<.84 and .14<img.height**-1*(y+h/2)<.70]
 if valid:return max(valid,key=lambda b:b[2]*b[3]),True
 return (round(img.width*.23),round(img.height*.14),round(img.width*.54),round(img.height*.43)),False
def quality_mask(p,s):
 mm=remove(p,session=s,only_mask=True,post_process_mask=False).convert("L")
 a=np.array(mm)
 return a,float(np.mean(a[-max(3,p.height//20):,p.width//3:2*p.width//3]>128))
def matte(p,session,face):
 a,base=quality_mask(p,session);a2,b2=quality_mask(p,human)
 # ISNet preserves head/hair; human segmentation independently restores
 # low-contrast clothing and body, starting only below the jaw.
 fx,fy,fw,fh=face
 y=np.mgrid[:p.height,:p.width][0]
 mix=np.clip((y-(fy+fh*.92))/max(20,p.height*.07),0,1)
 mixed=np.maximum(a,a2)
 a=np.round(a*(1-mix)+mixed*mix).astype("uint8")
 solid=a>125
 labels,n=ndimage.label(solid);sizes=np.bincount(labels.ravel());sizes[0]=0
 assert sizes.max()>0
 largest=labels==int(sizes.argmax());filled=ndimage.binary_fill_holes(largest)
 # Clothing spans between connected silhouette boundaries; fill internal matte
 # holes, preserving the exact source pixels instead of creating new material.
 for iy in range(round(fy+fh),p.height):
  covered=np.flatnonzero(filled[iy])
  if len(covered)>2:filled[iy,covered[0]:covered[-1]+1]=True
 inner=ndimage.binary_erosion(filled,iterations=2);near=ndimage.binary_dilation(filled,iterations=5)
 a=np.where(near,a,0);a[inner]=255
 a=ndimage.grey_erosion(a,size=(3,3));a[a<12]=0
 assert .08<np.mean(a>127)<.995
 return Image.fromarray(a.astype("uint8")),"isnet-general-use + u2net_human_seg"
def smooth(x):return np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def place(p,mask,face,target,side,safe):
 fx,fy,fw,fh=face;cx,cy,facew=target;scale=facew/fw
 # Face-sized alignment means no oversized person hides a neighbour.
 sw,sh=max(1,round(p.width*scale)),max(1,round(p.height*scale))
 p=p.resize((sw,sh),R).convert("RGBA");alpha=np.asarray(mask.resize((sw,sh),R),dtype=np.float32).copy()
 x=round(cx-(fx+fw/2)*scale);y=round(cy-(fy+fh/2)*scale)
 # Real source reaches lower canvas. Move down very slightly if the original
 # torso was cropped early; never create additional body pixels.
 if y+sh<720:y=720-sh
 # Remove only the visibly straight ends of the *clothing*, below the face.
 # Faces/hair are untouched; the outer portrait blends only at source crop edge.
 yy,xx=np.mgrid[:sh,:sw];start=(fy+fh)*scale
 vertical=smooth((yy-start)/max(24,sh*.12))
 # Side edges feather 30-48 px only below the chin; central subject is behind.
 left=smooth(xx/max(18,min(48,sw*.17)));right=smooth((sw-1-xx)/max(18,min(48,sw*.17)))
 if side=="left":edge=np.minimum(left,right)
 elif side=="right":edge=np.minimum(left,right)
 else:edge=np.minimum(left,right)
 alpha*=1-vertical*(1-edge)
 # A bounded left-to-right clothing-only transition protects the title gutter.
 global_x=x+xx
 trim=smooth((global_x-safe)/35)
 alpha*=1-vertical*(1-trim)
 # Ensure cutout source is opaque within visible face; any fade above is zero.
 p.putalpha(Image.fromarray(np.round(np.clip(alpha,0,255)).astype("uint8")))
 c=Image.new("RGBA",(W,H));c.alpha_composite(p,(x,y))
 a=c.getchannel("A");b=a.getbbox();assert b
 fb=[round(x+fx*scale),round(y+fy*scale),round(x+(fx+fw)*scale),round(y+(fy+fh)*scale)]
 return c,b,fb
def render(row,session):
 id,t,color,names=row;old=next(r for r in OLD if r["id"]==id);box=title_box(t);safe=max(690,box[2]+40)
 # Head spacing and bottom anchoring. Front left/right overlap only the central
 # torso, hiding the central photo's hard vertical crop without concealing faces.
 tx=max(805,safe+85);targets=[(tx,477,142),(978,415,175),(1156,479,140)]
 if tx>823:targets[0]=(tx,481,130)
 chosen=[];layers=[];boxes=[];faces=[]
 for i,(name,tag) in enumerate(zip(names,PICKS[id])):
  source=next(s for s in OPTIONS if s["folder_id"]==id and s["person"]==name and s["candidate"]==tag)
  p=photo(source["profile_path"]);p.thumbnail((900,1200),R);fb,detected=facebox(p)
  mask,model=matte(p,session,fb)
  layer,b,face=place(p,mask,fb,targets[i],("left","middle","right")[i],safe)
  layers.append(layer);boxes.append(list(b));faces.append(face)
  chosen.append(dict(source,matting_model=model,face_detection=detected,face_box=face,source_size=list(p.size)))
 # If a source side crop would touch text, the left gutter is confined below
 # the chin. Insist all detected faces remain separate.
 for i in range(2):assert faces[i][2]<=faces[i+1][0]+4,(id,faces)
 assert all(f[0]>=box[2]+24 for f in faces),(id,box,faces)
 im=background(color,(980,410)).convert("RGBA")
 for i in (1,0,2):im.alpha_composite(layers[i])
 # Center head is foreground even when neighbouring shoulders extend inward.
 head=layers[1].copy();ay=np.asarray(head.getchannel('A'),dtype=np.float32).copy();yy=np.arange(H)[:,None]
 ay*=1-smooth((yy-(faces[1][3]+12))/28);head.putalpha(Image.fromarray(np.round(ay).astype('uint8')));im.alpha_composite(head)
 im=im.convert("RGB");title(im,t);dest=OUT/(id+".webp");im.save(dest,quality=94,method=6)
 r=dict(old,sources=chosen,portrait_boxes=boxes,face_boxes=faces,title_box=box,title_rendered=True,display_title=t.replace("\n"," "),title_separator=False,matting_model="isnet-general-use + u2net_human_seg body fusion",title_to_art_horizontal_gap_px=min(b[0] for b in boxes)-box[2],sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),candidate_path=str(dest.relative_to(ROOT)))
 r["edge_treatment"]="No outlines; source crop transitions limited to lower clothes; opaque faces; full head separation; anchored to lower-right."
 print(id,faces,boxes,flush=True)
 return im,r
human=new_session("u2net_human_seg",providers=["CPUExecutionProvider"])
session=new_session("isnet-general-use",providers=["CPUExecutionProvider"])
items=[render(r,session) for r in ROWS]
for index in range(2):
 grid=Image.new("RGB",(2*640+3*10,2*360+3*10),(9,10,12))
 for i,(im,r) in enumerate(items[index*4:index*4+4]):grid.paste(im.resize((640,360),R),(10+i%2*650,10+i//2*370))
 grid.save(OUT/f"contact-{index+1}.jpg",quality=94,optimize=True)
for im,r in items:
 im.crop((665,200,1280,720)).save(OUT/(r["id"]+"-detail.jpg"),quality=95,optimize=True)
(OUT/"artwork.json").write_text(json.dumps([r for _,r in items],ensure_ascii=False,indent=2)+"\n")
