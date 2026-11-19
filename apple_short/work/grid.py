import sys
from PIL import Image, ImageDraw
im=Image.open(sys.argv[1]).convert('RGB'); X0,X1,Y0,Y1,st=map(float,sys.argv[3:8]); d=ImageDraw.Draw(im); W,H=im.size
x=X0
import math
v=math.ceil(X0/st)*st
while v<X1:
    px=(v-X0)/(X1-X0)*W; d.line([(px,0),(px,H)],fill=(255,255,255)); d.text((px+2,2),f'{v:g}',fill=(255,255,0)); v+=st
v=math.ceil(Y0/st)*st
while v<Y1:
    py=H-(v-Y0)/(Y1-Y0)*H; d.line([(0,py),(W,py)],fill=(255,255,255)); d.text((2,py+2),f'{v:g}',fill=(255,255,0)); v+=st
im.save(sys.argv[2])
