import sys, numpy as np
from PIL import Image, ImageDraw
dt=np.load(sys.argv[1]); half=200; res=0.25; H=float(sys.argv[3]) if len(sys.argv)>3 else 120
n=dt.shape[0]; i0=int((half-H)/res); i1=int((half+H)/res)
sub=dt[i0:i1,i0:i1]
img=np.zeros(sub.shape+(3,),np.uint8)
img[sub<=0.01]=(200,200,200); img[(sub>0.01)&(sub<4.2)]=(120,120,140); img[sub>=4.2]=(40,40,40)
im=Image.fromarray(img[::-1]).resize((960,960),Image.NEAREST); d=ImageDraw.Draw(im)
k=960/(2*H)
for v in range(-int(H)//20*20, int(H)+1, 20):
    x=(v+H)*k; d.line([(x,0),(x,960)],fill=(255,0,0) if v==0 else (90,0,0)); d.text((x+2,2),str(v),fill=(255,255,0))
    y=960-(v+H)*k; d.line([(0,y),(960,y)],fill=(255,0,0) if v==0 else (90,0,0)); d.text((2,y+2),str(v),fill=(255,255,0))
im.save(sys.argv[2])
