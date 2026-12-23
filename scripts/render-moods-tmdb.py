"""Climas e Temas V3.1. Real TMDB backdrop, continuous fade and thematic color grade."""
import concurrent.futures
import io
import json
import math
import os
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps, ImageStat

ROOT = Path(__file__).resolve().parents[1]
W, H = 1280, 720
OUT = ROOT / "covers/v2/climas-e-temas"
DARK = (15, 16, 19)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
KEYS = re.compile(r"(?<!^)(?=[A-Z])")

def download(url, headers=None):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=25) as r:
                return r.read()
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            code = getattr(e, "code", None)
            if attempt == 2 or (code and code not in (429, 500, 502, 503, 504)):
                raise RuntimeError(f"TMDB resource failed (HTTP {code or 'network'})") from None
            time.sleep(2 ** attempt)

class TMDB:
    def __init__(self, key):
        if not key:
            raise RuntimeError("TMDB_API_KEY missing")
        self.key = key.strip()
    def get(self, path, **params):
        headers={"Accept":"application/json"}
        if len(self.key)>64 or self.key.count(".")==2:
            headers["Authorization"]="Bearer "+self.key
        else:
            params["api_key"]=self.key
        return json.loads(download("https://api.themoviedb.org/3/"+path+"?"+urllib.parse.urlencode(params),headers))
    def representative(self, spec):
        matches=self.get("search/movie",query=spec["query"],year=spec["year"],language="en-US",include_adult="false").get("results",[])
        def normal(s):
            return "".join(c for c in s.casefold() if c.isalnum())
        exact=[m for m in matches if normal(spec["query"]) in (normal(m.get("title","")),normal(m.get("original_title",""))) and str(m.get("release_date",""))[:4]==str(spec["year"])]
        if not exact:
            return []
        item=dict(exact[0],media_type="movie")
        backdrops=self.get(f"movie/{item['id']}/images",include_image_language="null").get("backdrops",[])
        return [dict(item,backdrop_path=b["file_path"]) for b in sorted(backdrops,key=lambda b:(b.get("vote_count",0),b.get("width",0)),reverse=True) if b.get("width",0)>=1280 and b.get("iso_639_1") is None][:8]

    def discover(self, source):
        assert source["provider"] == "tmdb" and source["tmdbSourceType"] == "DISCOVER"
        mt = source["mediaType"].lower()
        params = {KEYS.sub("_", k).lower(): v for k, v in source["filters"].items() if v is not None}
        params.update(language="pt-BR", include_adult="false", sort_by="popularity.desc")
        # Original language accepts a single ISO code. Preserve each alternative.
        variants = str(params.pop("with_original_language", "")).split("|")
        for lang in variants:
            q = dict(params)
            if lang: q["with_original_language"] = lang
            headers = {"Accept": "application/json"}
            if len(self.key)>64 or self.key.count(".")==2:
                headers["Authorization"] = "Bearer " + self.key
            else:
                q["api_key"] = self.key
            url = "https://api.themoviedb.org/3/discover/" + mt + "?" + urllib.parse.urlencode(q)
            try:
                items=json.loads(download(url, headers))["results"]
            except RuntimeError as exc:
                # A malformed source should not prevent other exact catalog sources from being tried.
                if "HTTP 422" in str(exc) or "HTTP 400" in str(exc):
                    continue
                raise
            for item in items:
                item["media_type"] = mt
                yield item
    def art(self, path):
        if not re.fullmatch(r"/[A-Za-z0-9_.-]+", path):
            raise ValueError("invalid backdrop path")
        data=download("https://image.tmdb.org/t/p/w1280"+path)
        with Image.open(io.BytesIO(data)) as im:
            return im.convert("RGB")

def smooth(t):
    t=max(0.,min(1.,t))
    return t*t*(3-2*t)

def crop(image):
    return ImageOps.fit(image,(W,H),Image.Resampling.LANCZOS)

def score(image, palette):
    # Prefer broad edge illumination, a naturally dark center, and usable detail.
    thumb=crop(image).resize((160,90))
    gray=thumb.convert("L")
    left=ImageStat.Stat(gray.crop((0,0,42,90)))
    right=ImageStat.Stat(gray.crop((118,0,160,90)))
    center=ImageStat.Stat(gray.crop((42,20,118,70)))
    edge=(left.mean[0]+right.mean[0])/2
    detail=(left.stddev[0]+right.stddev[0])/2
    avg=ImageStat.Stat(thumb).mean
    color=tuple(v-sum(avg)/3 for v in avg)
    target=tuple(v-sum(palette)/3 for v in palette)
    affinity=sum(a*b for a,b in zip(color,target))/max(1,math.sqrt(sum(x*x for x in target)))
    return min(detail,52)*.40 + min(edge,105)*.15 - max(0,center.mean[0]-edge)*.65 - max(0,edge-115)*.65 + affinity*.18

def candidates(api, folder, palette, spec):
    # Dedup query filters (sort variants produce the same candidate pool).
    seen_queries=set(); seen_paths=set(); items=[]
    # Use a recognizable, intentionally selected film for each theme. Select among
    # its textless, alternative backdrops instead of default marketing key art.
    for item in api.representative(spec):
        path=item["backdrop_path"]
        if not path or path in seen_paths: continue
        seen_paths.add(path)
        try: im=api.art(path)
        except RuntimeError as exc:
            if "HTTP 404" in str(exc): continue
            raise
        items.append((score(im,palette),item,im,"Obra representativa (curadoria)"))
    if items:
        return sorted(items,key=lambda x:(-x[0],x[1]["id"]))
    # If the film does not resolve, preserve the original catalog query fallback.
    sources=folder["sources"]
    # Round-robin movie and TV sources; keep original catalog criteria.
    ordered=[]
    for mt in ("MOVIE","TV"):
        ordered.extend([s for s in sources if s["mediaType"]==mt][:1])
    ordered.extend(sources)
    for source in ordered:
        signature=json.dumps([source["mediaType"],source["filters"]],sort_keys=True)
        if signature in seen_queries: continue
        seen_queries.add(signature)
        gathered=0
        for item in api.discover(source):
            path=item.get("backdrop_path")
            if not path or path in seen_paths or item.get("adult"): continue
            seen_paths.add(path)
            try: im=api.art(path)
            except RuntimeError as exc:
                if "HTTP 404" in str(exc): continue
                raise
            items.append((score(im,palette),item,im,source["title"]))
            gathered+=1
            if gathered>=3 or len(items)>=6: break
        if len(items)>=6: break
    if not items:
        raise RuntimeError(f"No TMDB backdrops for {folder['id']}")
    return sorted(items,key=lambda x:(-x[0],x[1]["id"]))

def title_layout(title):
    d=ImageDraw.Draw(Image.new("RGB",(1,1)))
    for size in range(76,53,-1):
        f=ImageFont.truetype(FONT,size)
        if d.textlength(title,font=f)<=980:
            return f,[title]
        words=title.split()
        if len(words)>1 and size<=72:
            lines=min((( " ".join(words[:i])," ".join(words[i:])) for i in range(1,len(words))),
                      key=lambda pair:max(d.textlength(t,font=f) for t in pair))
            if max(d.textlength(t,font=f) for t in lines)<=910:
                return f,list(lines)
    raise ValueError(f"Title cannot fit: {title}")

def background(image, palette):
    image=crop(image)
    # A continuous grade applies to the whole image, not locally around the
    # title. Keep the original detail with a genuinely chromatic tonal ramp.
    photo=ImageEnhance.Color(image).enhance(.90)
    photo=ImageEnhance.Brightness(photo).enhance(.52)
    black=tuple(round(7+c*.055) for c in palette)
    mid=tuple(round(13+c*.53) for c in palette)
    white=tuple(min(178,round(25+c*.93)) for c in palette)
    grade=ImageOps.colorize(ImageOps.grayscale(image),black,white,mid=mid,midpoint=128)
    graded=Image.blend(photo,grade,.67)
    # Limit exposure globally for white typography. Never paint a spot behind it.
    gray=graded.convert("L")
    cap=92
    # A smooth exposure rolloff via luminance-preserving RGB scale.
    # This is independent of coordinates and text.
    channels=graded.split()
    scale=gray.point([round(255*min(1,cap/max(1,v))) for v in range(256)])
    from PIL import ImageChops
    graded=Image.merge("RGB",tuple(ImageChops.multiply(ch,scale) for ch in channels))
    # Monotonic side-to-side fade towards a themed dark matte, not a center valley.
    small=gray.resize((160,90))
    left=ImageStat.Stat(small.crop((0,0,42,90))).stddev[0]
    right=ImageStat.Stat(small.crop((118,0,160,90))).stddev[0]
    flip=left>right
    matte=Image.new("RGB",(W,H),tuple(round(10+c*.14) for c in palette))
    profile=[round(255*(.26+.69*smooth(x/(W-1)))) for x in range(W)]
    if flip: profile.reverse()
    mask=Image.new("L",(W,1));mask.putdata(profile)
    return Image.composite(graded,matte,mask.resize((W,H)))

def compose(title, image, palette):
    base=background(image,palette)
    font,lines=title_layout(title)
    d=ImageDraw.Draw(base)
    # Center the actual visible text bounding box, including accents.
    text="\n".join(lines)
    spacing=round(font.size*.12)
    b=d.multiline_textbbox((0,0),text,font=font,spacing=spacing,align="center")
    x=(W-(b[2]-b[0]))/2-b[0]; y=(H-(b[3]-b[1]))/2-b[1]
    ImageDraw.Draw(base).multiline_text((x,y),text,font=font,fill=(246,243,239),spacing=spacing,align="center")
    return base

def main():
    folders=json.loads((ROOT/"config/moods-preview.json").read_text())[0]["folders"]
    palettes=json.loads((ROOT/"config/moods-palettes.json").read_text())
    specs=json.loads((ROOT/"config/moods-representative-works.json").read_text())
    assert len(folders)==65 and set(palettes)=={f["id"] for f in folders}
    def color(folder):
        p=palettes[folder["id"]].lstrip("#")
        return tuple(int(p[i:i+2],16) for i in (0,2,4))
    api=TMDB(os.environ.get("TMDB_API_KEY",""))
    report={}; used_paths=set(); used_ids=set()
    provenance=ROOT/"docs/moods-artwork.json"
    previous=json.loads(provenance.read_text()) if provenance.exists() else {}
    def choose(folder):
        prior=previous.get(folder["id"])
        if prior and prior.get("backdrop_path"):
            item={"backdrop_path":prior["backdrop_path"],"media_type":prior["media_type"],"id":prior["tmdb_id"],"title":prior["work"]}
            return [(0,item,api.art(item["backdrop_path"]),prior["source"])]
        return candidates(api,folder,color(folder),specs[folder["id"]])
    with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        temp=Path(tmp)
        # Limit in-flight image memory and allow earlier files to be released.
        for offset in range(0,len(folders),5):
            batch=folders[offset:offset+5]
            futures=[pool.submit(choose,f) for f in batch]
            for f,future in zip(batch,futures):
                ranked=future.result()
                choice=next((v for v in ranked if v[1]["backdrop_path"] not in used_paths and (v[1]["media_type"],v[1]["id"]) not in used_ids),None)
                if choice is None:
                    choice=next((v for v in ranked if v[1]["backdrop_path"] not in used_paths),ranked[0])
                _,item,im,source=choice
                used_paths.add(item["backdrop_path"]);used_ids.add((item["media_type"],item["id"]))
                path=temp/(f["id"]+".webp")
                compose(f["title"],im,color(f)).save(path,"WEBP",quality=88,method=4)
                with Image.open(path) as check:
                    assert check.size==(W,H) and check.format=="WEBP"
                    check.verify()
                report[f["id"]]={"title":f["title"],"source":source,"media_type":item["media_type"],"tmdb_id":item["id"],"work":item.get("title") or item.get("name"),"backdrop_path":item["backdrop_path"],"palette":palettes[f["id"]]}
                print(f"{f['title']}: {report[f['id']]['work']}",flush=True)
        assert len(report)==65 and len(list(temp.glob("*.webp")))==65
        # Visual QA sheets use exact production images, not prototype crops.
        for i in range(0,len(folders), 18):
            chunk=folders[i:i+18]
            sheet=Image.new("RGB",(3*320+4*8,math.ceil(len(chunk)/3)*180+(math.ceil(len(chunk)/3)+1)*8), (5,5,5))
            for j,f in enumerate(chunk):
                with Image.open(temp/(f["id"]+".webp")) as im:
                    sheet.paste(im.resize((320,180),Image.Resampling.LANCZOS),(8+(j%3)*328,8+(j//3)*188))
            sheet.save(temp/f"moods-contact-{i//18+1}.jpg",quality=88,optimize=True)
        OUT.mkdir(parents=True,exist_ok=True)
        docs=ROOT/"docs";docs.mkdir(exist_ok=True)
        for path in temp.glob("*.webp"): os.replace(path,OUT/path.name)
        for path in temp.glob("*.jpg"): os.replace(path,docs/path.name)
        (docs/"moods-artwork.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(f"65 covers, {len(used_paths)} unique backdrops.")
if __name__=="__main__":
    main()
