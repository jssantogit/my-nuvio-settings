"""Filmes V1: shared matte graphite background, tone-on-tone film stock, left footer."""
import json
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
ROOT=Path(__file__).resolve().parents[1]
W,H=1280,720
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
OUT=ROOT/"covers/v2/filmes"

def background():
    # One monochrome master: soft directional studio light on matte graphite.
    rng=random.Random(842)
    base=Image.new("RGB",(W,H))
    pixels=[]
    for y in range(H):
        for x in range(W):
            light=math.exp(-(((x-925)/560)**2+((y-80)/415)**2))
            noise=rng.gauss(0,1.25)
            k=round(13+16*light+noise)
            pixels.append((k,k,k+1))
    base.putdata(pixels)
    # Authentic film-strip geometry (frame openings, marginal perforations).
    # Oversized crop partially exits right edge; avoid title region.
    strip=Image.new("L",(650,1600),255)
    dr=ImageDraw.Draw(strip)
    for y in range(-200,1600,270):
        dr.rounded_rectangle((105,y+18,545,y+248),radius=18,fill=0)
    for y in range(-100,1600,88):
        for x in (25,575):
            dr.rounded_rectangle((x,y,x+48,y+38),radius=9,fill=0)
    mask=strip.transform((W,H),Image.Transform.AFFINE,(1,.48,-1050,-.08,1,300),resample=Image.Resampling.BICUBIC)
    # Integrate material into the backdrop, with the illumination receding
    # towards the lower edge. No visible hard image-panel boundary.
    alpha=Image.new("L",(W,H))
    alpha.putdata([round(255*(.21+.66*math.exp(-(((x-1150)/640)**2+((y-120)/400)**2)))) for y in range(H) for x in range(W)])
    mask=ImageChops.multiply(mask,alpha)
    material=Image.new("RGB",(W,H))
    material.putdata([(min(255,r+35),min(255,g+35),min(255,b+35)) for r,g,b in pixels])
    return Image.composite(material,base,mask)

def layout(title):
    d=ImageDraw.Draw(Image.new("RGB",(1,1)))
    font=ImageFont.truetype(FONT,68)
    if d.textlength(title,font=font)<=720:
        return font,[title]
    words=title.split()
    lines=min(((" ".join(words[:i])," ".join(words[i:])) for i in range(1,len(words))),key=lambda p:max(d.textlength(l,font=font) for l in p))
    assert max(d.textlength(l,font=font) for l in lines)<=720
    return font,list(lines)

def render(master,title):
    im=master.copy()
    d=ImageDraw.Draw(im)
    f,lines=layout(title)
    value="\n".join(lines)
    gap=6
    b=d.multiline_textbbox((0,0),value,font=f,spacing=gap)
    # Optical left alignment and consistent fixed bottom baseline.
    x=80-b[0];y=H-100-b[3]
    d.multiline_text((x,y),value,font=f,spacing=gap,fill=(246,243,239))
    return im

def main():
    folders=json.loads((ROOT/"config/movies-preview.json").read_text())[0]["folders"]
    assert len(folders)==21 and len({f["id"] for f in folders})==21
    master=background()
    OUT.mkdir(parents=True,exist_ok=True)
    docs=ROOT/"docs";docs.mkdir(exist_ok=True)
    for i,folder in enumerate(folders):
        path=OUT/(folder["id"]+"-v1.webp")
        render(master,folder["title"]).save(path,"WEBP",quality=90,method=6)
        with Image.open(path) as im:
            assert im.size==(W,H) and im.format=="WEBP"
            im.verify()
    for start in (0,12):
        chunk=folders[start:start+12]
        sheet=Image.new("RGB",(3*320+4*8,math.ceil(len(chunk)/3)*180+(math.ceil(len(chunk)/3)+1)*8),(5,5,5))
        for j,folder in enumerate(chunk):
            with Image.open(OUT/(folder["id"]+"-v1.webp")) as im:
                sheet.paste(im.resize((320,180),Image.Resampling.LANCZOS),(8+(j%3)*328,8+(j//3)*188))
        sheet.save(docs/f"movies-contact-{start//12+1}.jpg",quality=90)
    print("21 capas Filmes V1 validadas.")
if __name__=="__main__":
    main()
