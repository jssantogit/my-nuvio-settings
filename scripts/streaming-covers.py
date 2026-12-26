"""Retitle the two approved transmission templates without changing the photo."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import math,json
W,H=1280,720
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',68)
def background(c,center=(1110,170)):
 small=Image.new("RGB",(160,90));small.putdata([tuple(round(b+.18*math.exp(-2*(((x*8-center[0])/640)**2+((y*8-center[1])/520)**2))*v) for b,v in zip((15,16,19),c)) for y in range(90) for x in range(160)])
 return small.resize((W,H),Image.Resampling.BICUBIC)

for h,c in zip(json.loads(Path('collections.json').read_text())[:2],[(84,134,116),(113,151,115)]):
    f=next(f for f in h['folders'] if f['id'].endswith('streaming-recent'))
    path=Path('covers/'+f['coverImageUrl'].split('/covers/')[1].split('?')[0])
    im=Image.open(path).convert('RGB')
    box=(0,440,650,700)
    im.paste(background(c).crop(box),box)
    d=ImageDraw.Draw(im)
    b=d.textbbox((0,0),f['title'],font=F)
    assert b[2]-b[0]<600
    d.text((80-b[0],625-b[3]),f['title'],font=F,fill=(246,244,241))
    im.save(path,quality=94,method=6)
