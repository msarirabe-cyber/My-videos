import json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC='final.mp4'; OUT='/home/user/My-videos/outputs/lawnchair_larry_16x9_zoom.mp4'
FPS=30; SW,SH=1080,1920; CW,CH=1080,608; OW,OH=1920,1080; YMAX=642
K=[(0,500),(0.4,240),(0.7,240),(1.0,640),(1.3,640),(1.6,300),(2.0,330),(2.5,550),(3.0,300),(3.5,400),(4.0,600),(5.5,600),(6.0,640),(8.39,640),
   (8.4,640),(8.7,640),(9.0,330),(9.5,640),(10.39,440),
   (10.4,560),(12.5,560),(13.0,640),(13.5,640),(14.0,560),(14.5,350),(15.0,520),(15.5,100),(16.0,400),(16.5,560),(17.0,560),(17.5,320),(18.0,300),(18.5,480),(19.0,480),(19.5,500),
   (20.0,640),(20.5,400),(21.0,300),(21.5,250),(22.0,450),(22.5,480),(23.0,450),(23.5,640),(24.0,250),(24.5,0),(26.0,0),(26.5,500),(27.0,640),(27.96,640),
   (27.97,300),(28.0,600),(28.5,300),(29.0,330),(29.5,300),(30.0,420),(30.5,640),(31.0,640),(31.5,300),(32.0,300),(32.5,400),(33.5,400),(34.0,500),(34.5,560),(35.0,640),(35.5,640),(36.0,400),(37.5,400),(38.0,640),(38.5,560),(39.12,560),
   (39.13,640),(41.0,640),(41.5,450),(42.0,500),(42.5,350),(43.0,450),(43.5,300),(44.0,640),(45.0,640),(45.5,500),(47.0,500),(47.5,640),(48.0,640),(48.5,500),(49.0,300),(49.5,500),(50.0,560),(50.5,560),(51.0,640),(53.0,640),(53.5,400),(54.0,560),(54.5,600),(55.0,640),(58,640)]
CUTS=[8.4,10.4,27.97,39.13]
n=int(round(57.5*FPS)); t=np.arange(n)/FPS
kt=np.array([k[0] for k in K]); ky=np.array([k[1] for k in K],float)
y=np.interp(t,kt,ky)
# smooth within segments between cuts (camera-like glide, no stop-start)
seg=np.searchsorted(np.array(CUTS),t,side='right'); ys=y.copy()
g=np.exp(-0.5*(np.arange(-12,13)/4.0)**2)
for s in np.unique(seg):
    m=seg==s; v=y[m]; p=np.pad(v,12,mode='edge'); ys[m]=np.convolve(p,g/g.sum(),'valid')
ys=np.clip(np.round(ys),0,YMAX).astype(int)
# captions (same grouping as the original post.py)
W=json.load(open('words.json')); ws=[]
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
enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{OW}x{OH}','-r',str(FPS),'-i','-','-i',SRC,'-map','0:v','-map','1:a','-c:v','libx264','-crf','18','-preset','medium','-pix_fmt','yuv420p','-c:a','copy','-shortest','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
f=0
while True:
    b=dec.stdout.read(SW*SH*3)
    if len(b)<SW*SH*3: break
    im=Image.frombuffer('RGB',(SW,SH),b); yy=ys[min(f,n-1)]
    im=im.crop((0,yy,CW,yy+CH)).resize((OW,OH),Image.LANCZOS)
    tt=(f-.5)/FPS; cap=[c for c in CAPS if c[0]<=tt<c[1]]
    if cap:
        d=ImageDraw.Draw(im); fs=78; font=ImageFont.truetype(FONT,fs)
        tw=d.textlength(cap[0][2],font=font)
        d.text(((OW-tw)/2,OH*.85),cap[0][2],font=font,fill='white',stroke_width=9,stroke_fill='black')
    enc.stdin.write(im.tobytes()); f+=1
enc.stdin.close(); enc.wait(); print('frames',f)
