# Flat-cartoon "comparison strip" sample: How long can you survive without...?
import math, subprocess, wave, numpy as np, sys
from PIL import Image, ImageDraw, ImageFont
S=2; CW=360*S; H=1920*S; W=1080
FB="/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
def F(px): return ImageFont.truetype(FB, px*S)
K=(20,20,20); OL=7*S
TOP=230*S; BADGE_END=780*S; LAB_END=880*S
cols=[None,
 dict(n="0",u="Seconds",lab="Start",bg=(255,214,60),ic="happy"),
 dict(n="3",u="Minutes",lab="Air",bg=(90,170,235),ic="air"),
 dict(n="3",u="Hours",lab="Freezing Cold",bg=(170,225,250),ic="cold"),
 dict(n="3",u="Days",lab="Water",bg=(60,140,220),ic="water"),
 dict(n="11",u="Days",lab="Sleep",bg=(120,90,190),ic="sleep"),
 dict(n="3",u="Weeks",lab="Food",bg=(250,150,70),ic="food"),
 dict(n="?",u="",lab="Your Phone",bg=(80,200,120),ic="phone"),
 None]
strip=Image.new("RGB",(CW*len(cols),H),(30,30,34)); d=ImageDraw.Draw(strip)
def ctext(x,y,t,f,fill=(255,255,255),stroke=0,sf=K):
    d.text((x,y),t,font=f,fill=fill,anchor="mm",stroke_width=stroke,stroke_fill=sf)
def ell(cx,cy,rx,ry,fill,w=OL): d.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill=fill,outline=K,width=w)
def hexagon(cx,cy,r):
    pts=[(cx+r*math.cos(math.radians(60*i+30)),cy+r*math.sin(math.radians(60*i+30))) for i in range(6)]
    d.polygon([(cx+(x-cx)*1.12,cy+(y-cy)*1.12) for x,y in pts],fill=(255,255,255))
    d.polygon(pts,fill=(225,30,35)); 
    d.polygon([(cx+(x-cx)*.88,cy+(y-cy)*.88) for x,y in pts],fill=(240,45,45))
SKIN=(255,205,160)
def face(cx,cy,r,mood,skin=SKIN):
    ell(cx,cy,r,r,skin)
    # hair
    d.chord((cx-r,cy-r,cx+r,cy+r),200,340,fill=(90,55,30),outline=K,width=OL)
    ex=r*.38; ey=cy-r*.05
    if mood in("happy","phone"):
        for s in(-1,1): d.arc((cx+s*ex-22*S,ey-18*S,cx+s*ex+22*S,ey+18*S),200,340,fill=K,width=OL)
        d.chord((cx-r*.45,cy+r*.1,cx+r*.45,cy+r*.65),0,180,fill=(150,30,40),outline=K,width=OL)
    elif mood=="air":
        for s in(-1,1): ell(cx+s*ex,ey,16*S,20*S,(255,255,255),5*S); ell(cx+s*ex,ey+4*S,7*S,9*S,K,1)
        for s in(-1,1): ell(cx+s*r*.62,cy+r*.35,r*.28,r*.22,(240,120,120),5*S)
        d.line((cx-r*.15,cy+r*.45,cx+r*.15,cy+r*.45),fill=K,width=OL)
    elif mood=="cold":
        for s in(-1,1): d.line((cx+s*ex-18*S,ey,cx+s*ex+18*S,ey),fill=K,width=OL)
        for i in range(6):
            x0=cx-r*.4+i*r*.16; d.line((x0,cy+r*.45,x0+r*.08,cy+r*.38 if i%2 else cy+r*.52),fill=K,width=5*S)
    elif mood=="sleep":
        for s in(-1,1):
            ell(cx+s*ex,ey,22*S,20*S,(255,255,255),5*S); d.chord((cx+s*ex-22*S,ey-20*S,cx+s*ex+22*S,ey+20*S),180,360,fill=skin,outline=K,width=5*S)
            d.arc((cx+s*ex-24*S,ey+8*S,cx+s*ex+24*S,ey+36*S),20,160,fill=(110,80,140),width=6*S)
        ell(cx,cy+r*.5,r*.12,r*.16,(120,30,40),5*S)
    elif mood=="food":
        for s in(-1,1): ell(cx+s*ex,ey,14*S,18*S,(255,255,255),5*S); ell(cx+s*ex,ey+5*S,7*S,8*S,K,1)
        d.arc((cx-r*.35,cy+r*.35,cx+r*.35,cy+r*.75),200,340,fill=K,width=OL)
    elif mood=="water":
        for s in(-1,1): d.arc((cx+s*ex-20*S,ey-10*S,cx+s*ex+20*S,ey+20*S),200,340,fill=K,width=OL)
        d.chord((cx-r*.3,cy+r*.3,cx+r*.3,cy+r*.7),0,180,fill=(150,30,40),outline=K,width=OL)
        d.polygon([(cx-r*.1,cy+r*.52),(cx+r*.1,cy+r*.52),(cx,cy+r*.9)],fill=(230,110,130),outline=K)
def body(cx,top,color):
    d.rounded_rectangle((cx-150*S,top,cx+150*S,top+420*S),radius=110*S,fill=color,outline=K,width=OL)
def bubble(cx,cy,r): ell(cx,cy,r,r,(220,240,255),5*S); ell(cx-r*.35,cy-r*.35,r*.2,r*.2,(255,255,255),1)
def flake(cx,cy,r):
    for a in range(0,180,60):
        dx,dy=r*math.cos(math.radians(a)),r*math.sin(math.radians(a))
        d.line((cx-dx,cy-dy,cx+dx,cy+dy),fill=(255,255,255),width=6*S)
def drop(cx,cy,r,fill):
    d.polygon([(cx,cy-r*1.7),(cx-r*.87,cy-r*.5),(cx+r*.87,cy-r*.5)],fill=fill)
    d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=fill)
for i,c in enumerate(cols):
    x0=i*CW; cx=x0+CW//2
    if c is None: continue
    bg=c["bg"]
    # header area (gradient)
    for y in range(TOP,BADGE_END,4):
        t=(y-TOP)/(BADGE_END-TOP); col=tuple(int(v*(1-.25*t)) for v in bg)
        d.rectangle((x0,y,x0+CW,y+4),fill=col)
    hexagon(cx,TOP+250*S,150*S)
    if c["u"]:
        ctext(cx,TOP+205*S,c["n"],F(140 if len(c["n"])<3 else 110))
        ctext(cx,TOP+315*S,c["u"],F(38))
    else: ctext(cx,TOP+250*S,"?",F(190))
    d.rectangle((x0,BADGE_END,x0+CW,LAB_END),fill=(250,250,250))
    lf=F(52 if len(c["lab"])<10 else 40); ctext(cx,(BADGE_END+LAB_END)//2,c["lab"],lf,fill=K)
    d.rectangle((x0,LAB_END,x0+CW,H),fill=bg)
    ic=c["ic"]; fy=LAB_END+430*S
    # background decoration
    if ic=="air":
        d.rectangle((x0,LAB_END+150*S,x0+CW,H),fill=(40,110,190))
        for k,(bx,by,br) in enumerate([(-90,-280,30),(80,-330,22),(-40,-420,18),(110,-200,14)]): bubble(cx+bx*S,fy+by*S,br*S)
    if ic=="cold":
        for k in range(14): flake(x0+((k*137)%330+15)*S,LAB_END+((k*211)%1000+30)*S,(10+k%3*5)*S)
        d.rectangle((x0,H-250*S,x0+CW,H),fill=(245,250,255))
    if ic=="sleep":
        ctext(cx+110*S,fy-300*S,"Z",F(70),(255,255,255),4*S); ctext(cx+60*S,fy-380*S,"z",F(50),(255,255,255),3*S)
        for k in range(8): ell(x0+((k*97)%320+20)*S,LAB_END+((k*173)%300+40)*S,5*S,5*S,(255,250,200),1)
    if ic=="water":
        d.rectangle((x0,H-300*S,x0+CW,H),fill=(235,205,140))
        ell(cx+125*S,LAB_END+110*S,60*S,60*S,(255,220,60))
    if ic=="happy":
        for k in range(10):
            ell(x0+((k*131)%320+20)*S,LAB_END+((k*97)%400+40)*S,9*S,9*S,[(255,90,90),(80,160,255),(255,255,255)][k%3],1)
    # body + face
    bcol={"happy":(80,160,255),"air":(255,90,90),"cold":(255,255,255),"water":(255,240,200),"sleep":(150,200,255),"food":(255,90,90),"phone":(255,210,60)}[ic]
    body(cx,fy+150*S,bcol)
    skin=(180,210,240) if ic=="cold" else SKIN
    face(cx,fy,150*S,ic,skin)
    if ic=="cold":  # scarf + hat
        d.rounded_rectangle((cx-150*S,fy+120*S,cx+150*S,fy+185*S),radius=30*S,fill=(230,50,50),outline=K,width=OL)
        d.chord((cx-140*S,fy-210*S,cx+140*S,fy+40*S),180,360,fill=(230,50,50),outline=K,width=OL)
        ell(cx,fy-215*S,32*S,32*S,(255,255,255))
    if ic=="air":  # cheeks puffed: hands pinching nose
        ell(cx,fy+5*S,28*S,24*S,SKIN)
    if ic=="water":  # holding empty glass
        gx,gy=cx+105*S,fy+290*S
        d.polygon([(gx-45*S,gy-90*S),(gx+45*S,gy-90*S),(gx+33*S,gy+75*S),(gx-33*S,gy+75*S)],fill=(225,240,250),outline=K,width=OL)
        ell(gx-55*S,gy,38*S,38*S,SKIN)
        drop(cx-110*S,fy-250*S,40*S,(255,255,255))
    if ic=="food":
        px,py=cx,fy+330*S
        ell(px,py,150*S,56*S,(255,255,255)); ell(px,py,100*S,35*S,(235,235,235),4*S)
        for s in(-1,1): ell(px+s*150*S,py-20*S,38*S,42*S,SKIN)
        ctext(cx+100*S,fy+170*S,"",F(10))
    if ic=="phone":
        px,py=cx+95*S,fy+290*S
        d.rounded_rectangle((px-60*S,py-110*S,px+60*S,py+110*S),radius=20*S,fill=(40,40,45),outline=K,width=OL)
        d.rounded_rectangle((px-48*S,py-90*S,px+48*S,py+85*S),radius=10*S,fill=(120,200,255))
        ell(px-80*S,py+20*S,42*S,42*S,SKIN)
        for k,r in enumerate((25,45,65)):
            d.arc((px-r*S,py-140*S-r*S,px+r*S,py-140*S+r*S),225,315,fill=(255,255,255),width=10*S)
    if ic=="happy":
        for s in(-1,1): ell(cx+s*130*S,fy+250*S,42*S,42*S,SKIN)
    if ic=="sleep":
        d.rounded_rectangle((cx-170*S,fy+300*S,cx+170*S,fy+420*S),radius=50*S,fill=(255,255,255),outline=K,width=OL)
    # column separator
    d.line((x0,TOP,x0,H),fill=K,width=4*S)
strip=strip.resize((strip.width//S,H//S),Image.LANCZOS)
# fixed title bar
title=Image.new("RGB",(W,230),(25,25,28)); td=ImageDraw.Draw(title)
td.text((W//2,85),"HOW LONG CAN YOU",font=ImageFont.truetype(FB,64),fill=(255,255,255),anchor="mm")
td.text((W//2,165),"SURVIVE WITHOUT...?",font=ImageFont.truetype(FB,72),fill=(255,215,60),anchor="mm")
strip.paste(Image.new("RGB",(strip.width,230),(25,25,28)),(0,0))
SA=np.array(strip); TA=np.array(title)
FPS=30; HOLD=3.4; MOVE=0.9; INTRO=1.2; N=6
dur=INTRO+N*(HOLD+MOVE)+1.5; nf=int(dur*FPS)
def ease(t): return 1-(1-t)**3
def camx(t):
    t-=INTRO
    if t<0: return 0.0
    k=min(int(t//(HOLD+MOVE)),N); r=t-k*(HOLD+MOVE)
    base=k*360
    if k>=N: return base
    if r<HOLD: return base+r*8          # gentle drift while holding
    return base+HOLD*8+ (360-HOLD*8)*ease((r-HOLD)/MOVE)
out=sys.argv[1]; scale=float(sys.argv[2]) if len(sys.argv)>2 else 1
ow,oh=int(W*scale)//2*2,int(1920*scale)//2*2
# audio: soft music bed + whoosh on each move + pop on arrival
SR=44100; a=np.zeros(int(dur*SR)+SR)
tt=np.arange(len(a))/SR
chords=[(261.6,329.6,392),(220,261.6,329.6),(174.6,220,261.6),(196,246.9,293.7)]
for ci in range(int(dur/2)+1):
    seg=slice(int(ci*2*SR),int((ci+1)*2*SR)); ts=tt[seg]-ci*2
    for f in chords[ci%4]: a[seg]+=0.05*np.sin(2*np.pi*f*ts)*np.exp(-ts*0.8)
    for b in range(4):  # plucky arpeggio
        s0=int((ci*2+b*0.5)*SR); L=int(0.4*SR); tb=np.arange(L)/SR
        if s0+L<len(a): a[s0:s0+L]+=0.06*np.sin(2*np.pi*chords[ci%4][b%3]*2*tb)*np.exp(-tb*9)
rng=np.random.default_rng(1)
for k in range(N):
    s=INTRO+k*(HOLD+MOVE)+HOLD; i0=int(s*SR); L=int(MOVE*SR)
    nz=rng.standard_normal(L)*np.sin(np.linspace(0,np.pi,L))**2
    a[i0:i0+L]+=0.12*np.convolve(nz,np.ones(30)/30,"same")
    j=i0+L; tb=np.arange(int(.15*SR))/SR
    a[j:j+len(tb)]+=0.35*np.sin(2*np.pi*(900-2500*tb)*tb)*np.exp(-tb*30)
a=a/np.abs(a).max()*0.8
with wave.open("audio.wav","w") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((a*32767).astype(np.int16).tobytes())
p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920","-r",str(FPS),"-i","-",
  "-i","audio.wav","-vf",f"scale={ow}:{oh}:flags=lanczos","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-shortest",out],stdin=subprocess.PIPE)
for f in range(nf):
    x=min(int(round(camx(f/FPS))),SA.shape[1]-W); fr=SA[:,x:x+W].copy(); fr[:230]=TA
    # highlight the centered column with a white frame
    p.stdin.write(fr.tobytes())
p.stdin.close(); p.wait(); print("frames",nf,"dur",dur)
