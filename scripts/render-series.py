"""Séries V1: same neutral graphite family as Filmes, stacked screen planes."""
import importlib.util
import json
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops
ROOT=Path(__file__).resolve().parents[1]
W,H=1280,720
OUT=ROOT/"covers/v2/series"
# Exact typography of Filmes; keep invariant across the catalogue family.
spec=importlib.util.spec_from_file_location("films",ROOT/"scripts/render-movies.py")
films=importlib.util.module_from_spec(spec);spec.loader.exec_module(films)

def background():
    rng=random.Random(842)
    base=Image.new("RGB",(W,H))
    px=[]
    for y in range(H):
        for x in range(W):
            light=math.exp(-(((x-925)/560)**2+((y-80)/415)**2))
            k=round(13+16*light+rng.gauss(0,1.25))
            px.append((k,k,k+1))
    base.putdata(px)
    # Three angled dark screens, clipped naturally by the edge of the tile.
    # Build the planes from farthest to nearest with subtle highlights.
    for left,top in [(980,100),(865,230),(760,380)]:
        shift=.23
        box=(0,0,800,1000)
        panel=Image.new("L",(800,1000));d=ImageDraw.Draw(panel)
        d.rounded_rectangle(box,radius=22,fill=255)
        mask=panel.transform((W,H),Image.Transform.AFFINE,(1,.07,-left,shift,1,-shift*left-top),resample=Image.Resampling.BICUBIC)
        shadow=mask.filter(ImageFilter.GaussianBlur(12))
        shadow=shadow.point(lambda v:round(v*.19))
        base=Image.composite(Image.new("RGB",(W,H),(7,7,8)),base,shadow)
        surf=Image.new("RGB",(W,H));pixels=[]
        for y in range(H):
            for x in range(W):
                dist=y-top-shift*(left-x)
                light=math.exp(-max(0,dist)/185)
                k=round(15+26*light+0.7*math.sin(x*.071)+rng.gauss(0,.95))
                pixels.append((k,k,k+1))
        surf.putdata(pixels)
        base=Image.composite(surf,base,mask)
        # Narrow embossed edge, not a bright outline.
        rim=ImageChops.subtract(mask,mask.filter(ImageFilter.MinFilter(5)))
        rim=rim.point(lambda v:round(v*.42))
        base=Image.composite(Image.new("RGB",(W,H),(80,80,82)),base,rim)
    return base

def render(master,title):
    # Use same font, margins and fixed bottom baseline; longest series heading
    # needs slightly smaller type to stay within the shared two-line column.
    im=master.copy()
    from PIL import ImageFont
    d=ImageDraw.Draw(im)
    size=68
    words=title.split()
    while size>=48:
        f=ImageFont.truetype(films.FONT,size)
        if d.textlength(title,font=f)<=720:
            lines=[title];break
        pairs=[(" ".join(words[:i])," ".join(words[i:])) for i in range(1,len(words))]
        if pairs:
            lines=min(pairs,key=lambda p:max(d.textlength(l,font=f) for l in p))
            if max(d.textlength(l,font=f) for l in lines)<=720:break
        size-=1
    else: raise ValueError(title)
    value="\n".join(lines)
    b=d.multiline_textbbox((0,0),value,font=f,spacing=6)
    d.multiline_text((80-b[0],H-100-b[3]),value,font=f,spacing=6,fill=(246,243,239))
    return im

def main():
    folders=json.loads((ROOT/"config/series-preview.json").read_text())[0]["folders"]
    assert len(folders)==16 and len({f["id"] for f in folders})==16
    master=background()
    OUT.mkdir(parents=True,exist_ok=True)
    docs=ROOT/"docs";docs.mkdir(exist_ok=True)
    for folder in folders:
        path=OUT/(folder["id"]+"-v1.webp")
        render(master,folder["title"]).save(path,"WEBP",quality=90,method=6)
        with Image.open(path) as im:
            assert im.size==(W,H) and im.format=="WEBP"
            im.verify()
    for start in (0,12):
        chunk=folders[start:start+12]
        rows=math.ceil(len(chunk)/3)
        sheet=Image.new("RGB",(3*320+4*8,rows*180+(rows+1)*8),(5,5,5))
        for j,folder in enumerate(chunk):
            with Image.open(OUT/(folder["id"]+"-v1.webp")) as im:
                sheet.paste(im.resize((320,180),Image.Resampling.LANCZOS),(8+(j%3)*328,8+(j//3)*188))
        sheet.save(docs/f"series-contact-{start//12+1}.jpg",quality=90)
    print("16 capas Séries V1 validadas.")
if __name__=="__main__":
    main()
