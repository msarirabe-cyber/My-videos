import json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC='final.mp4'; OUT='/home/user/My-videos/outputs/sued_short_16x9_slow_nosubs.mp4'
FPS=30; SW,SH=1080,1920; CW,CH=1080,608; OW,OH=1920,1080; YMAX=842
K=[(0,760),(0.3,600),(0.56,600),(0.57,700),(1.26,700),(1.27,500),(1.8,300),(2.1,150),(2.4,700),(3.6,700),(4.4,250),(4.7,250),(5.0,300),(5.5,400),(6.0,450),(6.5,500),(7.0,550),(7.4,240),(8.0,240),(8.5,500),(9.0,450),(9.5,250),(10.0,250),
   (10.4,842),(10.7,842),(11.0,350),(11.5,400),(12.3,650),(12.5,650),(13.0,450),(13.5,150),(14.0,200),(14.5,450),(15.0,480),(16.0,450),(17.5,450),(18.0,300),(18.8,300),(19.4,842),(19.8,842),
   (20.0,50),(22.0,50),(22.5,300),(23.0,600),(23.5,550),(24.2,550),(25.0,500),(25.5,350),(26.0,500),(26.5,750),(27.0,500),(27.4,250),(30.0,200),(30.66,200),
   (30.67,250),(31.0,400),(31.5,100),(32.0,100),(32.5,150),(33.0,200),(33.5,550),(34.0,842),(34.5,750),(35.5,750),(36.0,400),(36.5,400),(37.0,500),(37.5,250),(38.0,450),(38.5,650),(39.0,500),(39.5,550),(40.0,550),(40.5,420),(41.0,400),(42,400)]
CUTS=[0.567,1.267,30.667]
n=int(round(41.3*FPS)); t=np.arange(n)/FPS
kt=np.array([k[0] for k in K]); ky=np.array([k[1] for k in K],float)
y=np.interp(t,kt,ky)
# smooth within segments between cuts (camera-like glide, no stop-start)
seg=np.searchsorted(np.array(CUTS),t,side='right'); ys=y.copy()
g=np.exp(-0.5*(np.arange(-12,13)/4.0)**2)
for s in np.unique(seg):
    m=seg==s; v=y[m]; p=np.pad(v,12,mode='edge'); ys[m]=np.convolve(p,g/g.sum(),'valid')
ys=np.clip(np.round(ys),0,YMAX).astype(int)
# captions (same grouping as the original post.py)
W=[]; ws=[]
for w in W:
    if ws and w['w'][0] in ',.' and len(w['w'])>1: ws[-1]=dict(w=ws[-1]['w']+w['w'],s=ws[-1]['s'],e=w['e'])
    else: ws.append(dict(w))
groups,cur=[],[]
for i,w in enumerate(ws):
    cur.append(w); nx=ws[i+1] if i+1<len(ws) else None
    if nx is None or len(cur)==3 or w['w'][-1] in '.,!?' or nx['s']-w['e']>.35 or (len(cur)==2 and sum(len(x['w']) for x in cur)+len(nx['w'])>16):
        groups.append(cur); cur=[]
CAPS=[]
for i,gp in enumerate(groups):
    end=min(groups[i+1][0]['s'],gp[-1]['e']+.4) if i+1<len(groups) else gp[-1]['e']+.4
    CAPS.append((gp[0]['s'],end,' '.join(x['w'] for x in gp).strip(',.').upper()))
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
dec=subprocess.Popen(['ffmpeg','-v','error','-i',SRC,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{OW}x{OH}','-r','24','-i','-','-i',SRC,'-map','0:v','-map','1:a','-c:v','libx264','-crf','18','-preset','medium','-pix_fmt','yuv420p','-af','atempo=0.8','-c:a','aac','-b:a','192k','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
f=0
while True:
    b=dec.stdout.read(SW*SH*3)
    if len(b)<SW*SH*3: break
    im=Image.frombuffer('RGB',(SW,SH),b); yy=ys[min(f,n-1)]
    im=im.crop((0,yy,CW,yy+CH)).resize((OW,OH),Image.LANCZOS)
    tt=(f-.5)/FPS; cap=[c for c in CAPS if c[0]<=tt<c[1]]
    if cap and False:
        d=ImageDraw.Draw(im); fs=78; font=ImageFont.truetype(FONT,fs)
        tw=d.textlength(cap[0][2],font=font)
        d.text(((OW-tw)/2,OH*.85),cap[0][2],font=font,fill='white',stroke_width=9,stroke_fill='black')
    enc.stdin.write(im.tobytes()); f+=1
enc.stdin.close(); enc.wait(); print('frames',f)
