"""Anime outline pilot: official character PNG, no fade over face."""
import importlib.util
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops,ImageStat
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("anime_existing",ROOT/"scripts/render-anime.py")
anime=importlib.util.module_from_spec(spec);spec.loader.exec_module(anime)
W,H=1280,720
SOURCE={
 "anime-current-season":"https://frieren-anime.jp/assets/img/character/chara1_full1.png",
 "anime-classics":"https://images.microcms-assets.io/assets/79a305090571443fb06a9260d669fe02/2e68e024717c4eeeb471a0c287131c27/chara_goku.png",
 "anime-vida-cotidiana":"https://spy-family.net/assets/img/top/fv_2visual_c.png",
}
def outline(im, color):
    # Alpha matte, not a fade. An opaque character remains intact.
    alpha=im.getchannel("A")
    if alpha.getextrema()[0]>10:
        raise ValueError("Official art is not transparent; choose a different asset")
    coverage=ImageStat.Stat(alpha).mean[0]/255
    if coverage<.02 or coverage>.98:raise ValueError("Invalid alpha matte")
    box=alpha.getbbox()
    im=im.crop(box)
    # Leave the full face and silhouette visible; crop only where it meets
    # the bottom edge of the card.
    scale=min(680/im.width,975/im.height)
    im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS)
    layer=Image.new("RGBA",(W,H))
    x=min(W-im.width+20,max(590,round(990-im.width/2)))
    y=max(0,H-im.height+20)
    layer.alpha_composite(im,(x,y))
    a=layer.getchannel("A")
    # 5px outline; soft shadow outside silhouette only, never on the face.
    rim=ImageChops.subtract(a.filter(ImageFilter.MaxFilter(11)),a)
    shadow=a.filter(ImageFilter.GaussianBlur(15)).point(lambda p:round(p*.55))
    base=anime.backdrop(color)
    base.alpha_composite(Image.composite(Image.new("RGBA",(W,H),(0,0,0,255)),Image.new("RGBA",(W,H)),shadow))
    line=tuple(round(c*.52+223*.48) for c in color)
    base.alpha_composite(Image.composite(Image.new("RGBA",(W,H),(*line,255)),Image.new("RGBA",(W,H)),rim))
    base.alpha_composite(layer)
    return base
def main():
    folders={f["id"]:f for f in json.loads((ROOT/"config/anime-preview.json").read_text())[0]["folders"]}
    specs=json.loads((ROOT/"config/anime-characters.json").read_text())
    docs=ROOT/"docs/anime-outline-pilot";docs.mkdir(parents=True,exist_ok=True)
    sheet=Image.new("RGB",(976,560),(5,5,5))
    for i,(fid,url) in enumerate(SOURCE.items()):
        color=tuple(int(specs[fid]["accent"][j:j+2],16) for j in (1,3,5))
        im=anime.load_image(url)
        base=outline(im,color);d=ImageDraw.Draw(base)
        title=folders[fid]["title"]
        f=ImageFont.truetype(anime.FONT,72);lines=[];line=""
        for word in title.split():
            new=(line+" "+word).strip()
            if line and d.textlength(new,font=f)>520:
                lines.append(line);line=word
            else:line=new
        lines.append(line)
        txt="\n".join(lines);b=d.multiline_textbbox((0,0),txt,font=f,spacing=7)
        d.multiline_text((76-b[0],H-100-b[3]),txt,font=f,fill=(246,243,239),spacing=7)
        cover=base.convert("RGB")
        cover.save(docs/(fid+".webp"),"WEBP",quality=93)
        sheet.paste(cover.resize((480,270),Image.Resampling.LANCZOS),((i%2)*488+4,(i//2)*278+4))
        print(fid,im.size,im.getchannel("A").getextrema(),flush=True)
    sheet.save(docs/"preview.jpg",quality=93)
    (docs/"sources.json").write_text(json.dumps(SOURCE,indent=2)+"\n")
if __name__=="__main__":main()
