"""Render the 24 Dec approved cover refinements; preserve untouched assets byte-for-byte.

All output paths are versioned and defined by config/cover-production-manifest.json.
Original renderers and their old output versions remain untouched. Run from repo:
  python scripts/render-approved-cover-batch.py
For a local preview use --asset-dir and --output-root with --render-only.
Requires Pillow and NumPy; downloads only explicitly curated public source URLs.
"""
import argparse
import importlib.util
import json
import math
import random
import shutil
import urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance, ImageFilter, ImageChops
import numpy as np

W,H=1280,720
WHITE=(246,243,239)
ROOT=Path(__file__).resolve().parents[1]

def load(name,root):
    spec=importlib.util.spec_from_file_location(name,root/"scripts"/("render-"+name+".py"))
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def rgba_hex(s):return tuple(int(s[i:i+2],16) for i in (1,3,5))

def smooth(t):
    t=max(0,min(1,t))
    return t*t*t*(t*(6*t-15)+10)

def fetch(spec,cache):
    path=cache/spec["file"]
    if not path.exists():
        path.parent.mkdir(parents=True,exist_ok=True)
        url=spec["url"]
        if not url.startswith("https://"): raise ValueError("HTTPS source required")
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Nuvio-Cover-Renderer/1.0"}),timeout=60) as response:
            data=response.read()
        temp=path.with_suffix(path.suffix+".tmp")
        temp.write_bytes(data)
        with Image.open(temp) as image:image.verify()
        temp.replace(path)
    with Image.open(path) as image:
        return image.copy()

def footer(image,lines,font_path,size=68,x=80):
    d=ImageDraw.Draw(image);font=ImageFont.truetype(font_path,size);text="\n".join(lines)
    box=d.multiline_textbbox((0,0),text,font=font,spacing=6)
    d.multiline_text((x-box[0],H-100-box[3]),text,font=font,spacing=6,fill=WHITE)
    return image

def series_master():
    """The accepted +2–5 gray-level refinement of the V1 stacked-screen motif."""
    rng=random.Random(842);base=Image.new("RGB",(W,H));px=[]
    for y in range(H):
        for x in range(W):
            light=math.exp(-(((x-925)/560)**2+((y-80)/415)**2))
            k=round(13+16*light+rng.gauss(0,1.25));px.append((k,k,k+1))
    base.putdata(px)
    for left,top in [(980,100),(865,230),(760,380)]:
        shift=.23;panel=Image.new("L",(800,1000))
        ImageDraw.Draw(panel).rounded_rectangle((0,0,800,1000),radius=22,fill=255)
        mask=panel.transform((W,H),Image.Transform.AFFINE,(1,.07,-left,shift,1,-shift*left-top),resample=Image.Resampling.BICUBIC)
        shadow=mask.filter(ImageFilter.GaussianBlur(12)).point(lambda v:round(v*.19))
        base=Image.composite(Image.new("RGB",(W,H),(7,7,8)),base,shadow)
        surf=Image.new("RGB",(W,H));pixels=[]
        for y in range(H):
            for x in range(W):
                dist=y-top-shift*(left-x);light=math.exp(-max(0,dist)/185)
                k=round(17+29*light+0.7*math.sin(x*.071)+rng.gauss(0,.95))
                pixels.append((k,k,k+1))
        surf.putdata(pixels);base=Image.composite(surf,base,mask)
        rim=ImageChops.subtract(mask,mask.filter(ImageFilter.MinFilter(5))).point(lambda v:round(v*.46))
        base=Image.composite(Image.new("RGB",(W,H),(80,80,82)),base,rim)
    return base

def asia_master(mask_path):
    rng=random.Random(842);base=Image.new("RGB",(W,H));px=[];mat=[]
    for y in range(H):
        for x in range(W):
            light=math.exp(-(((x-925)/560)**2+((y-80)/415)**2))
            k=round(13+16*light+rng.gauss(0,1.25));px.append((k,k,k+1))
            lift=round(12+21*math.exp(-(((x-1120)/780)**2+((y-60)/580)**2)))
            mat.append((k+lift,k+lift,k+lift+1))
    base.putdata(px);material=Image.new("RGB",(W,H));material.putdata(mat)
    with Image.open(mask_path) as image:
        mask=image.convert("RGBA").getchannel("A")
    assert mask.size==(W,H) and mask.getextrema()==(0,255)
    return Image.composite(material,base,mask)

def color_soft(image,accent):
    """Exact intensity 02. Only the motif/ambient light on the right gains color."""
    p=np.asarray(image,dtype=np.float32)
    gray=p[...,0:1]*.2126+p[...,1:2]*.7152+p[...,2:3]*.0722
    x=np.linspace(0,1,W,dtype=np.float32)[None,:,None]
    t=np.clip((x-.28)/.70,0,1);t=t*t*(3-2*t)
    a=np.array(accent,dtype=np.float32);ratio=a/np.dot(a,[.2126,.7152,.0722])
    gain=1+0.12*t;mix=t*.72;white_lift=.8*t
    colored=(gray*gain+white_lift)*ratio
    return Image.fromarray(np.uint8(np.clip(np.rint(p*(1-mix)+colored*mix),0,255)),"RGB")

def run(root,output,cache,render_only):
    manifest=json.loads((root/"config/cover-production-manifest.json").read_text())
    sources=json.loads((root/"config/cover-refinement-sources.json").read_text())
    palettes=json.loads((root/"config/cover-palettes-v2.json").read_text())
    films=load("movies",root);series=load("series",root)
    discover=load("discover",root);moods=load("moods-tmdb",root)
    anime=load("anime",root);spot=load("spotlight-tmdb",root)
    masters={"movies":films.background(),"series":series_master(),"asia":asia_master(root/"assets/asia-continent-mask.png")}
    for group,palette in palettes.items():
        assert len(palette)==len(set(palette.values()))==sum(f["k"]==group for f in manifest)
    produced=0;preserved=0
    for f in manifest:
        path=output/f["path"];k=f["k"];ident=f["id"];title=f["title"]
        if not f["render"]:
            if render_only:continue
            old=f["old"].split("/collections-v2-spotlight-covers/",1)[-1]
            source=root/old
            if source.resolve()!=path.resolve():path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,path)
            assert source.read_bytes()==path.read_bytes()
            preserved+=1;continue
        if k in masters:
            assert f["accent"]==palettes[k][ident]
            colored=color_soft(masters[k],rgba_hex(f["accent"]))
            if ident=="series-miniseries":
                im=footer(colored,["Minisséries e","telefilmes","premiados"],films.FONT)
            else:im=series.render(colored,title) if k=="series" else films.render(colored,title)
        elif k=="spotlight":
            spec=sources[k][ident];im=spot.base_gradient(spot.STYLES[ident][1])
            raw=fetch(spec,cache).convert("RGB")
            photo=ImageOps.fit(raw,(742,H),Image.Resampling.LANCZOS,centering=tuple(spec["center"]))
            photo=ImageEnhance.Brightness(photo).enhance(spec["tone"])
            mask=Image.new("L",(742,1));mask.putdata([round(255*smooth(x/265)) for x in range(742)])
            im.paste(photo,(538,0),mask.resize(photo.size));spot.draw_title(im,title)
        elif k=="discover":
            kind,color,_=discover.DATA[ident]
            discover.DATA[ident]=(kind,color,["Grandes","produções em","evidência"])
            im=discover.render(ident,title)
        elif k=="moods":
            spec=sources[k][ident];raw=fetch(spec,cache).convert("RGB")
            if spec["exposure"]!=1:raw=ImageEnhance.Brightness(raw).enhance(spec["exposure"])
            im=moods.compose(title,raw,rgba_hex(spec["palette"]))
        elif k=="anime" and ident=="anime-vida-escolar":
            spec=sources[k][ident];raw=fetch(spec,cache).convert("RGBA")
            im,flags=anime.composition({"title":title},{"accent":spec["accent"]},raw)
            assert not flags,flags
        elif k=="anime" and ident=="anime-amadurecimento-e-juventude":
            spec=sources[k][ident]
            old_path=root/spec["base"]
            if not old_path.exists():old_path=cache/spec["file"]
            old=Image.open(old_path).convert("RGB")
            # Exactly the approved title-refinement pilot; keep the preapproved
            # right-hand character art, replace only the old left text layout.
            base=anime.backdrop(rgba_hex(spec["accent"])).convert("RGB")
            mask=Image.new("L",(W,1));mask.putdata([round(255*smooth((x-700)/45)) for x in range(W)])
            im=Image.composite(old,base,mask.resize((W,H)))
            im=footer(im,["Amadurecimento","e juventude"],anime.FONT,64,76)
        else:raise ValueError((k,ident))
        assert im.size==(W,H)
        path.parent.mkdir(parents=True,exist_ok=True);im.convert("RGB").save(path,"WEBP",quality=93,method=5)
        with Image.open(path) as check:assert check.format=="WEBP" and check.size==(W,H);check.verify()
        produced+=1
    print(f"Rendered {produced}; preserved {preserved} (render-only={render_only}).")
    assert produced==71 and (render_only or preserved==95)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--output-root",type=Path);p.add_argument("--asset-dir",type=Path)
    p.add_argument("--render-only",action="store_true")
    a=p.parse_args();run(a.root,a.output_root or a.root,a.asset_dir or a.root/".cover-source-cache",a.render_only)
