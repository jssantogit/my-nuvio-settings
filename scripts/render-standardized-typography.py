"""Render the current collection typography at one exact 68 px baseline.

Original motifs, photographic compositions and color grades are retained.
For anime, the original approved character pixels remain on the right;
only the old title region is recomposed using its deterministic backdrop.
Run from a checkout; optional cached sources permit offline reproduction.
"""
import argparse, importlib.util, itertools, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance

W,H=1280,720
WHITE=(246,243,239)
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SIZE=68
ROOT=Path(__file__).resolve().parents[1]

def load_file(path):
    spec=importlib.util.spec_from_file_location(path.stem,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def balanced(text,limit,max_lines=3,scale=1):
    font=ImageFont.truetype(FONT,SIZE*scale)
    d=ImageDraw.Draw(Image.new("RGB",(1,1)))
    words=text.split()
    for n in range(1,min(max_lines,len(words))+1):
        fits=[]
        for cuts in itertools.combinations(range(1,len(words)),n-1):
            bounds=(0,*cuts,len(words))
            lines=[" ".join(words[a:b]) for a,b in zip(bounds,bounds[1:])]
            widths=[d.textlength(l,font=font)/scale for l in lines]
            if max(widths)<=limit:fits.append((max(widths)-min(widths),max(widths),lines))
        if fits:return min(fits)[2]
    raise ValueError((text,limit))

def preferred(text,lines,limit,scale=1):
    font=ImageFont.truetype(FONT,SIZE*scale)
    d=ImageDraw.Draw(Image.new("RGB",(1,1)))
    if " ".join(lines)==text and max(d.textlength(l,font=font) for l in lines)<=limit*scale:
        return lines
    return balanced(text,limit,3,scale)

def draw_centered(im,lines,align="left",x=75,scale=1):
    font=ImageFont.truetype(FONT,SIZE*scale)
    d=ImageDraw.Draw(im);text="\n".join(lines);gap=round(SIZE*.12)*scale
    b=d.multiline_textbbox((0,0),text,font=font,spacing=gap,align=align)
    left=x*scale-b[0] if align=="left" else (im.width-(b[2]-b[0]))/2-b[0]
    top=(im.height-(b[3]-b[1]))/2-b[1]
    d.multiline_text((round(left),round(top)),text,font=font,spacing=gap,align=align,fill=WHITE)
    return im

def draw_footer(im,lines,x=76):
    font=ImageFont.truetype(FONT,SIZE)
    d=ImageDraw.Draw(im);txt="\n".join(lines)
    b=d.multiline_textbbox((0,0),txt,font=font,spacing=7)
    d.multiline_text((x-b[0],H-100-b[3]),txt,font=font,spacing=7,fill=WHITE)
    return im

def clear_anime_title(old,background,ident):
    # Original title occupies the bottom-left area, wholly separate from art.
    # The longer Bocchi title previously extended to x=700.
    limit=705 if ident=="anime-amadurecimento-e-juventude" else 588
    a=np.asarray(old).astype(np.float32);b=np.asarray(background).astype(np.float32)
    # Preserve approved RGB outside this region; blend only where old lettering
    # could exist, with soft boundaries on the plain deterministic background.
    x=np.arange(W);y=np.arange(H)
    horizontal=np.clip((limit+12-x)/12,0,1)
    vertical=np.clip((y-340)/20,0,1)*np.clip((645-y)/12,0,1)
    mask=vertical[:,None]*horizontal[None,:]
    return Image.fromarray(np.uint8(np.clip(np.rint(a*(1-mask[...,None])+b*mask[...,None]),0,255)),"RGB")

def render(root,out,cache):
    m=json.loads((root/"config/cover-typography-manifest.json").read_text())
    specs=json.loads((root/"config/cover-refinement-sources.json").read_text())
    # Exact prior artwork provenance, including prior photo paths and colors.
    prov=json.loads((root/"config/cover-typography-provenance.json").read_text())
    base=load_file(root/"scripts/render-approved-cover-batch.py")
    spot=base.load("spotlight-tmdb",root);discover=base.load("discover",root)
    moods=base.load("moods-tmdb",root);anime=base.load("anime",root)
    for r in m:
        if not r["typography_render"]:continue
        k,ident,title=r["k"],r["id"],r["title"]
        if k=="spotlight":
            sp=specs[k][ident];im=spot.base_gradient(spot.STYLES[ident][1])
            raw=base.fetch(sp,cache).convert("RGB")
            photo=ImageOps.fit(raw,(742,H),Image.Resampling.LANCZOS,centering=tuple(sp["center"]))
            photo=ImageEnhance.Brightness(photo).enhance(sp["tone"])
            mask=Image.new("L",(742,1));mask.putdata([round(255*base.smooth(x/265)) for x in range(742)])
            im.paste(photo,(538,0),mask.resize(photo.size))
            original_lines={
                "Em destaque":["Em destaque"],"Diretor em destaque":["Diretor em","destaque"],
                "Artista em destaque":["Artista em","destaque"],"Saga em destaque":["Saga em","destaque"],
                "Pulso cultural":["Pulso","cultural"],"Cinema de prestígio":["Cinema de","prestígio"],
                "Lendas do cinema":["Lendas","do cinema"],"Sessão nostalgia":["Sessão","nostalgia"],
            }[title]
            lines=preferred(title,original_lines,505);draw_centered(im,lines)
        elif k=="discover":
            kind,col,oldlines=discover.DATA[ident]
            im=discover.base(col);discover.motif(im,kind,col)
            lines=["Grandes","produções em","evidência"] if ident=="discover-anticipated" else preferred(title,oldlines,625,discover.S)
            draw_centered(im,lines,scale=discover.S)
            im=im.resize((W,H),Image.Resampling.LANCZOS)
        elif k=="moods":
            if ident in specs[k]:
                sp=specs[k][ident];raw=base.fetch(sp,cache).convert("RGB")
                if sp["exposure"]!=1:raw=ImageEnhance.Brightness(raw).enhance(sp["exposure"])
            else:
                sp=prov[k][ident]
                raw=base.fetch({"file":ident+".jpg","url":"https://image.tmdb.org/t/p/w1280"+sp["backdrop_path"]},cache).convert("RGB")
            im=moods.background(raw,base.rgba_hex(sp["palette"]))
            _,oldlines=moods.title_layout(title)
            lines=preferred(title,oldlines,980);draw_centered(im,lines,"center")
        elif k=="anime":
            sp=specs[k].get(ident,prov[k][ident]);oldpath=root/r["previous_path"]
            if not oldpath.exists():oldpath=cache/(ident+".webp")
            with Image.open(oldpath) as old:old=old.convert("RGB")
            background=anime.backdrop(base.rgba_hex(sp["accent"])).convert("RGB")
            im=clear_anime_title(old,background,ident)
            lines=balanced(title,660 if ident=="anime-amadurecimento-e-juventude" else 510)
            draw_footer(im,lines)
            # Pixel-exact source preservation on the entire rightmost 550 px.
            assert np.array_equal(np.asarray(im)[:,730:],np.asarray(old)[:,730:]),ident
        else:raise ValueError(k)
        assert r["font_px"]==SIZE and im.size==(W,H)
        p=out/r["path"];p.parent.mkdir(parents=True,exist_ok=True)
        im.save(p,"WEBP",quality=93,method=5)
        with Image.open(p) as ch:assert ch.size==(W,H) and ch.format=="WEBP";ch.verify()
        print(ident, " | ".join(lines),flush=True)
    print("Rendered",sum(r["typography_render"] for r in m),"covers")
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--root",type=Path,default=ROOT)
    a.add_argument("--output",type=Path);a.add_argument("--cache",type=Path)
    args=a.parse_args();render(args.root,args.output or args.root,args.cache or args.root/".typography-cache")
