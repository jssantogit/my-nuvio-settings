"""Render Spotlight V2 using real TMDB list items and official images.
TMDB_API_KEY: v3 API key or v4 read access bearer token. No secrets written.
"""
import argparse
import collections
import io
import json
import os
from pathlib import Path
import tempfile
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance

ROOT = Path(__file__).resolve().parents[1]
W, H = 1280, 720
CONFIG = ROOT / "config/spotlight-preview.json"
OUT = ROOT / "covers/destaques"
PROVENANCE = ROOT / "docs/spotlight-artwork.json"
STYLES = {
    "spotlight-em-destaque": ("feature", (35, 40, 52)),
    "spotlight-diretor-em-destaque": ("director", (35, 32, 30)),
    "spotlight-artista-em-destaque": ("actor", (45, 34, 50)),
    "spotlight-saga-em-destaque": ("triptych", (21, 40, 46)),
    "spotlight-pulso-cultural": ("collage", (54, 36, 33)),
    "spotlight-cinema-de-prestigio": ("prestige", (32, 31, 34)),
    "spotlight-lendas-do-cinema": ("legend", (34, 34, 32)),
    "spotlight-sessao-nostalgia": ("archive", (32, 34, 47)),
}
def download(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code} em recurso TMDB") from None
    except urllib.error.URLError:
        raise RuntimeError("Falha de rede ao consultar TMDB") from None

class TMDB:
    def __init__(self, key):
        if not key: raise RuntimeError("Secret TMDB_API_KEY não configurada")
        self.key = key.strip()
        self.cache = {}
    def get(self, path, **params):
        headers = {"Accept": "application/json"}
        if len(self.key) > 64 or self.key.count(".") == 2:
            headers["Authorization"] = f"Bearer {self.key}"
        else:
            params["api_key"] = self.key
        url = "https://api.themoviedb.org/3/" + path + "?" + urllib.parse.urlencode(params)
        if url not in self.cache:
            self.cache[url] = json.loads(download(url, headers))
        return self.cache[url]
    def art(self, path):
        if not path or not path.startswith("/") or "/" in path[1:]:
            raise ValueError("Caminho de imagem TMDB inválido")
        data = download("https://image.tmdb.org/t/p/w1280" + urllib.parse.quote(path, safe="/"))
        with Image.open(io.BytesIO(data)) as im:
            return im.convert("RGB")

def choose_items(raw, sort):
    # Nuvio resolves its public LIST source and applies the selected ordering.
    items = raw.get("items", [])
    if sort == "vote_average.desc":
        items = sorted(items, key=lambda v: (v.get("vote_average") or 0), reverse=True)
    return [i for i in items if i.get("id") and i.get("media_type","movie") in ("movie","tv") and (i.get("backdrop_path") or i.get("poster_path"))]

def person_for(api, items, role):
    """Choose a credited individual shared by at least two different list works.
    In ambiguous lists leave the artwork as actual movie stills, not a guessed person."""
    appearances = collections.Counter()
    details = {}
    for item in items[:8]:
        mt = item.get("media_type","movie")
        credits = api.get(f"{mt}/{item['id']}/credits", language="pt-BR")
        if role == "director":
            people = [p for p in credits.get("crew",[]) if p.get("job") == "Director"]
        else:
            people = credits.get("cast",[])[:8]
        seen = set()
        for p in people:
            if p.get("profile_path") and p.get("id") not in seen:
                seen.add(p["id"]);appearances[p["id"]] += 1;details[p["id"]] = p
    winners = appearances.most_common()
    if not winners or winners[0][1] < 2 or (len(winners)>1 and winners[0][1]==winners[1][1]):
        return None
    return details[winners[0][0]]

def select_assets(api, folder):
    s = folder["sources"][0]
    assert s["provider"] == "tmdb" and s["tmdbSourceType"] == "LIST"
    list_id = int(s["tmdbId"])
    data = api.get(f"list/{list_id}", language="pt-BR", page=1)
    items = choose_items(data, s.get("sortBy"))
    if not items: raise RuntimeError(f"Lista {list_id} sem títulos com imagens")
    style = STYLES[folder["id"]][0]
    chosen, provenance, seen = [], [], set()
    if style in ("director", "actor", "legend"):
        person = person_for(api, items, "director" if style=="director" else "actor")
        if person:
            path=person["profile_path"]
            chosen.append(api.art(path));seen.add(path)
            provenance.append({"type":"person","id":person["id"],"name":person["name"],"path":path})
    for item in items:
        # Prefer backdrops; they tolerate editorial crops better than posters.
        path = item.get("backdrop_path") or item.get("poster_path")
        if path in seen: continue
        seen.add(path)
        chosen.append(api.art(path))
        provenance.append({"type":item.get("media_type","movie"),"id":item["id"],"name":item.get("title") or item.get("name"),"path":path})
        if len(chosen)>=3: break
    return chosen, {"list_id":list_id,"list_name":data.get("name"),"assets":provenance}

def base_gradient(color):
    # Smooth restrained gradient with a fixed dark typography region.
    base=Image.new("RGB",(W,H))
    d=ImageDraw.Draw(base)
    for x in range(W):
        t=(x/(W-1))**1.6
        rgb=tuple(round(15+(c-15)*t) for c in color)
        d.line((x,0,x,H),fill=rgb)
    return base

def panel(base, img, box, monochrome=False, tone=.92, fade=False):
    x,y,w,h=box
    im=ImageOps.fit(img,(w,h),Image.Resampling.LANCZOS,centering=(.5,.42))
    if monochrome: im=ImageOps.grayscale(im).convert("RGB")
    im=ImageEnhance.Brightness(im).enhance(tone)
    if fade:
        mask=Image.new("L",(w,h)); d=ImageDraw.Draw(mask)
        for i in range(w): d.line((i,0,i,h),fill=min(255,int(i*255/max(1,w*.24))))
        base.paste(im,(x,y),mask)
    else: base.paste(im,(x,y))

def title_font():
    candidates=[os.environ.get("SPOTLIGHT_FONT",""),"/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","/usr/share/fonts/truetype/artifacts/inter/Inter_700Bold.ttf"]
    for name in candidates:
        if name and Path(name).is_file(): return name
    raise RuntimeError("Fonte Bold não instalada")
def draw_title(im, title):
    draw=ImageDraw.Draw(im)
    # Fixed line breaks shared across preview and generated covers.
    lines={
        "Em destaque":["Em destaque"],"Diretor em destaque":["Diretor em","destaque"],
        "Artista em destaque":["Artista em","destaque"],"Saga em destaque":["Saga em","destaque"],
        "Pulso cultural":["Pulso","cultural"],"Cinema de prestígio":["Cinema de","prestígio"],
        "Lendas do cinema":["Lendas","do cinema"],"Sessão nostalgia":["Sessão","nostalgia"],
    }[title]
    size=76; font=ImageFont.truetype(title_font(),size)
    while max(draw.textlength(t,font=font) for t in lines)>505:
        size-=1;font=ImageFont.truetype(title_font(),size)
    spacing=int(size*.11); total=len(lines)*size+(len(lines)-1)*spacing
    y=(H-total)//2
    for t in lines:
        draw.text((75,y),t,font=font,fill=(246,243,239),anchor="lt")
        y+=size+spacing
def compose(folder, images):
    if not images: raise ValueError("Ativos vazios")
    sty,color=STYLES[folder["id"]]
    base=base_gradient(color)
    a=images[0];b=images[1] if len(images)>1 else None;c=images[2] if len(images)>2 else None
    if sty=="feature":
        panel(base,a,(500,85,780,550),fade=True)
        if b:panel(base,b,(995,492,260,170))
    elif sty=="director":
        panel(base,a,(590,70,480,580),True,fade=True)
        if b:panel(base,b,(1086,70,170,280),True)
        if c:panel(base,c,(1086,368,170,282),True)
    elif sty=="actor":
        panel(base,a,(560,0,720,720),fade=True)
    elif sty=="triptych":
        for i,image in enumerate(images[:3]):
            x=600+i*220
            if image.width < image.height:
                fit=ImageOps.contain(image,(205,556),Image.Resampling.LANCZOS)
                base.paste(fit,(x+(205-fit.width)//2,82+(556-fit.height)//2))
            else:
                panel(base,image,(x,82,205,556))
    elif sty=="collage":
        panel(base,a,(540,62,560,468),True)
        if b:panel(base,b,(730,260,550,405))
    elif sty=="prestige":
        panel(base,a,(560,50,650,620),True,fade=True)
        ImageDraw.Draw(base).rectangle((1230,76,1244,644),fill=(125,43,39))
    elif sty=="legend":
        panel(base,a,(595,56,580,608),True)
        ImageDraw.Draw(base).rectangle((595,56,1174,663),outline=(110,108,102),width=2)
    elif sty=="archive":
        panel(base,a,(600,75,600,405),tone=.88)
        if b:panel(base,b,(735,494,495,170),tone=.85)
    draw_title(base,folder["title"])
    return base

def main():
    api=TMDB(os.environ.get("TMDB_API_KEY",""))
    folders=json.loads(CONFIG.read_text())[0]["folders"]
    if set(STYLES)!=set(f["id"] for f in folders):raise ValueError("IDs da seção divergentes")
    report={}
    # Never publish a partial render or replace good covers with empty placeholders.
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp)
        for f in folders:
            images, p = select_assets(api,f)
            out=temp/(f["id"]+"-v2.webp")
            compose(f,images).save(out,"WEBP",quality=88,method=6)
            with Image.open(out) as im: assert im.size==(W,H) and im.format=="WEBP"
            report[f["id"]]=p
            print(f"{f['title']}: lista {p['list_id']} · {len(images)} imagens verificadas",flush=True)
        OUT.mkdir(parents=True,exist_ok=True)
        for img in temp.glob("*.webp"): os.replace(img,OUT/img.name)
    PROVENANCE.parent.mkdir(parents=True,exist_ok=True)
    # No timestamps: identical inputs do not create unnecessary commits.
    PROVENANCE.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")

if __name__=="__main__":
    main()
