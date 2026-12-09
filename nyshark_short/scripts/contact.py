"""Contact sheets: every frame of all shots at 360x640, 30 per sheet (6x5), frame numbers."""
import sys, os
from PIL import Image, ImageDraw, ImageFont
X='/tmp/claude-0/x'; OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True)
SH={1:(1,78),2:(79,101),3:(102,159),4:(160,186),5:(187,227),6:(228,267)}
frames=[]
for s,(a,b) in SH.items():
    for f in range(a,b+1): frames.append((s,f,f'{X}/shot{s}/frames/{f:04d}.png'))
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
W,H=360,640; C,R=6,5
for i in range(0,len(frames),30):
    sheet=Image.new('RGB',(W*C,H*R),'black'); d=ImageDraw.Draw(sheet)
    for j,(s,f,p) in enumerate(frames[i:i+30]):
        x,y=(j%C)*W,(j//C)*H
        if os.path.exists(p): sheet.paste(Image.open(p).convert('RGB').resize((W,H),Image.NEAREST),(x,y))
        else: d.text((x+20,y+300),'MISSING',fill='red',font=font)
        d.rectangle([x,y,x+120,y+28],fill='black'); d.text((x+4,y+2),f'S{s} f{f}',fill='yellow',font=font)
    sheet.save(f'{OUT}/sheet_{i//30+1:02d}.jpg',quality=80)
print(len(frames),'frames')
