"""pre-composite the picture shown on a TV for every global frame (+ its brightness for the glow light)
usage: feed_compose.py tvA"""
import sys, os, json, numpy as np
from PIL import Image, ImageFilter
ROOT='/home/user/My-videos/hijack_work'; W,H=480,360
F=lambda t:int(round(t*30))+1
rng=np.random.default_rng(1)
def load(p): return np.asarray(Image.open(p).convert('RGB').resize((W,H))).astype(float)/255
def sports(f): return load(f'{ROOT}/work/feeds/sports/{(f-1)%120+1:04d}.png')
def maskC(f):
    p=f'{ROOT}/work/feeds/mask_C_feed/{f:04d}.png'
    return load(p) if os.path.exists(p) else np.zeros((H,W,3))
def scifi(f):
    p=f'{ROOT}/work/feeds/scifi/{min(max(f,440),545):04d}.png'
    return load(p) if os.path.exists(p) else np.zeros((H,W,3))
def maskFG(f):
    p=f'{ROOT}/work/feeds/mask_FG_feed/{f:04d}.png'
    return load(p) if os.path.exists(p) else np.zeros((H,W,3))
def wobble(img,f,amp=6):
    y=np.arange(H); sh=(amp*np.sin(y/9.0+f*0.9)+amp*0.6*np.sin(y/31.0-f*0.4)).astype(int)
    out=np.stack([np.roll(img[i],sh[i],axis=0) for i in range(H)])
    band=(np.abs(((y+f*7)%120)-60)<4)[:,None,None]
    return np.where(band,np.clip(out*1.25+0.08,0,1),out)
def crt_off(k):
    # old CRT turning off: picture squeezes to a line, then a shrinking white dot
    img=np.zeros((H,W,3)); yy,xx=np.mgrid[0:H,0:W]
    if k<0.35:
        h=max(1,int(H*(1-k/0.35)*0.5)); img[H//2-h//2:H//2+h//2+1,:]=0.9
    else:
        r=max(0.5,14*(1-(k-0.35)/0.65)); img[((xx-W/2)**2+(yy-H/2)**2)<r*r]=1.0
    return img
def static(f):
    n=rng.random((H//2,W//2)); n=np.repeat(np.repeat(n,2,0),2,1)
    return np.stack([n]*3,-1)*0.9
black=np.full((H,W,3),[0.01,0.012,0.02])
def crt(img):
    sl=0.88+0.12*(np.arange(H)%3!=0)[:,None,None]      # scanlines
    y,x=np.mgrid[0:H,0:W]; v=1-0.35*(((x-W/2)/(W/2))**2+((y-H/2)/(H/2))**2)  # vignette
    return np.clip(img*sl*v[...,None]*1.05,0,1)
which=sys.argv[1]
out=f'{ROOT}/work/feeds/{which}'; os.makedirs(out,exist_ok=True)
lum=[]
for f in range(1,1600):
    t=(f-1)/30
    if which=='tvA':
        if t<3.30: img=sports(f)
        elif t<3.47: img=static(f)*(0.4+0.6*((f%2)==0))
        elif t<5.20: img=black
        elif t<5.60:
            k=(t-5.20)/0.4; img=maskC(f)*k+black*(1-k)
            if f%3==0: img=img*0.6+static(f)*0.4
        elif t<14.08: img=maskC(f)
        elif t<14.20: img=static(f)
        else: img=sports(f)
    elif which=='tvB':
        if t<17.85: img=scifi(f)
        elif t<18.0: img=static(f)
        elif t<19.5: img=maskC(min(440,F(8.2)+(f-F(18.0))))
        elif t<29.80:
            img=maskFG(f)
            if 25.15<=t<26.05: img=wobble(img,f)
        elif t<30.45: img=crt_off((t-29.80)/0.65)
        else: img=black*0
    elif which=='tvM':
        if t<45.55: img=sports(f)*0.9
        elif t<45.62: img=static(f)
        elif t<46.55: img=maskC(F(9.0)+(f-F(45.62)))*(0.75+0.25*((f//2)%2))
        elif t<46.65: img=static(f)
        else: img=sports(f)*0.9
    img=crt(img) if not (which=='tvB' and 29.8<=t) else img
    Image.fromarray((img*255).astype(np.uint8)).save(f'{out}/{f:04d}.png')
    lum.append(float(img.mean()))
json.dump(lum,open(f'{out}/lum.json','w'))
