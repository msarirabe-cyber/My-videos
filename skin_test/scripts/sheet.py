import sys
from PIL import Image, ImageDraw, ImageFont
d='/home/user/work/out/'; out=sys.argv[1]
V=[('mpfb_default','1  MPFB default skin'),('mpfb_up','2  MPFB upgraded skin'),('jake_up','3  Jake upgraded skin'),('jake_orig','Jake as he is now')]
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',30)
for shot in ('portrait','closeup'):
    W,H=720,960; S=Image.new('RGB',(W*4,H+60),(20,20,22)); dr=ImageDraw.Draw(S)
    for i,(v,t) in enumerate(V):
        S.paste(Image.open(f'{d}{v}_{shot}.png'),(i*W,60)); dr.text((i*W+20,14),t,font=f,fill=(255,255,255))
    S.save(f'{out}/skin_sheet_{shot}.jpg',quality=90)
    S.resize((S.width//2,S.height//2)).save(f'{out}/skin_sheet_{shot}_small.jpg',quality=88)
