"""Cinema Brasileiro pilot: authentic film art and Brazil's actual Natural Earth outline."""
import importlib.util, json, math, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"])
DOC=ROOT/"docs/brazil-cinema-production";DOC.mkdir(parents=True,exist_ok=True)
OUT=ROOT/"covers/v2/cinema-brasileiro";OUT.mkdir(parents=True,exist_ok=True)
W,H=1280,720;FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf";F=ImageFont.truetype(FONT,68)
GEOMETRY=json.loads("{\"type\":\"Polygon\",\"coordinates\":[[[-53.373662,-33.768378],[-53.650544,-33.202004],[-53.209589,-32.727666],[-53.787952,-32.047243],[-54.572452,-31.494511],[-55.60151,-30.853879],[-55.973245,-30.883076],[-56.976026,-30.109686],[-57.625133,-30.216295],[-56.2909,-28.852761],[-55.162286,-27.881915],[-54.490725,-27.474757],[-53.648735,-26.923473],[-53.628349,-26.124865],[-54.13005,-25.547639],[-54.625291,-25.739255],[-54.428946,-25.162185],[-54.293476,-24.5708],[-54.29296,-24.021014],[-54.652834,-23.839578],[-55.027902,-24.001274],[-55.400747,-23.956935],[-55.517639,-23.571998],[-55.610683,-22.655619],[-55.797958,-22.35693],[-56.473317,-22.0863],[-56.88151,-22.282154],[-57.937156,-22.090176],[-57.870674,-20.732688],[-58.166392,-20.176701],[-57.853802,-19.969995],[-57.949997,-19.400004],[-57.676009,-18.96184],[-57.498371,-18.174188],[-57.734558,-17.552468],[-58.280804,-17.27171],[-58.388058,-16.877109],[-58.24122,-16.299573],[-60.15839,-16.258284],[-60.542966,-15.09391],[-60.251149,-15.077219],[-60.264326,-14.645979],[-60.459198,-14.354007],[-60.503304,-13.775955],[-61.084121,-13.479384],[-61.713204,-13.489202],[-62.127081,-13.198781],[-62.80306,-13.000653],[-63.196499,-12.627033],[-64.316353,-12.461978],[-65.402281,-11.56627],[-65.321899,-10.895872],[-65.444837,-10.511451],[-65.338435,-9.761988],[-66.646908,-9.931331],[-67.173801,-10.306812],[-68.048192,-10.712059],[-68.271254,-11.014521],[-68.786158,-11.03638],[-69.529678,-10.951734],[-70.093752,-11.123972],[-70.548686,-11.009147],[-70.481894,-9.490118],[-71.302412,-10.079436],[-72.184891,-10.053598],[-72.563033,-9.520194],[-73.226713,-9.462213],[-73.015383,-9.032833],[-73.571059,-8.424447],[-73.987235,-7.52383],[-73.723401,-7.340999],[-73.724487,-6.918595],[-73.120027,-6.629931],[-73.219711,-6.089189],[-72.964507,-5.741251],[-72.891928,-5.274561],[-71.748406,-4.593983],[-70.928843,-4.401591],[-70.794769,-4.251265],[-69.893635,-4.298187],[-69.444102,-1.556287],[-69.420486,-1.122619],[-69.577065,-0.549992],[-70.020656,-0.185156],[-70.015566,0.541414],[-69.452396,0.706159],[-69.252434,0.602651],[-69.218638,0.985677],[-69.804597,1.089081],[-69.816973,1.714805],[-67.868565,1.692455],[-67.53781,2.037163],[-67.259998,1.719999],[-67.065048,1.130112],[-66.876326,1.253361],[-66.325765,0.724452],[-65.548267,0.789254],[-65.354713,1.095282],[-64.611012,1.328731],[-64.199306,1.492855],[-64.083085,1.916369],[-63.368788,2.2009],[-63.422867,2.411068],[-64.269999,2.497006],[-64.408828,3.126786],[-64.368494,3.79721],[-64.816064,4.056445],[-64.628659,4.148481],[-63.888343,4.02053],[-63.093198,3.770571],[-62.804533,4.006965],[-62.08543,4.162124],[-60.966893,4.536468],[-60.601179,4.918098],[-60.733574,5.200277],[-60.213683,5.244486],[-59.980959,5.014061],[-60.111002,4.574967],[-59.767406,4.423503],[-59.53804,3.958803],[-59.815413,3.606499],[-59.974525,2.755233],[-59.718546,2.24963],[-59.646044,1.786894],[-59.030862,1.317698],[-58.540013,1.268088],[-58.429477,1.463942],[-58.11345,1.507195],[-57.660971,1.682585],[-57.335823,1.948538],[-56.782704,1.863711],[-56.539386,1.899523],[-55.995698,1.817667],[-55.9056,2.021996],[-56.073342,2.220795],[-55.973322,2.510364],[-55.569755,2.421506],[-55.097587,2.523748],[-54.524754,2.311849],[-54.088063,2.105557],[-53.778521,2.376703],[-53.554839,2.334897],[-53.418465,2.053389],[-52.939657,2.124858],[-52.556425,2.504705],[-52.249338,3.241094],[-51.657797,4.156232],[-51.317146,4.203491],[-51.069771,3.650398],[-50.508875,1.901564],[-49.974076,1.736483],[-49.947101,1.04619],[-50.699251,0.222984],[-50.388211,-0.078445],[-48.620567,-0.235489],[-48.584497,-1.237805],[-47.824956,-0.581618],[-46.566584,-0.941028],[-44.905703,-1.55174],[-44.417619,-2.13775],[-44.581589,-2.691308],[-43.418791,-2.38311],[-41.472657,-2.912018],[-39.978665,-2.873054],[-38.500383,-3.700652],[-37.223252,-4.820946],[-36.452937,-5.109404],[-35.597796,-5.149504],[-35.235389,-5.464937],[-34.89603,-6.738193],[-34.729993,-7.343221],[-35.128212,-8.996401],[-35.636967,-9.649282],[-37.046519,-11.040721],[-37.683612,-12.171195],[-38.423877,-13.038119],[-38.673887,-13.057652],[-38.953276,-13.79337],[-38.882298,-15.667054],[-39.161092,-17.208407],[-39.267339,-17.867746],[-39.583521,-18.262296],[-39.760823,-19.599113],[-40.774741,-20.904512],[-40.944756,-21.937317],[-41.754164,-22.370676],[-41.988284,-22.97007],[-43.074704,-22.967693],[-44.647812,-23.351959],[-45.352136,-23.796842],[-46.472093,-24.088969],[-47.648972,-24.885199],[-48.495458,-25.877025],[-48.641005,-26.623698],[-48.474736,-27.175912],[-48.66152,-28.186135],[-48.888457,-28.674115],[-49.587329,-29.224469],[-50.696874,-30.984465],[-51.576226,-31.777698],[-52.256081,-32.24537],[-52.7121,-33.196578],[-53.373662,-33.768378]]]}")
MAP_SOURCE={"dataset":"Natural Earth 1:110m admin 0 countries","source_url":"https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_admin_0_countries.geojson","blob_sha":"1e6ab74c7042f97013be69ceec798be8e1aff27d","feature":"Brazil"}
ROWS=[
 ("cinema","Cinema\nbrasileiro",(157,160,91),[("movie","Central do Brasil",1998),("movie","Central Station",1998)]),
 ("comedia","Comédia\nbrasileira",(190,127,81),[("movie","Minha Mãe é uma Peça: O Filme",2013),("movie","Minha Mãe é uma Peça",2013),("movie","Minha Mãe é uma Peça 2",2016)]),
 ("animacao","Animação\nbrasileira",(105,160,174),[("movie","O Menino e o Mundo",2014),("movie","O Menino e o Mundo",2013),("movie","Boy & the World",2014),("movie","Uma História de Amor e Fúria",2013)])
]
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

def map_polygon():
 ring=GEOMETRY["coordinates"][0]
 vals=[(lon*math.cos(math.radians(-14)), -lat) for lon,lat in ring]
 x0=min(x for x,y in vals);x1=max(x for x,y in vals);y0=min(y for x,y in vals);y1=max(y for x,y in vals)
 scale=min(480/(x1-x0),490/(y1-y0))
 return [(round(978+(x-(x0+x1)/2)*scale),round(316+(y-(y0+y1)/2)*scale)) for x,y in vals]
def map_art(t,photo,color,cx=.5):
 im=background(color,(980,300));pts=map_polygon()
 x0,y0=min(x for x,y in pts),min(y for x,y in pts);x1,y1=max(x for x,y in pts)+1,max(y for x,y in pts)+1
 art=ImageOps.fit(photo,(x1-x0,y1-y0),Image.Resampling.LANCZOS,centering=(cx,.46))
 mask=Image.new("L",(x1-x0,y1-y0));ImageDraw.Draw(mask).polygon([(x-x0,y-y0) for x,y in pts],fill=255)
 im.paste(art,(x0,y0),mask)
 ImageDraw.Draw(im).line(pts+[pts[0]],fill=accent(color,.9),width=3,joint="curve")
 title(im,t);return im
def poster(t,photo,color):
 im=background(color,(960,310));art=ImageOps.fit(photo,(608,720),Image.Resampling.LANCZOS,centering=(.53,.47))
 # A rounded, open graphic cut reminiscent of modernist poster geometry;
 # no TV casing, image remains at full brightness.
 mask=Image.new("L",art.size);d=ImageDraw.Draw(mask)
 d.rounded_rectangle((0,44,710,676),radius=190,fill=255)
 d.rectangle((315,44,607,676),fill=255)
 im.paste(art,(672,0),mask)
 d=ImageDraw.Draw(im);d.arc((652,44,1028,420),180,270,fill=accent(color,.78),width=5);d.arc((652,300,1028,676),90,180,fill=accent(color,.78),width=5)
 title(im,t);return im
def graphic_map(t,photo,color):
 im=background(color,(980,300));pts=map_polygon();d=ImageDraw.Draw(im)
 fill=tuple(round(c*.24+13) for c in color)
 d.polygon(pts,fill=fill);d.line(pts+[pts[0]],fill=accent(color,.88),width=4,joint="curve")
 title(im,t);return im

import collections, concurrent.futures, copy, hashlib
PREFIX="https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/"
def read(path):return json.loads((ROOT/path).read_text())
def write(path,data):(ROOT/path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
SELECTION=json.loads("{\"special-brazil\":\"1-1\",\"brazil-cinema-contemporaneo\":\"1-2\",\"brazil-classicos-brasileiros\":\"1-3\",\"brazil-comedia-brasileira\":\"1-1\",\"brazil-drama-brasileiro\":\"1-2\",\"brazil-crime-e-suspense-brasileiro\":\"2-2\",\"brazil-documentarios-brasileiros\":\"2-2\",\"brazil-series-brasileiras\":\"1-3\",\"brazil-novelas-brasileiras\":\"3-1\",\"brazil-animacao-brasileira\":\"1-1\",\"brazil-programas-brasileiros\":\"1-2\",\"brazil-cinema-de-outros-tempos\":\"3-1\"}")
candidates=read("docs/brazil-cinema-candidates/candidates.json")
chosen={r["id"]:r for r in candidates if SELECTION.get(r["id"])==r["candidate"]}
assert len(chosen)==12
cfg=read("config/collections-v2.json");before=copy.deepcopy(cfg);status=read("config/collections-v2-cover-status.json")
hub=next(h for h in cfg if h["id"]=="hub-brazil")
assert {f["id"] for f in hub["folders"]}==set(chosen)
def produce(f):
 id=f["id"];r=chosen[id];t="\n".join(r["title_lines"]);color=tuple(r["palette"]);src=r["source"]
 assert t.replace("\n"," ")==f["title"]==r["title"]
 photo=api.art(src["backdrop_path"])
 im=map_art(t,photo,color,r["centering_x"])
 p=OUT/f"{id}-v2-brasil-em-cena.webp";im.save(p,quality=92,method=6)
 d=ImageDraw.Draw(im);b=d.multiline_textbbox((0,0),t,font=F,spacing=10)
 title_box=[80,625-(b[3]-b[1]),80+b[2]-b[0],625]
 pts=map_polygon();gap=min(x for x,y in pts)-title_box[2];assert gap>=50,(id,gap)
 path=str(p.relative_to(ROOT))
 manifest={"id":id,"title":f["title"],"path":path,"kind":"brazilian-screen-art","layout":"brasil-em-cena","font_px":68,"dimensions":[W,H],"map_source":MAP_SOURCE,"map_box":[min(x for x,y in pts),min(y for x,y in pts),max(x for x,y in pts),max(y for x,y in pts)],"palette":"#"+"".join(f"{v:02x}" for v in color),"source":src,"reviewed_candidate":r["candidate"],"centering_x":r["centering_x"],"title_box":title_box,"title_to_art_horizontal_gap_px":gap,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
 return manifest,im
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex: rendered=list(ex.map(produce,hub["folders"]))
manifest=[r for r,_ in rendered];imgs=[im for _,im in rendered]
for f,r in zip(hub["folders"],manifest):
 f["coverImageUrl"]=PREFIX+r["path"];f["hideTitle"]=True
 row=next(x for x in status if x["folder_id"]==f["id"]);assert row["title"]==f["title"];row.update(status="approved",url=f["coverImageUrl"])
def strip(data):
 data=copy.deepcopy(data)
 for h in data:
  for f in h["folders"]:
   f.pop("coverImageUrl",None);f.pop("hideTitle",None)
 return data
assert strip(cfg)==strip(before)
assert len(manifest)==len({r["source"]["backdrop_path"] for r in manifest})==len({r["palette"] for r in manifest})==12
summary={"total":len(status),"counts":dict(collections.Counter(r["status"] for r in status)),"sections":[{"id":h["id"],"title":h["title"],"counts":dict(collections.Counter(r["status"] for r in status if r["section_id"]==h["id"]))} for h in cfg]}
assert summary["total"]==337 and summary["counts"]["approved"]==303
write("config/collections-v2.json",cfg);write("config/collections-v2-cover-status.json",status);write("config/collections-v2-cover-summary.json",summary)
write("docs/brazil-cinema-production/artwork.json",manifest)
for j in range(3):
 panel=Image.new("RGB",(2*480+3*10,2*270+3*10),(9,10,12))
 for i,im in enumerate(imgs[j*4:j*4+4]):panel.paste(im.resize((480,270),Image.Resampling.LANCZOS),(10+i%2*490,10+i//2*280))
 panel.save(DOC/f"contact-{j+1}.jpg",quality=92,optimize=True)
(DOC/"README.md").write_text("# Cinema Brasileiro — Brasil em cena aprovado\n\n12 capas, artes reais TMDB recortadas no contorno geográfico Natural Earth. Fonte 68 px, acentos suaves distintos e recortes visualmente revisados. Taxonomia e fontes preservadas.\n")
