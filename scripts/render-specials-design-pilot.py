"""Cinema Brasileiro pilot: authentic film art and Brazil's actual Natural Earth outline."""
import importlib.util, json, math, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("moods",ROOT/"scripts/render-moods-tmdb.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
api=m.TMDB(os.environ["TMDB_API_KEY"])
OUT=ROOT/"docs/specials-design-pilot";OUT.mkdir(parents=True,exist_ok=True)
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
GEO=json.loads("{\"France\":{\"type\":\"MultiPolygon\",\"coordinates\":[[[[-51.657797,4.156232],[-52.249338,3.241094],[-52.556425,2.504705],[-52.939657,2.124858],[-53.418465,2.053389],[-53.554839,2.334897],[-53.778521,2.376703],[-54.088063,2.105557],[-54.524754,2.311849],[-54.269705,2.732392],[-54.181726,3.18978],[-54.006931,3.620038],[-54.399542,4.212611],[-54.478633,4.896756],[-53.958045,5.756548],[-53.618453,5.646529],[-52.882141,5.409851],[-51.823343,4.565768],[-51.657797,4.156232]]],[[[6.18632,49.463803],[6.65823,49.201958],[8.099279,49.017784],[7.593676,48.333019],[7.466759,47.620582],[7.192202,47.449766],[6.736571,47.541801],[6.768714,47.287708],[6.037389,46.725779],[6.022609,46.27299],[6.5001,46.429673],[6.843593,45.991147],[6.802355,45.70858],[7.096652,45.333099],[6.749955,45.028518],[7.007562,44.254767],[7.549596,44.127901],[7.435185,43.693845],[6.529245,43.128892],[4.556963,43.399651],[3.100411,43.075201],[2.985999,42.473015],[1.826793,42.343385],[0.701591,42.795734],[0.338047,42.579546],[-1.502771,43.034014],[-1.901351,43.422802],[-1.384225,44.02261],[-1.193798,46.014918],[-2.225724,47.064363],[-2.963276,47.570327],[-4.491555,47.954954],[-4.59235,48.68416],[-3.295814,48.901692],[-1.616511,48.644421],[-1.933494,49.776342],[-0.989469,49.347376],[1.338761,50.127173],[1.639001,50.946606],[2.513573,51.148506],[2.658422,50.796848],[3.123252,50.780363],[3.588184,50.378992],[4.286023,49.907497],[4.799222,49.985373],[5.674052,49.529484],[5.897759,49.442667],[6.18632,49.463803]]],[[[8.746009,42.628122],[9.390001,43.009985],[9.560016,42.152492],[9.229752,41.380007],[8.775723,41.583612],[8.544213,42.256517],[8.746009,42.628122]]]]},\"Mexico\":{\"type\":\"Polygon\",\"coordinates\":[[[-117.12776,32.53534],[-115.99135,32.61239],[-114.72139,32.72083],[-114.815,32.52528],[-113.30498,32.03914],[-111.02361,31.33472],[-109.035,31.34194],[-108.24194,31.34222],[-108.24,31.754854],[-106.50759,31.75452],[-106.1429,31.39995],[-105.63159,31.08383],[-105.03737,30.64402],[-104.70575,30.12173],[-104.45697,29.57196],[-103.94,29.27],[-103.11,28.97],[-102.48,29.76],[-101.6624,29.7793],[-100.9576,29.38071],[-100.45584,28.69612],[-100.11,28.11],[-99.52,27.54],[-99.3,26.84],[-99.02,26.37],[-98.24,26.06],[-97.53,25.84],[-97.140008,25.869997],[-97.528072,24.992144],[-97.702946,24.272343],[-97.776042,22.93258],[-97.872367,22.444212],[-97.699044,21.898689],[-97.38896,21.411019],[-97.189333,20.635433],[-96.525576,19.890931],[-96.292127,19.320371],[-95.900885,18.828024],[-94.839063,18.562717],[-94.42573,18.144371],[-93.548651,18.423837],[-92.786114,18.524839],[-92.037348,18.704569],[-91.407903,18.876083],[-90.77187,19.28412],[-90.53359,19.867418],[-90.451476,20.707522],[-90.278618,20.999855],[-89.601321,21.261726],[-88.543866,21.493675],[-87.658417,21.458846],[-87.05189,21.543543],[-86.811982,21.331515],[-86.845908,20.849865],[-87.383291,20.255405],[-87.621054,19.646553],[-87.43675,19.472403],[-87.58656,19.04013],[-87.837191,18.259816],[-88.090664,18.516648],[-88.300031,18.499982],[-88.490123,18.486831],[-88.848344,17.883198],[-89.029857,18.001511],[-89.150909,17.955468],[-89.14308,17.808319],[-90.067934,17.819326],[-91.00152,17.817595],[-91.002269,17.254658],[-91.453921,17.252177],[-91.08167,16.918477],[-90.711822,16.687483],[-90.600847,16.470778],[-90.438867,16.41011],[-90.464473,16.069562],[-91.74796,16.066565],[-92.229249,15.251447],[-92.087216,15.064585],[-92.20323,14.830103],[-92.22775,14.538829],[-93.359464,15.61543],[-93.875169,15.940164],[-94.691656,16.200975],[-95.250227,16.128318],[-96.053382,15.752088],[-96.557434,15.653515],[-97.263592,15.917065],[-98.01303,16.107312],[-98.947676,16.566043],[-99.697397,16.706164],[-100.829499,17.171071],[-101.666089,17.649026],[-101.918528,17.91609],[-102.478132,17.975751],[-103.50099,18.292295],[-103.917527,18.748572],[-104.99201,19.316134],[-105.493038,19.946767],[-105.731396,20.434102],[-105.397773,20.531719],[-105.500661,20.816895],[-105.270752,21.076285],[-105.265817,21.422104],[-105.603161,21.871146],[-105.693414,22.26908],[-106.028716,22.773752],[-106.90998,23.767774],[-107.915449,24.548915],[-108.401905,25.172314],[-109.260199,25.580609],[-109.444089,25.824884],[-109.291644,26.442934],[-109.801458,26.676176],[-110.391732,27.162115],[-110.641019,27.859876],[-111.178919,27.941241],[-111.759607,28.467953],[-112.228235,28.954409],[-112.271824,29.266844],[-112.809594,30.021114],[-113.163811,30.786881],[-113.148669,31.170966],[-113.871881,31.567608],[-114.205737,31.524045],[-114.776451,31.799532],[-114.9367,31.393485],[-114.771232,30.913617],[-114.673899,30.162681],[-114.330974,29.750432],[-113.588875,29.061611],[-113.424053,28.826174],[-113.271969,28.754783],[-113.140039,28.411289],[-112.962298,28.42519],[-112.761587,27.780217],[-112.457911,27.525814],[-112.244952,27.171727],[-111.616489,26.662817],[-111.284675,25.73259],[-110.987819,25.294606],[-110.710007,24.826004],[-110.655049,24.298595],[-110.172856,24.265548],[-109.771847,23.811183],[-109.409104,23.364672],[-109.433392,23.185588],[-109.854219,22.818272],[-110.031392,22.823078],[-110.295071,23.430973],[-110.949501,24.000964],[-111.670568,24.484423],[-112.182036,24.738413],[-112.148989,25.470125],[-112.300711,26.012004],[-112.777297,26.32196],[-113.464671,26.768186],[-113.59673,26.63946],[-113.848937,26.900064],[-114.465747,27.14209],[-115.055142,27.722727],[-114.982253,27.7982],[-114.570366,27.741485],[-114.199329,28.115003],[-114.162018,28.566112],[-114.931842,29.279479],[-115.518654,29.556362],[-115.887365,30.180794],[-116.25835,30.836464],[-116.721526,31.635744],[-117.12776,32.53534]]]},\"Norway\":{\"type\":\"MultiPolygon\",\"coordinates\":[[[[15.14282,79.67431],[15.52255,80.01608],[16.99085,80.05086],[18.25183,79.70175],[21.54383,78.95611],[19.02737,78.5626],[18.47172,77.82669],[17.59441,77.63796],[17.1182,76.80941],[15.91315,76.77045],[13.76259,77.38035],[14.66956,77.73565],[13.1706,78.02493],[11.22231,78.8693],[10.44453,79.65239],[13.17077,80.01046],[13.71852,79.66039],[15.14282,79.67431]]],[[[31.101042,69.558101],[29.39955,69.15692],[28.59193,69.064777],[29.015573,69.766491],[27.732292,70.164193],[26.179622,69.825299],[25.689213,69.092114],[24.735679,68.649557],[23.66205,68.891247],[22.356238,68.841741],[21.244936,69.370443],[20.645593,69.106247],[20.025269,69.065139],[19.87856,68.407194],[17.993868,68.567391],[17.729182,68.010552],[16.768879,68.013937],[16.108712,67.302456],[15.108411,66.193867],[13.55569,64.787028],[13.919905,64.445421],[13.571916,64.049114],[12.579935,64.066219],[11.930569,63.128318],[11.992064,61.800362],[12.631147,61.293572],[12.300366,60.117933],[11.468272,59.432393],[11.027369,58.856149],[10.356557,59.469807],[8.382,58.313288],[7.048748,58.078884],[5.665835,58.588155],[5.308234,59.663232],[4.992078,61.970998],[5.9129,62.614473],[8.553411,63.454008],[10.527709,64.486038],[12.358347,65.879726],[14.761146,67.810642],[16.435927,68.563205],[19.184028,69.817444],[21.378416,70.255169],[23.023742,70.202072],[24.546543,71.030497],[26.37005,70.986262],[28.165547,71.185474],[31.293418,70.453788],[30.005435,70.186259],[31.101042,69.558101]]],[[[27.407506,80.056406],[25.924651,79.517834],[23.024466,79.400012],[20.075188,79.566823],[19.897266,79.842362],[18.462264,79.85988],[17.368015,80.318896],[20.455992,80.598156],[21.907945,80.357679],[22.919253,80.657144],[25.447625,80.40734],[27.407506,80.056406]]],[[[24.72412,77.85385],[22.49032,77.44493],[20.72601,77.67704],[21.41611,77.93504],[20.8119,78.25463],[22.88426,78.45494],[23.28134,78.07954],[24.72412,77.85385]]]]},\"Sweden\":{\"type\":\"Polygon\",\"coordinates\":[[[11.027369,58.856149],[11.468272,59.432393],[12.300366,60.117933],[12.631147,61.293572],[11.992064,61.800362],[11.930569,63.128318],[12.579935,64.066219],[13.571916,64.049114],[13.919905,64.445421],[13.55569,64.787028],[15.108411,66.193867],[16.108712,67.302456],[16.768879,68.013937],[17.729182,68.010552],[17.993868,68.567391],[19.87856,68.407194],[20.025269,69.065139],[20.645593,69.106247],[21.978535,68.616846],[23.539473,67.936009],[23.56588,66.396051],[23.903379,66.006927],[22.183173,65.723741],[21.213517,65.026005],[21.369631,64.413588],[19.778876,63.609554],[17.847779,62.7494],[17.119555,61.341166],[17.831346,60.636583],[18.787722,60.081914],[17.869225,58.953766],[16.829185,58.719827],[16.44771,57.041118],[15.879786,56.104302],[14.666681,56.200885],[14.100721,55.407781],[12.942911,55.361737],[12.625101,56.30708],[11.787942,57.441817],[11.027369,58.856149]]]},\"Finland\":{\"type\":\"Polygon\",\"coordinates\":[[[28.59193,69.064777],[28.445944,68.364613],[29.977426,67.698297],[29.054589,66.944286],[30.21765,65.80598],[29.54443,64.948672],[30.444685,64.204453],[30.035872,63.552814],[31.516092,62.867687],[31.139991,62.357693],[30.211107,61.780028],[28.07,60.50352],[28.070002,60.503519],[28.069998,60.503517],[26.255173,60.423961],[24.496624,60.057316],[22.869695,59.846373],[22.290764,60.391921],[21.322244,60.72017],[21.544866,61.705329],[21.059211,62.607393],[21.536029,63.189735],[22.442744,63.81781],[24.730512,64.902344],[25.398068,65.111427],[25.294043,65.534346],[23.903379,66.006927],[23.56588,66.396051],[23.539473,67.936009],[21.978535,68.616846],[20.645593,69.106247],[21.244936,69.370443],[22.356238,68.841741],[23.66205,68.891247],[24.735679,68.649557],[25.689213,69.092114],[26.179622,69.825299],[27.732292,70.164193],[29.015573,69.766491],[28.59193,69.064777]]]},\"Denmark\":{\"type\":\"MultiPolygon\",\"coordinates\":[[[[9.921906,54.983104],[9.282049,54.830865],[8.526229,54.962744],[8.120311,55.517723],[8.089977,56.540012],[8.256582,56.809969],[8.543438,57.110003],[9.424469,57.172066],[9.775559,57.447941],[10.580006,57.730017],[10.546106,57.215733],[10.25,56.890016],[10.369993,56.609982],[10.912182,56.458621],[10.667804,56.081383],[10.369993,56.190007],[9.649985,55.469999],[9.921906,54.983104]]],[[[12.370904,56.111407],[12.690006,55.609991],[12.089991,54.800015],[11.043543,55.364864],[10.903914,55.779955],[12.370904,56.111407]]]]},\"Iceland\":{\"type\":\"Polygon\",\"coordinates\":[[[-14.508695,66.455892],[-14.739637,65.808748],[-13.609732,65.126671],[-14.909834,64.364082],[-17.794438,63.678749],[-18.656246,63.496383],[-19.972755,63.643635],[-22.762972,63.960179],[-21.778484,64.402116],[-23.955044,64.89113],[-22.184403,65.084968],[-22.227423,65.378594],[-24.326184,65.611189],[-23.650515,66.262519],[-22.134922,66.410469],[-20.576284,65.732112],[-19.056842,66.276601],[-17.798624,65.993853],[-16.167819,66.526792],[-14.508695,66.455892]]]}}")
MAP={"dataset":"Natural Earth 1:110m admin 0 countries","blob_sha":"1e6ab74c7042f97013be69ceec798be8e1aff27d","url":"https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_admin_0_countries.geojson"}
R=Image.Resampling.LANCZOS
def fit(im,size,c=(.5,.5)):return ImageOps.fit(im,size,R,centering=c)
def rect_title(im,t,base=625):title(im,t,base)
def archive(t,p,c):
 im=background(c,(1000,285));d=ImageDraw.Draw(im);x,y,w,h=688,100,528,386
 # Film perforations are color accents, not thick black margins.
 im.paste(fit(p,(w,h),(.5,.43)),(x,y))
 d.rectangle((x,y,x+w-1,y+h-1),outline=accent(c,.85),width=3)
 for yy in (75,504):
  for xx in range(x+10,x+w-16,44):
   d.rounded_rectangle((xx,yy,xx+25,yy+10),radius=3,fill=accent(c,.60))
 rect_title(im,t);return im
def monumental(t,p,c):
 im=background(c,(900,290));d=ImageDraw.Draw(im)
 num=t.split()[-1];prefix=t[:-(len(num)+1)]
 f=ImageFont.truetype(FONT,300);b=d.textbbox((0,0),num,font=f)
 w,h=b[2]-b[0],b[3]-b[1];mask=Image.new("L",(w,h));ImageDraw.Draw(mask).text((-b[0],-b[1]),num,font=f,fill=255)
 # Entire number is the illustration, with outline retaining legibility.
 dw,dh=min(w,1090),round(h*min(w,1090)/w);mask=mask.resize((dw,dh),R);art=fit(p,(dw,dh),(.5,.4))
 x,y=(W-dw)//2,145
 from PIL import ImageFilter
 expanded=mask.filter(ImageFilter.MaxFilter(5));im.paste(accent(c,.95),(x,y,x+dw,y+dh),expanded);im.paste(art,(x,y),mask)
 rect_title(im,prefix);return im
def parts(country):
 g=GEO[country];polys=[g["coordinates"]] if g["type"]=="Polygon" else g["coordinates"]
 # France: use metropolitan France and Corsica; Norway: mainland for Nordic region.
 out=[]
 for poly in polys:
  ring=poly[0]
  if country=="France" and not any(-7<lon<10 and 40<lat<53 for lon,lat in ring):continue
  if country=="Norway" and not any(3<lon<32 and 57<lat<72 for lon,lat in ring):continue
  out.append(ring)
 return out
def atlas(t,p,c,countries):
 rings=[ring for country in countries for ring in parts(country)]
 mean=sum(lat for ring in rings for lon,lat in ring)/sum(len(ring) for ring in rings)
 proj=[[(lon*math.cos(math.radians(mean)),-lat) for lon,lat in ring] for ring in rings]
 x0=min(x for ring in proj for x,y in ring);x1=max(x for ring in proj for x,y in ring);y0=min(y for ring in proj for x,y in ring);y1=max(y for ring in proj for x,y in ring)
 sc=min(480/(x1-x0),490/(y1-y0))
 pts=[[(round(975+(x-(x0+x1)/2)*sc),round(307+(y-(y0+y1)/2)*sc)) for x,y in ring] for ring in proj]
 x0=min(x for ring in pts for x,y in ring);x1=max(x for ring in pts for x,y in ring)+1;y0=min(y for ring in pts for x,y in ring);y1=max(y for ring in pts for x,y in ring)+1
 im=background(c,(975,300));mask=Image.new("L",(x1-x0,y1-y0));md=ImageDraw.Draw(mask)
 for ring in pts:md.polygon([(x-x0,y-y0) for x,y in ring],fill=255)
 im.paste(fit(p,mask.size,(.5,.44)),(x0,y0),mask)
 d=ImageDraw.Draw(im)
 for ring in pts:d.line(ring+[ring[0]],fill=accent(c,.9),width=3,joint="curve")
 rect_title(im,t);return im
def national_poster(t,p,c,colors):
 im=background(c,(985,280));d=ImageDraw.Draw(im)
 # A cinematic image with curved leading edge; palette strip independent from the image.
 x,y,w,h=690,84,528,460;art=fit(p,(w,h),(.5,.42));mask=Image.new("L",(w,h));md=ImageDraw.Draw(mask)
 md.rounded_rectangle((0,0,w+140,h-1),radius=120,fill=255);md.rectangle((155,0,w,h),fill=255)
 im.paste(art,(x,y),mask)
 for i,cc in enumerate(colors):d.rounded_rectangle((x+90+i*110,565,x+175+i*110,573),radius=4,fill=cc)
 rect_title(im,t);return im
def person(name):
 results=api.get("search/person",query=name,language="en-US",include_adult="false").get("results",[])
 for a in results:
  if norm(a.get("name",""))!=norm(name) or not a.get("profile_path"):continue
  path=a["profile_path"]
  try:
   data=m.download("https://image.tmdb.org/t/p/w780"+path)
   with Image.open(io.BytesIO(data)) as f:im=f.convert("RGB")
  except RuntimeError:
   data=m.download("https://image.tmdb.org/t/p/w500"+path)
   with Image.open(io.BytesIO(data)) as f:im=f.convert("RGB")
  return im,{"person":name,"tmdb_id":a["id"],"profile_path":path}
 raise RuntimeError("No profile "+name)
def editorial(t,photos,c):
 im=background(c,(980,280));d=ImageDraw.Draw(im)
 for i,(p,box) in enumerate(zip(photos,[(705,134,150,350),(864,80,170,438),(1043,134,150,350)])):
  x,y,w,h=box
  # Widen source rather than slicing off eyes: fit portrait anchored near upper third.
  art=fit(p,(w,h),(.5,.28));mask=Image.new("L",(w,h));ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),radius=25,fill=255)
  im.paste(art,(x,y),mask);d.rounded_rectangle((x,y,x+w-1,y+h-1),radius=25,outline=accent(c,.78),width=2)
 rect_title(im,t);return im
def portrait_circle(t,photos,c):
 im=background(c,(965,275));d=ImageDraw.Draw(im)
 for p,(x,y,s) in zip(photos,[(743,92,310),(1044,66,168),(1038,327,185)]):
  art=fit(p,(s,s),(.5,.25));mask=Image.new("L",(s,s));ImageDraw.Draw(mask).ellipse((0,0,s-1,s-1),fill=255)
  im.paste(art,(x,y),mask);d.ellipse((x,y,x+s-1,y+s-1),outline=accent(c,.9),width=3)
 rect_title(im,t);return im
def awards():
 c=(187,154,93);im=background(c,(970,260));d=ImageDraw.Draw(im);cx,cy=965,300
 # Original minimal laurel illustration, not a reproduction of a festival logo.
 for sign in (-1,1):
  pts=[]
  for i in range(40):
   a=math.radians(25+i*3.5);pts.append((cx+sign*math.sin(a)*202,cy+math.cos(a)*198))
  d.line(pts,fill=accent(c,.85),width=5,joint="curve")
  for i in range(8):
   a=math.radians(39+i*15);x=cx+sign*math.sin(a)*202;y=cy+math.cos(a)*198
   ang=math.radians(43+i*15)
   vx,vy=sign*math.sin(ang),math.cos(ang)
   nx,ny=-vy,vx
   p1=(x-10*vx,y-10*vy);p2=(x+48*vx,y+48*vy)
   d.polygon([p1,(x+24*vx+10*nx,y+24*vy+10*ny),p2,(x+20*vx-10*nx,y+20*vy-10*ny)],fill=accent(c,.87))
 # abstract spotlight/star in the center
 star=[(cx+math.cos(-math.pi/2+i*math.pi/5)*(112 if i%2==0 else 48),cy+math.sin(-math.pi/2+i*math.pi/5)*(112 if i%2==0 else 48)) for i in range(10)]
 d.polygon(star,fill=accent(c,.94));rect_title(im,"Prêmios e\nfestivais");return im
E=[("2020","Anos 2020",(118,157,192),[("movie","Dune: Part Two",2024),("movie","Oppenheimer",2023)]),("1980","Anos 1980",(188,131,110),[("movie","Back to the Future",1985),("movie","The Terminator",1984)]),("antes-1950","Antes de 1950",(157,150,129),[("movie","Casablanca",1942),("movie","Casablanca",1943),("movie","Citizen Kane",1941),("movie","Modern Times",1936),("movie","The Great Dictator",1940)])]
C=[("franca","Cinema\nfrancês",(136,125,177),[("movie","Amélie",2001),("movie","Le Fabuleux Destin d'Amélie Poulain",2001)],["France"],[(104,132,187),(213,211,205),(193,118,126)]),("mexico","Cinema\nmexicano",(125,165,132),[("movie","Roma",2018),("movie","Y tu mamá también",2001)],["Mexico"],[(105,156,113),(218,213,196),(185,103,103)]),("nordico","Cinema\nnórdico",(112,160,190),[("movie","The Hunt",2012),("movie","Jagten",2012)],["Norway","Sweden","Finland","Denmark","Iceland"],[(123,158,183),(201,197,171),(169,110,126)])]
A=[("diretores","Diretores\nessenciais",(161,140,107),["Christopher Nolan","Denis Villeneuve","Martin Scorsese"]),("atores","Atores em\ndestaque",(164,119,147),["Margot Robbie","Leonardo DiCaprio","Denzel Washington"]),("compositores","Compositores\nde cinema",(122,152,181),["Hans Zimmer","John Williams","Ennio Morricone"])]
def era(row):
 k,t,c,w=row;p,s=source(w)
 return k,[archive(t,p,c),monumental(t,p,c)],{"id":k,"title":t,"source":s,"palette":c}
def country(row):
 k,t,c,w,cs,colors=row;p,s=source(w)
 return k,[atlas(t,p,c,cs),national_poster(t,p,c,colors)],{"id":k,"title":t.replace("\n"," "),"source":s,"map":MAP,"countries":cs,"palette":c}
def author(row):
 k,t,c,names=row
 res=[person(n) for n in names];photos=[p for p,_ in res]
 return k,[editorial(t,photos,c),portrait_circle(t,photos,c)],{"id":k,"title":t.replace("\n"," "),"sources":[s for _,s in res],"palette":c}
manifest=[]
for label,rows,func in (("epocas",E,era),("paises",C,country),("autores",A,author)):
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:result=list(ex.map(func,rows))
 panel=Image.new("RGB",(2*640+3*12,3*360+4*12+40),(9,10,12));d=ImageDraw.Draw(panel);f=ImageFont.truetype(FONT,24)
 for j,n in enumerate({"epocas":["A — Arquivo","B — Número monumental"],"paises":["A — Atlas","B — Cartaz nacional"],"autores":["A — Galeria editorial","B — Retratos circulares"]}[label]):d.text((12+j*652,10),n,font=f,fill="white")
 for i,(k,imgs,meta) in enumerate(result):
  manifest.append(dict(meta,group=label))
  for j,im in enumerate(imgs):
   im.save(OUT/f"{label}-{k}-{'a' if j==0 else 'b'}.webp",quality=92,method=6)
   panel.paste(im.resize((640,360),R),(12+j*652,52+i*372))
 panel.save(OUT/f"{label}.jpg",quality=91,optimize=True)
aw=awards();aw.save(OUT/"premios.webp",quality=92,method=6);aw.save(OUT/"premios.jpg",quality=91,optimize=True)
(OUT/"artwork.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
