"""Produce approved graphic covers for all 12 Programas de TV folders."""
import collections, copy, hashlib, itertools, json, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
W,H=1280,720
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
F=ImageFont.truetype(FONT,68)
DOC=ROOT/"docs/tv-programs-production"
OUT=ROOT/"covers/v2/programas-tv"
DOC.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
PREFIX="https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/"
RULES={
"tv-food-network":("culinaria",(187,125,73),"Culinária e\ngastronomia"),
"tv-hgtv-homes":("casas",(116,157,130),"Casas e\nreformas"),
"tv-travel-cultures":("viagens",(92,152,172),None),
"tv-survival-adventure":("sobrevivencia",(164,154,85),None),
"tv-cars-machines":("carros",(142,150,168),None),
"tv-auctions-restoration":("leiloes",(178,143,105),None),
"tv-competitions-talents":("talentos",(140,131,210),"Competições\ne talentos"),
"tv-game-shows":("games",(99,175,163),None),
"tv-talk-late-night":("entrevistas",(123,143,190),None),
"tv-standup-live-comedy":("standup",(193,156,91),None),
"tv-programs-reality-shows":("reality",(177,116,150),None),
"tv-programs-relacionamentos-e-encontros":("relacionamentos",(191,116,118),None)
}
def background(color,center=(1010,250)):
 small=Image.new("RGB",(160,90)); pixels=[]
 for y in range(90):
  for x in range(160):
   r=((x*8-center[0])/640)**2+((y*8-center[1])/520)**2
   g=math.exp(-2*r)*.18
   pixels.append(tuple(round(b+g*c) for b,c in zip((15,16,19),color)))
 small.putdata(pixels)
 return small.resize((W,H),Image.Resampling.BICUBIC)
def title(im,t,base=625,max_width=590):
 d=ImageDraw.Draw(im)
 b=d.multiline_textbbox((0,0),t,font=F,spacing=10)
 assert b[2]-b[0]<=max_width,(t,b)
 d.multiline_text((80-b[0],base-b[3]),t,font=F,spacing=10,fill=(246,244,241))
 # The right-hand artwork begins at x=680 or later; typography stays clear.
def accent(color,k=.9):return tuple(round(c*k) for c in color)

def graphic(title_s,photo,color,kind):
 im=background(color,(980,320))
 layer=Image.new('RGBA',(W,H)) if kind=='relacionamentos' else im
 d=ImageDraw.Draw(layer)
 c=accent(color,.95); faint=accent(color,.38)
 # Clean pictograms rather than a TV-shaped container.
 d.arc((749,110,1195,556),204,349,fill=faint,width=3)
 d.arc((749,110,1195,556),24,169,fill=faint,width=3)
 if kind=="culinaria":
  d.arc((810,191,1130,480),180,360,fill=c,width=15)
  d.line((810,336,1130,336),fill=c,width=15)
  d.ellipse((954,171,986,203),outline=c,width=8)
  d.rounded_rectangle((795,352,1145,373),10,fill=c)
  d.arc((868,235,1050,388),197,259,fill=faint,width=6)
 elif kind=="casas":
  d.line([(819,325),(971,194),(1123,325)],fill=c,width=16,joint="curve")
  d.line([(855,306),(855,460),(1087,460),(1087,306)],fill=c,width=15,joint="curve")
  d.rounded_rectangle((950,365,996,459),5,outline=c,width=10)
  d.rectangle((880,330,925,373),outline=c,width=8)
  d.rectangle((1017,330,1062,373),outline=c,width=8)
 elif kind=="talentos":
  d.rounded_rectangle((926,155,1024,350),49,outline=c,width=15)
  for y in (204,234,264):d.line((944,y,1006,y),fill=faint,width=6)
  d.arc((891,215,1059,399),0,180,fill=c,width=14)
  d.line((975,399,975,465),fill=c,width=14)
  d.rounded_rectangle((917,461,1033,477),8,fill=c)
 elif kind=="viagens":
  d.ellipse((829,189,1115,475),outline=c,width=13)
  d.ellipse((891,189,1053,475),outline=faint,width=7)
  d.line((829,332,1115,332),fill=c,width=9)
  d.arc((831,252,1113,412),180,360,fill=faint,width=7)
  d.arc((831,252,1113,412),0,180,fill=faint,width=7)
  # Small directional route across the globe.
  d.line([(887,392),(967,275),(1066,234)],fill=c,width=13,joint="curve")
  d.polygon([(1066,234),(1032,280),(1017,240)],fill=c)
 elif kind=="sobrevivencia":
  d.line([(803,445),(909,270),(957,340),(1027,196),(1140,445),(803,445)],fill=c,width=14,joint="curve")
  d.line([(987,278),(1027,196),(1065,279),(1033,260),(1009,288)],fill=c,width=9,joint="curve")
  d.ellipse((848,193,901,246),outline=faint,width=8)
 elif kind=="carros":
  d.rounded_rectangle((816,310,1127,410),25,outline=c,width=14)
  d.line([(849,310),(884,245),(1057,245),(1094,310)],fill=c,width=14,joint="curve")
  d.line((849,320,1094,320),fill=c,width=8)
  d.ellipse((853,387,918,452),fill=(23,25,28),outline=c,width=12)
  d.ellipse((1025,387,1090,452),fill=(23,25,28),outline=c,width=12)
  d.line((836,353,880,353),fill=faint,width=11)
  d.line((1066,353,1109,353),fill=faint,width=11)
 elif kind=="leiloes":
  # Gavel and sounding block, with an understated diagonal handle.
  g=Image.new("RGBA",(220,290));gd=ImageDraw.Draw(g)
  gd.rounded_rectangle((29,16,190,95),16,outline=c,width=13)
  gd.line((49,16,49,95),fill=faint,width=6);gd.line((170,16,170,95),fill=faint,width=6)
  gd.rounded_rectangle((96,95,124,257),14,fill=c)
  g=g.rotate(-38,resample=Image.Resampling.BICUBIC,expand=True)
  im.paste(g,(802,140),g)
  d=ImageDraw.Draw(im)
  d.rounded_rectangle((900,432,1128,459),11,outline=c,width=9)
  d.line((929,420,1098,420),fill=faint,width=7)
 elif kind=="games":
  d.rounded_rectangle((828,212,1110,432),26,outline=c,width=13)
  d.line((851,385,1087,385),fill=faint,width=7)
  q=ImageFont.truetype(FONT,130)
  d.text((970,303),"?",font=q,fill=c,anchor="mm")
  d.rounded_rectangle((903,452,1035,466),6,fill=c)
 elif kind=="entrevistas":
  d.rounded_rectangle((811,210,1037,355),26,outline=c,width=13)
  d.line([(847,352),(827,389),(893,355)],fill=c,width=12,joint="curve")
  d.rounded_rectangle((958,339,1134,465),24,outline=c,width=12)
  d.line([(1092,464),(1123,492),(1118,459)],fill=c,width=10,joint="curve")
  for x in (859,906,953):d.ellipse((x,276,x+15,291),fill=c)
  for x in (990,1033,1076):d.ellipse((x,398,x+13,411),fill=faint)
 elif kind=="standup":
  # Stage spotlight, not a second isolated podcast microphone.
  d.polygon([(940,155),(1002,155),(1109,430),(833,430)],outline=faint,width=6)
  d.rounded_rectangle((938,152,1005,185),8,fill=c)
  d.rounded_rectangle((949,263,993,342),22,outline=c,width=9)
  d.arc((931,292,1011,367),0,180,fill=c,width=9)
  d.line((971,367,971,419),fill=c,width=10)
  d.line((948,419,994,419),fill=c,width=10)
  d.ellipse((828,429,1114,480),outline=c,width=10)
 elif kind=="reality":
  # Open eye motif for observation and unscripted life.
  d.arc((812,218,1132,452),195,345,fill=c,width=15)
  d.arc((812,218,1132,452),15,165,fill=c,width=15)
  d.ellipse((924,285,1020,381),outline=c,width=13)
  d.ellipse((953,314,991,352),fill=c)
  d.line((972,191,972,215),fill=faint,width=8)
  d.line((851,223,870,247),fill=faint,width=8)
  d.line((1093,223,1074,247),fill=faint,width=8)
 elif kind=="relacionamentos":
  points=[]
  for i in range(241):
   a=2*math.pi*i/240
   x=16*math.sin(a)**3
   y=13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a)
   points.append((972+8.4*x,319-8.4*y))
  d.line(points,fill=c,width=13,joint="curve")
  d.line([(836,470),(900,470)],fill=faint,width=7)
  d.line([(1044,470),(1108,470)],fill=faint,width=7)
 else:raise ValueError(kind)
 if kind=='relacionamentos':
  icon=layer.crop((747,108,1198,559)).resize((370,370),Image.Resampling.LANCZOS)
  im.paste(icon,(825,149),icon)
 title(im,title_s,max_width=665 if kind=='relacionamentos' else 590)
 return im

def wrap(s):
 if s=='Relacionamentos e encontros':return 'Relacionamentos\ne encontros'
 d=ImageDraw.Draw(Image.new("RGB",(1,1))); words=s.split()
 for n in range(1,len(words)+1):
  valid=[]
  for cuts in itertools.combinations(range(1,len(words)),n-1):
   p=(0,*cuts,len(words)); lines=[" ".join(words[a:b]) for a,b in zip(p,p[1:])]
   widths=[d.textlength(line,font=F) for line in lines]
   if max(widths)<=580:valid.append((max(widths)-min(widths),max(widths),lines))
  if valid:return "\n".join(min(valid)[2])
 raise ValueError(s)
def read(p):return json.loads((ROOT/p).read_text())
def write(p,data):(ROOT/p).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
cfg=read("config/collections-v2.json");before=copy.deepcopy(cfg)
oldstatus=read("config/collections-v2-cover-status.json")
hub=next(h for h in cfg if h["id"]=="hub-tv-programs")
assert len(hub["folders"])==12 and set(RULES)=={f["id"] for f in hub["folders"]}
rows=[];imgs=[]
for folder in hub["folders"]:
 id=folder["id"];name=folder["title"];kind,color,fixed=RULES[id];t=fixed or wrap(name)
 assert t.replace("\n"," ")==name
 im=graphic(t,None,color,kind)
 p=OUT/f"{id}-v2-graphic.webp";im.save(p,quality=92,method=6)
 # Three approved samples must exactly match the pilot's pixels/encoding.
 if fixed:
  pilot=ROOT/"docs/tv-programs-pilot"/f"02-grafico-{kind}.webp"
  assert p.read_bytes()==pilot.read_bytes(),id
 path=str(p.relative_to(ROOT))
 d=ImageDraw.Draw(im);b=d.multiline_textbbox((0,0),t,font=F,spacing=10)
 title_box=[80,625-(b[3]-b[1]),80+b[2]-b[0],625]
 gap=(825 if kind=='relacionamentos' else 749)-title_box[2];assert gap>=72,(id,gap)
 rows.append({"id":id,"title":name,"path":path,"kind":"pictogram","layout":"tv-programs-graphic","font_px":68,"dimensions":[1280,720],"palette":"#"+"".join(f"{c:02x}" for c in color),"symbol":kind,"title_box":title_box,"title_to_art_horizontal_gap_px":gap,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
 imgs.append(im)
 folder["coverImageUrl"]=PREFIX+path;folder["hideTitle"]=True;folder["tileShape"]="LANDSCAPE" if folder.get("tileShape")=="LANDSCAPE" else folder.get("tileShape")
 # Preserve the tile shape already present in this configuration.
 prior=next(f for h in before if h["id"]=="hub-tv-programs" for f in h["folders"] if f["id"]==id)
 if "tileShape" not in prior:folder.pop("tileShape",None)
 for row in oldstatus:
  if row["folder_id"]==id:row.update(status="approved",url=folder["coverImageUrl"])
# All non-cover fields, hubs, queries and ordering are immutable.
def structure(data):
 data=copy.deepcopy(data)
 for h in data:
  for f in h["folders"]:
   for k in ("coverImageUrl","hideTitle","tileShape"):f.pop(k,None)
 return data
assert structure(cfg)==structure(before)
assert len(rows)==12 and len({r["palette"] for r in rows})==12
write("config/collections-v2.json",cfg);write("config/collections-v2-cover-status.json",oldstatus)
summary={"total":len(oldstatus),"counts":dict(collections.Counter(r["status"] for r in oldstatus)),"sections":[{"id":h["id"],"title":h["title"],"counts":dict(collections.Counter(r["status"] for r in oldstatus if r["section_id"]==h["id"]))} for h in cfg]}
assert summary["total"]==337 and summary["counts"].get("approved")==224
write("config/collections-v2-cover-summary.json",summary);write("docs/tv-programs-production/artwork.json",rows)
for j in range(2):
 panel=Image.new("RGB",(2*480+3*10,3*270+4*10),(9,10,12))
 for k,im in enumerate(imgs[j*6:j*6+6]):panel.paste(im.resize((480,270),Image.Resampling.LANCZOS),(10+(k%2)*490,10+(k//2)*280))
 panel.save(DOC/f"contact-{j+1}.jpg",quality=92,optimize=True)
(DOC/"README.md").write_text("# Programas de TV — produção aprovada\n\n12 capas gráficas, 12 pictogramas distintos e acentos cromáticos exclusivos. 3 amostras exatamente iguais ao piloto aprovado. Fonte 68 px, 1280 × 720, WebP. Sem fotos ou marcas. Somente vínculos de capas foram atualizados; catálogo e fontes preservados.\n")
