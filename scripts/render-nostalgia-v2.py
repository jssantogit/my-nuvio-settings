"""Render 13 approved CRT covers, filling the entire screen (no letterbox).
Usage: python scripts/render-nostalgia-v2.py --root REPO --sources docs/nostalgia-production/selected-sources.json --cache CACHE --output OUT
"""
import argparse, hashlib, itertools, json, math, re, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
W,H=1280,720
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
WHITE=(246,243,239);SIZE=68;TITLE_X=80;TITLE_BOTTOM=620;TITLE_MAX=590;TV_LEFT=744
PALETTES={
 'cartoons-warner-looney':'#ac6f3b','cartoons-hanna-barbera':'#717d46',
 'cartoons-mgm-tex-avery':'#9b5351','cartoons-lantz-depatie':'#b96a8e',
 'cartoons-disney-classics':'#b58b48','cartoons-disney-tv':'#7568a1',
 'cartoons-cartoon-network':'#4f7da1','cartoons-nickelodeon':'#b86f47',
 'cartoons-fox-kids-jetix':'#975955','cartoons-dreamworks-tv':'#568f83',
 'cartoons-action-1980s':'#8d709f','cartoons-classics-1990s':'#719a6e',
 'cartoons-classics-2000s':'#4d8391'}
def mix(a,b,t):return tuple(round(x*(1-t)+y*t) for x,y in zip(a,b))
def color(hex):return tuple(int(hex[i:i+2],16) for i in (1,3,5))
def base(c):
 y,x=np.mgrid[0:H,0:W]
 t=.20*np.exp(-(((x-1100)/570)**2+((y-255)/440)**2))
 a=np.array([15,16,19]);b=np.array(c)
 return Image.fromarray(np.rint(a+(b-a)*t[...,None]).astype('uint8'),'RGB')
def title_layout(title):
 f=ImageFont.truetype(FONT,SIZE);d=ImageDraw.Draw(Image.new('RGB',(1,1)))
 # One long hyphenated compound exceeds 590px; wrap at its original hyphen.
 words=[]
 for word in title.split():
  if d.textlength(word,font=f)>TITLE_MAX and '-' in word:
   parts=word.split('-');words.extend([part+'-' for part in parts[:-1]]+[parts[-1]])
  else:words.append(word)
 for n in range(1,min(len(words),4)+1):
  possible=[]
  for cuts in itertools.combinations(range(1,len(words)),n-1):
   spans=(0,*cuts,len(words))
   lines=[' '.join(words[a:b]).replace('- ','-') for a,b in zip(spans,spans[1:])]
   widths=[d.textlength(l,font=f) for l in lines]
   if max(widths)<=TITLE_MAX:possible.append((max(widths)-min(widths),max(widths),lines))
  if possible:return min(possible)[2]
 raise ValueError(title)
def draw_title(im,title):
 d=ImageDraw.Draw(im);f=ImageFont.truetype(FONT,SIZE);lines=title_layout(title);text='\n'.join(lines)
 b=d.multiline_textbbox((0,0),text,font=f,spacing=6)
 x=TITLE_X-b[0];y=TITLE_BOTTOM-b[3]
 # The TV remains horizontally separated from every title (including widest).
 actual_right=TITLE_X+b[2]-b[0]
 assert TV_LEFT-actual_right>=72,(title,TV_LEFT-actual_right)
 assert TITLE_BOTTOM-(b[3]-b[1])>=350
 d.multiline_text((x,y),text,font=f,spacing=6,fill=WHITE)
 return lines,TV_LEFT-actual_right
def strip_borders(raw):
 """Trim only uniformly black padding rows/columns, never dark scene content."""
 a=np.asarray(raw.convert('RGB'))
 # Pad detector requires more than 99% of a row/col to be nearly black.
 dark=np.max(a,axis=2)<17
 rows=dark.mean(axis=1)>.99;cols=dark.mean(axis=0)>.99
 def edge(v):
  n=0
  while n<len(v) and v[n]:n+=1
  return n if n>=8 and n<len(v)*.18 else 0
 top,bottom,left,right=edge(rows),edge(rows[::-1]),edge(cols),edge(cols[::-1])
 return raw.crop((left,top,raw.width-right,raw.height-bottom)),[left,top,right,bottom]
def screen(raw,id):
 if id=='cartoons-lantz-depatie':
  # The original Pink Panther still has a decorative pawprint border and is
  # mostly white. Center the intact character on the original white matte.
  a=np.asarray(raw.convert('RGB'));mask=(a[:,:,0]>140)&(a[:,:,1]<180)&(a[:,:,2]>65)&(a[:,:,0]>a[:,:,1]+30)
  ys,xs=np.where(mask)
  assert len(xs)>100
  bbox=(max(0,int(xs.min())-35),max(0,int(ys.min())-35),min(raw.width,int(xs.max())+36),min(raw.height,int(ys.max())+36))
  art=ImageOps.contain(raw.crop(bbox),(432,243),Image.Resampling.LANCZOS)
  white=tuple(int(v) for v in np.median(a[raw.height//2,raw.width//4:raw.width//2],axis=0))
  scr=Image.new('RGB',(432,243),white);scr.paste(art,((432-art.width)//2,(243-art.height)//2))
  return scr,{'source_crop_box':list(bbox),'matte':'original white art background; pawprint border removed'}
 trimmed,borders=strip_borders(raw)
 # Exactly 16:9; fill the display rather than adding black letterbox bars.
 return ImageOps.fit(trimmed,(432,243),Image.Resampling.LANCZOS,centering=(.5,.5)),{'trimmed_source_padding':borders,'source_size':[raw.width,raw.height],'fit':'cover, no artificial bars'}
def render(raw,id,title,c):
 im=base(c);d=ImageDraw.Draw(im)
 body=mix((15,17,20),c,.20);edge=mix((22,24,27),c,.66)
 # Cabinet elevated and fixed far enough to the right of the title column.
 d.rounded_rectangle((TV_LEFT,98,1258,410),40,fill=body,outline=edge,width=4)
 d.rounded_rectangle((754,114,1198,369),25,fill=mix((13,15,17),c,.15),outline=mix(body,c,.38),width=3)
 src,details=screen(raw,id)
 mask=Image.new('L',src.size);ImageDraw.Draw(mask).rounded_rectangle((0,0,431,242),radius=20,fill=255)
 im.paste(src,(760,120),mask)
 d=ImageDraw.Draw(im)
 for cy in (179,233):
  d.ellipse((1210,cy,1240,cy+30),fill=mix(body,c,.35),outline=edge,width=2)
  d.line((1225,cy+7,1225,cy+16),fill=(210,202,190),width=2)
 for yy in range(281,354,10):d.line((1211,yy,1239,yy),fill=mix(body,c,.28),width=2)
 d.rounded_rectangle((797,408,856,421),5,fill=edge);d.rounded_rectangle((1138,408,1197,421),5,fill=edge)
 lines,gap=draw_title(im,title)
 details.update(lines=lines,title_to_tv_horizontal_gap_px=gap,screen_size=[432,243],font_px=68)
 return im,details
def run(root,sources,cache,out):
 d=json.loads((root/'config/collections-v2.json').read_text())
 f=next(h for h in d if h['id']=='hub-classic-cartoons')['folders'];by={r['id']:r for r in json.loads(sources.read_text())}
 assert len(f)==len(by)==len(PALETTES)==13 and {r['id'] for r in f}==set(by)==set(PALETTES)
 cache.mkdir(parents=True,exist_ok=True);result=[]
 for r in f:
  id=r['id'];a=by[id];url='https://image.tmdb.org/t/p/w1280'+a['backdrop_path'];rawp=cache/(id+'.jpg')
  if not rawp.exists():
   assert re.fullmatch(r'/[A-Za-z0-9_.-]+',a['backdrop_path'])
   rawp.write_bytes(urllib.request.urlopen(url,timeout=30).read())
  with Image.open(rawp) as opened:raw=opened.convert('RGB')
  im,details=render(raw,id,r['title'],color(PALETTES[id]));path='covers/v2/desenhos/'+id+'-v2-crt.webp';p=out/path;p.parent.mkdir(parents=True,exist_ok=True)
  im.save(p,'WEBP',quality=93,method=5)
  with Image.open(p) as ck:assert ck.size==(1280,720) and ck.format=='WEBP';ck.verify()
  result.append({**a,'title':r['title'],'path':path,'color':PALETTES[id],'source_url':url,'source_sha256':hashlib.sha256(rawp.read_bytes()).hexdigest(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),**details})
 assert len({x['sha256'] for x in result})==13 and len({x['backdrop_path'] for x in result})==13 and len({x['color'] for x in result})==13
 docs=out/'docs/nostalgia-production';docs.mkdir(parents=True,exist_ok=True)
 (docs/'artwork.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 for i in range(0,len(result),9):
  chunk=result[i:i+9];sheet=Image.new('RGB',(3*360+4*8,math.ceil(len(chunk)/3)*203+(math.ceil(len(chunk)/3)+1)*8),(8,10,12))
  for j,x in enumerate(chunk):sheet.paste(Image.open(out/x['path']).resize((360,203),Image.Resampling.LANCZOS),(8+(j%3)*368,8+(j//3)*211))
  sheet.save(docs/f'contact-{i//9+1}.jpg',quality=91,optimize=True)
 print('13 distinct covers; minimum title-to-TV horizontal gap:',min(r['title_to_tv_horizontal_gap_px'] for r in result),'px')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--sources',type=Path);p.add_argument('--cache',type=Path);p.add_argument('--output',type=Path)
 a=p.parse_args();run(a.root,a.sources or a.root/'docs/nostalgia-production/selected-sources.json',a.cache or a.root/'.nostalgia-source-cache',a.output or a.root)
