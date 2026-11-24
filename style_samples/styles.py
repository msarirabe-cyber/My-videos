# Same scene in 5 different 2D styles.
import sys, math, subprocess, wave, numpy as np
sys.path.insert(0,'/home/user/My-videos/comparison_sample')
import make2 as M
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont
from multiprocessing import Pool
M.S=1.5; P=M.P; W,H=1080,1920
ORIG=M.shape; STYLE='flat'; DEPTH=0.0
CFG={}
rng=np.random.default_rng(7)
def noise_tex(n,scale):
    small=rng.random((n//scale+2,n//scale+2))
    return np.array(Image.fromarray((small*255).astype(np.uint8)).resize((n,n),Image.BICUBIC)).astype(np.float32)/255
TN=3200
LOW=(noise_tex(TN,90)*0.6+noise_tex(TN,25)*0.4)
GRAIN=rng.random((TN,TN)).astype(np.float32)
PAPER=np.clip(0.5*noise_tex(TN,6)+0.5*GRAIN,0,1)
def crop(tex,bx,by,w,h):
    ys=(np.arange(h)+by)%TN; xs=(np.arange(w)+bx)%TN
    return tex[np.ix_(ys,xs)]
def fogc(c,amt=None):
    a=DEPTH*CFG['fog'] if amt is None else amt
    return M.mix(c,CFG['fogcol'],min(1,a))
def mask_of(prims,pad):
    bs=[M.pbox(p) for p in prims]
    x0=min(b[0] for b in bs);y0=min(b[1] for b in bs);x1=max(b[2] for b in bs);y1=max(b[3] for b in bs)
    bx,by=P(x0-pad),P(y0-pad); w,h=P(x1+pad)-bx,P(y1+pad)-by
    m=Image.new('L',(max(1,w),max(1,h)),0); M.dprims(ImageDraw.Draw(m),prims,255,bx,by)
    return m,bx,by,w,h,min(x1-x0,y1-y0)
def blur(m,r): return m.filter(ImageFilter.GaussianBlur(max(0.1,r)))
def shape(img,prims,fill,line=True,shade=0.78,hi=1.0,d=None,lw=3,pattern=None,alpha=255):
    if STYLE=='flat': return ORIG(img,prims,fill,line,shade,hi,d,lw,pattern,alpha)
    m,bx,by,w,h,size=mask_of(prims,40)
    if w<=1 or h<=1: return
    if d is None: d=max(3,size*0.13)
    if alpha<255: am=lambda mm: mm.point(lambda v:v*alpha//255)
    else: am=lambda mm: mm
    if STYLE=='soft':
        col=fogc(fill); lay=Image.new('RGB',(w,h),col)
        if pattern: pattern(ImageDraw.Draw(lay),bx,by,w,h)
        if shade:
            k=P(d*1.6); sh=ImageChops.subtract(m,ImageChops.offset(m,-k,-k)); sh=ImageChops.multiply(blur(sh,P(d*0.9)),m)
            lay.paste(fogc(M.mix(M.sc(fill,.55),(60,40,110),.25)),mask=sh)
            k2=P(d*2.6); sh2=ImageChops.multiply(blur(ImageChops.subtract(m,ImageChops.offset(m,-k2,-k2)),P(d*1.6)),m).point(lambda v:v*0.45)
            lay.paste(fogc(M.sc(fill,.6)),mask=sh2)
        if hi:
            k=P(d*0.9); hh=ImageChops.multiply(blur(ImageChops.subtract(m,ImageChops.offset(m,k,k)),P(d*0.6)),m)
            lay.paste(fogc(M.mix(fill,CFG['light'],.45)),mask=hh)
        if line:
            o=ImageChops.subtract(m.filter(ImageFilter.MaxFilter(3)),m).point(lambda v:v*0.35)
            img.paste(fogc(M.sc(fill,.35)),(bx,by),mask=o)
        img.paste(lay,(bx,by),mask=am(blur(m,0.7)))
    elif STYLE=='sil':
        col=fogc(CFG['silcol'])
        if fill in CFG.get('emit',()): col=fill
        img.paste(col,(bx,by),mask=am(blur(m,0.6)))
        if line or shade:
            dx,dy=CFG['sundir']; k=P(max(2,min(d*0.35,6)))
            r=ImageChops.subtract(m,ImageChops.offset(m,int(-dx*k),int(-dy*k)))
            img.paste(M.mix(CFG['rim'],col,DEPTH*0.6),(bx,by),mask=am(blur(r,1.2)))
    elif STYLE=='paper':
        col=M.mix(fill,(235,225,205),.12)
        sh=blur(ImageChops.offset(m,P(4),P(7)),P(5)).point(lambda v:v*0.45)
        img.paste((40,30,25),(bx,by),mask=am(sh))
        t=crop(PAPER,bx,by,w,h); arr=np.array(Image.new('RGB',(w,h),col)).astype(np.float32)
        arr*= (0.9+0.14*t)[...,None]
        lay=Image.fromarray(np.clip(arr,0,255).astype(np.uint8))
        if pattern: pattern(ImageDraw.Draw(lay),bx,by,w,h)
        if shade:
            k=P(d*0.6); s2=ImageChops.subtract(m,ImageChops.offset(m,-k,-k)); lay.paste(M.sc(col,.88),mask=s2)
        e=ImageChops.subtract(m,ImageChops.offset(m,P(1.5),P(1.5))); lay.paste(M.mix(col,(255,255,255),.55),mask=e)
        img.paste(lay,(bx,by),mask=am(m))
    elif STYLE=='water':
        col=fogc(fill)
        a=np.array(blur(m,P(2.5))).astype(np.float32)
        a=a+(crop(LOW,bx+50,by+70,w,h)-0.5)*170
        m2=Image.fromarray(((a>128)*255).astype(np.uint8)); m2=ImageChops.multiply(m2,m.filter(ImageFilter.MaxFilter(2*P(3)+1)))
        lw_=crop(LOW,bx,by,w,h)
        arr=np.array(Image.new('RGB',(w,h),col)).astype(np.float32)*(0.88+0.24*lw_)[...,None]
        lay=Image.fromarray(np.clip(arr,0,255).astype(np.uint8))
        if pattern: pattern(ImageDraw.Draw(lay),bx,by,w,h)
        if shade:
            k=P(d*1.3); sh=ImageChops.multiply(blur(ImageChops.subtract(m,ImageChops.offset(m,-k,-k)),P(d*0.4)),m2)
            lay.paste(M.mix(M.sc(col,.75),(80,70,140),.2),mask=sh.point(lambda v:v*0.8))
        ed=ImageChops.subtract(m2,m2.filter(ImageFilter.MinFilter(5))); lay.paste(M.sc(col,.7),mask=blur(ed,1.5).point(lambda v:min(255,v*1.4)))
        img.paste(lay,(bx,by),mask=am(m2.point(lambda v:v*0.93)))
        if line:
            o=ImageChops.subtract(m.filter(ImageFilter.MaxFilter(3)),m)
            o=ImageChops.offset(o,1,1).point(lambda v:v*0.55)
            img.paste((70,60,60),(bx,by),mask=o)
_ln=M.ln
def ln(img,pts,col,w):
    if STYLE=='sil': col=fogc(CFG['silcol'])
    if STYLE=='soft' or STYLE=='water': col=fogc(col)
    _ln(img,pts,col,w)
_arc=M.arc
def arc(img,box,a0,a1,col,w):
    if STYLE=='sil': col=fogc(CFG['silcol'])
    _arc(img,box,a0,a1,col,w)
def glow(img,cx,cy,r,col,a):
    R=r*1.6
    m=Image.new('L',(P(2*R),P(2*R)),0); o=P(R-r); ImageDraw.Draw(m).ellipse((o,o,P(2*R)-o,P(2*R)-o),fill=a)
    m=m.filter(ImageFilter.GaussianBlur(P(r/3)))
    img.paste(col,(P(cx-R),P(cy-R)),mask=m)
M.shape=shape; M.ln=ln; M.arc=arc; M.glow=glow
STY={
 'flat':dict(name="1  Flat vector",sky=((110,180,240),(205,232,250)),fog=0.0,fogcol=(200,225,245),light=(255,250,230),sun=(860,260,70,(255,225,80))),
 'soft':dict(name="2  Painted / semi-realistic",sky=((70,95,170),(255,185,120)),fog=0.75,fogcol=(250,190,140),light=(255,230,170),sun=(800,960,95,(255,240,190))),
 'sil':dict(name="3  Cinematic silhouette",sky=((35,25,75),(250,120,60)),fog=0.9,fogcol=(240,120,70),silcol=(30,18,40),rim=(255,190,110),sundir=(0.5,-0.2),sun=(560,900,190,(255,225,150)),emit=()),
 'paper':dict(name="4  Paper cut-out",sky=((140,200,235),(220,240,248)),fog=0.0,fogcol=(220,235,245),light=(255,255,240),sun=(860,260,75,(250,205,80))),
 'water':dict(name="5  Storybook watercolor",sky=((130,180,225),(240,235,220)),fog=0.35,fogcol=(235,232,225),light=(255,250,235),sun=(860,260,70,(250,200,110))),
}
def setd(v):
    global DEPTH; DEPTH=v
def sky(img):
    s1,s2=CFG['sky']
    if STYLE=='sil':
        M.vgrad(img,0,0,W,700,(30,22,70),(150,60,90)); M.vgrad(img,0,700,W,1150,(150,60,90),(255,170,90))
    else: M.vgrad(img,0,0,W,1150,s1,s2)
    sx,sy,sr,sc_=CFG['sun']
    M.glow(img,sx,sy,sr*3.2,M.mix(sc_,(255,255,255),.3),120 if STYLE in('soft','sil') else 70)
    if STYLE=='sil': M.glow(img,sx,sy,sr*1.7,(255,235,190),200)
    d=ImageDraw.Draw(img); d.ellipse((P(sx-sr),P(sy-sr),P(sx+sr),P(sy+sr)),fill=sc_)
    if STYLE=='flat': d.ellipse((P(sx-sr),P(sy-sr),P(sx+sr),P(sy+sr)),outline=M.K,width=P(3))
def clouds(img,t):
    setd(0.95)
    for k,(x,y,r) in enumerate(((150,330,85),(620,180,110),(980,470,70),(400,560,60))):
        xx=(x+t*(12+k*4))%1300-110
        c=(255,255,255) if STYLE!='sil' else (110,60,100)
        if STYLE=='soft': c=(255,225,210)
        shape(img,[('e',xx-r,y-r*.45,xx+r*.3,y+r*.45),('e',xx-r*.5,y-r*.85,xx+r*.6,y+r*.3),('e',xx,y-r*.5,xx+r*1.2,y+r*.45)],c,d=r*.22,lw=3)
def static_scene(img):
    sky(img)
    setd(0.9)
    shape(img,[('p',[(-50,1150),(120,760),(260,900),(420,700),(640,980),(760,820),(1130,1150)])],(110,130,175),d=40)
    if STYLE!='sil':
        for px,py in((120,760),(420,700),(760,820)):
            shape(img,[('p',[(px,py),(px-38,py+60),(px-14,py+48),(px,py+70),(px+18,py+46),(px+40,py+58)])],(245,248,255),line=False,shade=0,hi=0)
    if STYLE=='sil':
        M.glow(img,540,1080,500,(250,150,90),110)
    setd(0.65)
    shape(img,[('e',-300,1000,700,1300),('e',400,1030,1400,1320)],(90,150,95),d=40)
    for k in range(9):
        x=40+k*120+(k%2)*30; y=1060+(k%3)*18
        shape(img,[('r',x-4,y,x+4,y+30,2),('p',[(x-22,y+8),(x+22,y+8),(x,y-60)])],(50,110,70),d=6,lw=2)
    if STYLE=='sil': M.glow(img,540,1220,600,(240,130,80),70)
    setd(0.45)
    hx,hy=130,1270
    shape(img,[('r',hx+200,hy-260,hx+240,hy-150,3)],(150,80,70),d=8)
    shape(img,[('r',hx,hy-200,hx+300,hy,4)],(235,215,180),d=30)
    shape(img,[('p',[(hx-30,hy-190),(hx+150,hy-320),(hx+330,hy-190)])],(190,70,60),d=26)
    for k in range(8): ln(img,[(hx-10+k*42,hy-200),(hx+150,hy-312)],M.sc((190,70,60),.85) if STYLE!='flat' else (160,55,50),2)
    shape(img,[('r',hx+125,hy-110,hx+180,hy,3)],(120,80,55),d=8); shape(img,[('e',hx+164,hy-58,hx+172,hy-50)],(230,200,80),line=False,shade=0,hi=0)
    for wx in(hx+30,hx+215):
        shape(img,[('r',wx,hy-160,wx+60,hy-95,3)],(250,240,210),d=6)
        shape(img,[('r',wx+5,hy-155,wx+55,hy-100,2)],(150,200,235) if STYLE!='sil' else (255,200,120),line=False,shade=0.85,hi=0)
        ln(img,[(wx+30,hy-160),(wx+30,hy-95)],(250,240,210),3); ln(img,[(wx,hy-128),(wx+60,hy-128)],(250,240,210),3)
    setd(0.3)
    gc=(120,185,90)
    shape(img,[('e',-500,1180,1600,2600)],gc,d=60,line=False)
    shape(img,[('p',[(hx+150,1265),(hx+180,1265),(620,1920),(300,1920)])],(215,190,140),line=False,shade=0,hi=0)
    setd(0.15)
    for x in range(-20,1100,90):
        shape(img,[('r',x,1430,x+16,1540,3)],(170,120,80),d=4,lw=2)
    for y in(1455,1500): shape(img,[('r',-20,y,1100,y+12,3)],(180,130,90),d=3,lw=2)
    setd(0.12)
    tx,ty=880,1560
    shape(img,[('p',[(tx-30,ty),(tx+34,ty),(tx+22,ty-360),(tx-14,ty-360)]),('c',tx,ty-260,tx-90,ty-400,20),('c',tx+10,ty-300,tx+100,ty-420,18)],(120,80,55),d=14,pattern=None)
    for k in range(7): ln(img,[(tx-10+k*6-15,ty-20),(tx-6+k*6-15,ty-300)],(95,62,42) if STYLE!='sil' else None or (95,62,42),1.5)
    setd(0.1)
    fol=[('e',tx-230,ty-700,tx-20,ty-470),('e',tx-60,ty-780,tx+170,ty-520),('e',tx-170,ty-860,tx+90,ty-620),('e',tx+40,ty-640,tx+230,ty-430),('e',tx-200,ty-560,tx+60,ty-380)]
    shape(img,fol,(70,140,70),d=60)
    for k,(fx,fy,fr) in enumerate(((-120,-640,60),(30,-720,55),(110,-560,50),(-60,-520,55))):
        shape(img,[('e',tx+fx-fr,ty+fy-fr*.8,tx+fx+fr,ty+fy+fr*.8)],(90,165,80),d=fr*.4,lw=2)
    setd(0.0)
    r2=np.random.default_rng(3)
    for k in range(260):
        x=r2.uniform(0,W); y=r2.uniform(1580,1920); L=r2.uniform(18,40)
        c=[(80,150,60),(100,170,70),(60,130,55)][k%3]
        ln(img,[(x,y),(x+r2.uniform(-8,8),y-L)],c,2.5)
    for k in range(18):
        x=r2.uniform(20,W-20); y=r2.uniform(1600,1900)
        c=[(250,230,90),(240,110,120),(255,255,255)][k%3]
        for a in range(0,360,72): shape(img,[('e',x+9*math.cos(math.radians(a))-7,y+9*math.sin(math.radians(a))-7,x+9*math.cos(math.radians(a))+7,y+9*math.sin(math.radians(a))+7)],c,d=2,lw=1.6,shade=0.85,hi=0)
        shape(img,[('e',x-5,y-5,x+5,y+5)],(240,170,40),line=False,shade=0,hi=0)
def arms(t,cx,sy,hy):
    w=math.sin(t*2*math.pi*0.9)*14
    return {'L':(cx-92,sy+105,cx-76,sy+170,'fist',100),'R':(cx+112,sy+50,cx+128+w*.6,sy-40,'open',-80+w)}
PCFG=dict(shirt=(70,130,200),pants=(55,65,100),expr='smile',brow='happy',arms=arms,bo=0.4,iris=(80,110,60),
          deco=lambda img,cx,sy,hipy,t: None)
def draw_person(img,t):
    z=1.3; S0=M.S; M.S=S0*z
    cx,fy=520/z,1800/z
    setd(0)
    if STYLE!='sil':
        m=Image.new('L',(P(300),P(60)),0); ImageDraw.Draw(m).ellipse((0,0,P(300)-1,P(60)-1),fill=110)
        img.paste((40,60,30),(P(cx-150),P(fy-24)),mask=blur(m,P(8)))
    M.person(img,cx,fy,PCFG,t)
    M.S=S0
BG={}
def post(arr,style,t):
    a=arr.astype(np.float32)
    yy,xx=np.mgrid[0:H,0:W]; vig=1-0.35*(((xx-W/2)/(W*0.75))**2+((yy-H*0.45)/(H*0.7))**2)
    if style in('soft','sil'):
        br=np.clip(a.mean(2)-170,0,255)/85
        bl=np.array(Image.fromarray((a*br[...,None]).clip(0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(40))).astype(np.float32)
        a=a+bl*(0.55 if style=='soft' else 0.8)
        a*=vig[...,None]**(1.3 if style=='sil' else 1)
        g=GRAIN[:H,(int(t*97)%900):(int(t*97)%900)+W]
        a+=(g[...,None]-0.5)*10
        if style=='soft': a=a*np.array([1.04,1.0,0.94])
    if style=='paper':
        a*=(0.94+0.08*PAPER[:H,:W])[...,None]; a*=vig[...,None]**0.5
    if style=='water':
        a=a*(0.9+0.12*PAPER[100:100+H,200:200+W])[...,None]
        a=a*0.92+np.array([240,232,215])*0.08
    return np.clip(a,0,255).astype(np.uint8)
SEG=5.0; FPS=30; ORDER=['flat','soft','sil','paper','water']
def render(f):
    global STYLE,CFG
    si=f//int(SEG*FPS); t=(f%int(SEG*FPS))/FPS; style=ORDER[si]
    STYLE=style; CFG=STY[style]
    if style not in BG:
        im=Image.new('RGB',(P(W),P(H)),(0,0,0)); static_scene(im); BG[style]=im
    img=BG[style].copy()
    if t>=0: clouds(img,t+20)  # clouds behind? drawn on top of sky only region
    draw_person(img,t)
    if style=='sil':
        m=Image.new('L',img.size,0); ImageDraw.Draw(m).rectangle((0,P(1300),img.size[0],P(1700)),fill=50)
        img.paste((240,140,100),mask=blur(m,P(80)))
    # camera: slow push-in toward the person, alternating with slight pull
    u=t/SEG; e=u*u*(3-2*u)
    z=1.0+0.08*e if si%2==0 else 1.08-0.08*e
    cw,ch=img.size[0]/z,img.size[1]/z
    cx=img.size[0]*(0.5-0.02*e); cy=img.size[1]*0.55
    x0=min(max(0,cx-cw/2),img.size[0]-cw); y0=min(max(0,cy-ch/2),img.size[1]-ch)
    fr=img.resize((W,H),Image.LANCZOS,box=(x0,y0,x0+cw,y0+ch))
    a=post(np.array(fr),style,t)
    fr=Image.fromarray(a); d=ImageDraw.Draw(fr)
    fnt=ImageFont.truetype(M.FB,54)
    d.rounded_rectangle((60,70,W-60,170),radius=24,fill=(0,0,0))
    d.text((W/2,120),CFG['name'],font=fnt,fill=(255,255,255),anchor='mm')
    return fr.tobytes()
if __name__=='__main__':
    out=sys.argv[1]
    if len(sys.argv)>2 and sys.argv[2]=='still':
        for s in map(int,sys.argv[3:]):
            Image.frombytes('RGB',(W,H),render(s*int(SEG*FPS)+75)).save(f'{out}_{s}.png')
        sys.exit()
    NF=int(SEG*FPS)*len(ORDER)
    SR=44100; dur=NF/FPS; tt=np.arange(int(dur*SR))/SR; a=np.zeros_like(tt)
    chords=[(261.6,329.6,392),(220,261.6,329.6),(174.6,220,261.6),(196,246.9,293.7)]
    for ci in range(int(dur/2)+1):
        sl=slice(int(ci*2*SR),int((ci+1)*2*SR)); ts=tt[sl]-ci*2
        for fq in chords[ci%4]: a[sl]+=0.06*np.sin(2*np.pi*fq*ts)*np.exp(-ts*0.6)
    a=a/np.abs(a).max()*0.6
    with wave.open('audio.wav','w') as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((a*32767).astype(np.int16).tobytes())
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i","audio.wav",
       "-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-shortest",out],stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for b in pool.imap(render,range(NF),chunksize=5): p.stdin.write(b)
    p.stdin.close(); p.wait(); print('done',NF)
