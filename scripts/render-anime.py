"""Anime V1: curated real character artwork, chromatic accents and graphite base."""
import colorsys
import io
import json
import math
import os
import re
import time
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageStat, ImageChops
ROOT=Path(__file__).resolve().parents[1]
W,H=1280,720
OUT=ROOT/"covers/v2/anime"
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def request(url,body=None,headers=None):
    for n in range(3):
        try:
            req=urllib.request.Request(url,data=body,headers=headers or {"User-Agent":"Nuvio-Cover-Renderer/1.0"})
            with urllib.request.urlopen(req,timeout=30) as r: return r.read()
        except (urllib.error.URLError,TimeoutError) as e:
            # GraphQL may return partial data with HTTP 404 when just one alias is absent.
            if url=="https://graphql.anilist.co" and isinstance(e,urllib.error.HTTPError) and e.code in (400,404):
                return e.read()
            if n==2 or getattr(e,"code",None) in (400,403,404): raise
            time.sleep(2**n)
def load_image(url):
    with Image.open(io.BytesIO(request(url))) as im:
        return im.convert("RGBA")
def norm(s):
    return "".join(c for c in s.casefold() if c.isalnum())
def character_match(query, candidate):
    # Match full name or exact tokens irrespective of name order/local romanization.
    target=norm(query)
    options=[candidate.get("full",""), *(candidate.get("alternative") or [])]
    if any(norm(x)==target or sorted(x.casefold().split())==sorted(query.casefold().split()) for x in options if x):return True
    return False
def anilist_lookup(folders,specs):
    result={}
    # Batch character search. Each response includes identities and artwork URLs.
    for start in range(0,len(folders),6):
        block=folders[start:start+6]
        query="query { "+ " ".join(f'c{i}: Character(search: {json.dumps(specs[f["id"]]["character"])}) {{ id name {{ full alternative }} image {{ large }} }}' for i,f in enumerate(block))+" }"
        try:
            payload=json.loads(request("https://graphql.anilist.co",json.dumps({"query":query}).encode(),{"Content-Type":"application/json","Accept":"application/json","User-Agent":"Nuvio-Cover-Renderer/1.0"}))
        except (urllib.error.URLError,TimeoutError) as e:
            print(f"AniList batch {start}: unavailable; TMDB fallback ({getattr(e,'code','network')})",flush=True)
            continue
        for i,f in enumerate(block):
            item=(payload.get("data") or {}).get(f"c{i}")
            if item and character_match(specs[f["id"]]["character"],item["name"]) and item.get("image",{}).get("large"):
                result[f["id"]]=item
    # Some GraphQL errors invalidate a whole alias group. Retry individually
    # missing characters and allow a curated alias for unusual romanizations.
    aliases={"Tooru Honda":["Tohru Honda"],"Levi Ackerman":["Levi"],"Wuxian Wei":["Wei Wuxian"],"Yobi":["Yobi"]}
    for f in folders:
        fid=f["id"]
        if fid in result: continue
        target=specs[fid]["character"]
        for q in [target,*aliases.get(target,[])]:
            query="query { Character(search: "+json.dumps(q)+") { id name { full alternative } image { large } } }"
            try:
                payload=json.loads(request("https://graphql.anilist.co",json.dumps({"query":query}).encode(),{"Content-Type":"application/json","Accept":"application/json","User-Agent":"Nuvio-Cover-Renderer/1.0"}))
            except (urllib.error.URLError,TimeoutError): continue
            item=(payload.get("data") or {}).get("Character")
            if item and character_match(q,item["name"]) and item.get("image",{}).get("large"):
                result[fid]=item
                break
    return result

def tmdb_get(path,**params):
    key=os.environ.get("TMDB_API_KEY","").strip()
    assert key,"TMDB_API_KEY missing"
    headers={"Accept":"application/json"}
    if len(key)>64 or key.count(".")==2:headers["Authorization"]="Bearer "+key
    else:params["api_key"]=key
    try:
        return json.loads(request("https://api.themoviedb.org/3/"+path+"?"+urllib.parse.urlencode(params),headers=headers))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"TMDB HTTP {e.code}") from None
def tmdb_art(spec):
    mt=spec["media_type"]
    q=spec["work"].replace("’","'")
    p={"query":q,"include_adult":"false","language":"en-US"}
    p["year" if mt=="movie" else "first_air_date_year"]=spec["year"]
    matches=tmdb_get("search/"+mt,**p).get("results",[])
    if not matches:
        del p["year" if mt=="movie" else "first_air_date_year"]
        matches=tmdb_get("search/"+mt,**p).get("results",[])
    wanted=norm(q)
    fields=("title","original_title") if mt=="movie" else ("name","original_name")
    exact=[m for m in matches if wanted in [norm(m.get(k,"")) for k in fields]]
    if not exact:
        if len(matches)==1:
            exact=matches
        else:
            raise ValueError(f"TMDB work not found: {q}")
    item=exact[0]
    data=tmdb_get(f"{mt}/{item['id']}/images",include_image_language="null")
    posters=sorted([p for p in data.get("posters",[]) if p.get("iso_639_1") is None],key=lambda p:(p.get("vote_count",0),p.get("width",0)),reverse=True)
    path=posters[0]["file_path"] if posters else item.get("backdrop_path") or item.get("poster_path")
    if not path:raise ValueError(f"No art: {q}")
    url="https://image.tmdb.org/t/p/w780"+path
    return load_image(url),{"provider":"tmdb","work":item.get(fields[0]),"tmdb_id":item["id"],"image_url":url,"character_verified":False}

def cutout(im,session):
    from rembg import remove
    if im.getchannel("A").getextrema()[0]<10:
        cut=im
    else:
        cut=remove(im,session=session,alpha_matting=False,post_process_mask=True)
    alpha=cut.getchannel("A")
    box=alpha.getbbox()
    if not box: return None
    coverage=ImageStat.Stat(alpha).mean[0]/255
    if coverage<.05 or coverage>.995:return None
    return cut.crop(box)
def backdrop(color):
    base=Image.new("RGB",(W,H),(15,16,19))
    glow=Image.new("L",(320,180))
    glow.putdata([round(178*math.exp(-(((x-275)/111)**2+((y-60)/102)**2))) for y in range(180) for x in range(320)])
    base=Image.composite(Image.new("RGB",(W,H),color),base,glow.resize((W,H),Image.Resampling.BICUBIC))
    # Tone-on-tone manga screentone restricted to the last third.
    d=ImageDraw.Draw(base)
    for y in range(16,460,15):
        for x in range(940+(7 if (y//15)%2 else 0),W,15):
            a=(x-920)/360*(1-y/500)
            p=base.getpixel((x,y))
            c=tuple(min(255,round(v+16*a)) for v in p)
            r=1+1.6*a
            d.ellipse((x-r,y-r,x+r,y+r),fill=c)
    return base.convert("RGBA")
def soft_ramp(width, feather):
    # Quintic smoothstep: zero slope at both ends, without a visible seam.
    ramp=Image.new("L",(width,1))
    vals=[]
    for x in range(width):
        t=min(1.,x/max(1,feather))
        vals.append(round(255*t*t*t*(t*(t*6-15)+10)))
    ramp.putdata(vals)
    return ramp

def compose(folder, spec, im, session):
    col=tuple(int(spec["accent"][i:i+2],16) for i in (1,3,5))
    base=backdrop(col)
    cut=cutout(im,session)
    if cut is not None:
        # Scale to right-hand column. Permit lower crop, preserve character face.
        scale=min(690/cut.width, 810/cut.height)
        cut=cut.resize((max(1,round(cut.width*scale)),max(1,round(cut.height*scale))),Image.Resampling.LANCZOS)
        x=max(535,W-cut.width+20)
        y=max(0,H-cut.height+10)
        # Cropped portraits often retain a long straight opaque left border.
        # Feather only that edge; true isolated silhouettes remain crisp.
        alpha=cut.getchannel("A")
        edge=ImageStat.Stat(alpha.crop((0,0,max(1,min(8,cut.width)),cut.height))).mean[0]
        if edge>12:
            # A broad, curved blend integrates the source background without
            # introducing an abrupt boundary or softening the character's face.
            width=min(round(cut.width*.72),max(265,round(cut.width*.58)))
            ramp=soft_ramp(cut.width,width)
            cut.putalpha(ImageChops.multiply(alpha,ramp.resize(cut.size)))
            mode="cutout-soft-edge-v1.1"
        else:
            mode="cutout"
        base.alpha_composite(cut,(x,y))
    else:
        # Still real art; smooth side-to-side transition, no blocked portrait edge.
        art=ImageOps.fit(im,(710,H),Image.Resampling.LANCZOS,centering=(.5,.30))
        mask=soft_ramp(710,390)
        art.putalpha(mask.resize((710,H)))
        base.alpha_composite(art,(570,0))
        mode="faded-art-v1.1"
    # Text stays on the left, with layout independent of the artwork.
    dr=ImageDraw.Draw(base)
    title=folder["title"];words=title.split()
    for size in range(72,47,-1):
        f=ImageFont.truetype(FONT,size)
        lines=[];line=""
        for w in words:
            new=(line+" "+w).strip()
            if line and dr.textlength(new,font=f)>520:
                lines.append(line);line=w
            else:line=new
        if line:lines.append(line)
        if len(lines)<=3 and max(dr.textlength(l,font=f) for l in lines)<=520:break
    text="\n".join(lines)
    b=dr.multiline_textbbox((0,0),text,font=f,spacing=7)
    dr.multiline_text((76-b[0],H-100-b[3]),text,font=f,spacing=7,fill=(246,243,239))
    return base.convert("RGB"),mode

def main():
    from rembg import new_session
    folders=json.loads((ROOT/"config/anime-preview.json").read_text())[0]["folders"]
    specs=json.loads((ROOT/"config/anime-characters.json").read_text())
    assert len(folders)==23 and set(specs)=={f["id"] for f in folders}
    # CPU anime segmentation, no synthetic character artwork.
    session=new_session("isnet-anime",providers=["CPUExecutionProvider"])
    # Reuse the verified original character artwork for a style-only revision.
    old=ROOT/"docs/anime-artwork.json"
    prior=json.loads(old.read_text()) if old.exists() else {}
    if set(prior)=={f["id"] for f in folders} and all(p.get("character_verified") and p.get("image_url") for p in prior.values()):
        chars={}
    else:
        prior={};chars=anilist_lookup(folders,specs)
    OUT.mkdir(parents=True,exist_ok=True)
    docs=ROOT/"docs";docs.mkdir(exist_ok=True)
    provenance={}
    for folder in folders:
        id=folder["id"];spec=specs[id];item=chars.get(id)
        if id in prior:
            proof=dict(prior[id]); im=load_image(proof["image_url"])
        elif item:
            url=item["image"]["large"]
            try:
                im=load_image(url)
                proof={"provider":"anilist","character":item["name"]["full"],"character_id":item["id"],"image_url":url,"character_verified":True,"representative_work":spec["work"]}
            except (urllib.error.URLError, OSError):
                im,proof=tmdb_art(spec)
        else:
            im,proof=tmdb_art(spec)
        cover,mode=compose(folder,spec,im,session)
        path=OUT/(id+"-v1.1.webp")
        cover.save(path,"WEBP",quality=91,method=5)
        with Image.open(path) as ck:
            assert ck.size==(W,H) and ck.format=="WEBP"
            ck.verify()
        provenance[id]={**proof,"mode":mode,"accent":spec["accent"],"title":folder["title"]}
        print(f"{folder['title']}: {proof.get('character',proof.get('work'))} / {mode}",flush=True)
    assert len(provenance)==23
    (docs/"anime-artwork.json").write_text(json.dumps(provenance,ensure_ascii=False,indent=2)+"\n")
    for start in (0,12):
        batch=folders[start:start+12]
        rows=math.ceil(len(batch)/3)
        sheet=Image.new("RGB",(1000,rows*180+(rows+1)*8),(5,5,5))
        for j,folder in enumerate(batch):
            with Image.open(OUT/(folder["id"]+"-v1.1.webp")) as im:
                sheet.paste(im.resize((320,180),Image.Resampling.LANCZOS),(8+j%3*328,8+j//3*188))
        sheet.save(docs/f"anime-contact-{start//12+1}.jpg",quality=90)
    print(f"23 capas verificadas; {sum(p['character_verified'] for p in provenance.values())} personagens AniList identificados.")
if __name__=="__main__":main()
