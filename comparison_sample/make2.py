# Detailed flat-cartoon comparison strip: "How long can you survive without...?"
import math, subprocess, wave, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
from multiprocessing import Pool
S=2; CW=360; W=1080; H=1920; TOP=230; BADGE_END=760; LAB_END=860; SH=H-LAB_END
FB="/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
K=(28,24,32)
def F(px): return ImageFont.truetype(FB,int(px*S))
def P(v): return int(round(v*S))
def sc(c,f): return tuple(max(0,min(255,int(v*f))) for v in c)
def mix(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def ease(t): return 1-(1-t)**3
# ---------- shape engine (cel shading + outline) ----------
def pbox(p):
    k=p[0]
    if k in('e','r','ch'): return p[1:5]
    if k=='p': xs=[q[0] for q in p[1]]; ys=[q[1] for q in p[1]]; return min(xs),min(ys),max(xs),max(ys)
    if k=='c': w=p[5]/2; return min(p[1],p[3])-w,min(p[2],p[4])-w,max(p[1],p[3])+w,max(p[2],p[4])+w
def dprims(dr,prims,fill,ox,oy):
    for p in prims:
        k=p[0]
        if k=='e': dr.ellipse((P(p[1])-ox,P(p[2])-oy,P(p[3])-ox,P(p[4])-oy),fill=fill)
        elif k=='r': dr.rounded_rectangle((P(p[1])-ox,P(p[2])-oy,P(p[3])-ox,P(p[4])-oy),radius=P(p[5]),fill=fill)
        elif k=='ch': dr.chord((P(p[1])-ox,P(p[2])-oy,P(p[3])-ox,P(p[4])-oy),p[5],p[6],fill=fill)
        elif k=='p': dr.polygon([(P(x)-ox,P(y)-oy) for x,y in p[1]],fill=fill)
        elif k=='c':
            x1,y1,x2,y2,w=P(p[1])-ox,P(p[2])-oy,P(p[3])-ox,P(p[4])-oy,P(p[5])
            dr.line((x1,y1,x2,y2),fill=fill,width=w); r=w/2
            dr.ellipse((x1-r,y1-r,x1+r,y1+r),fill=fill); dr.ellipse((x2-r,y2-r,x2+r,y2+r),fill=fill)
def shape(img,prims,fill,line=True,shade=0.78,hi=1.0,d=None,lw=3,pattern=None,alpha=255):
    bs=[pbox(p) for p in prims]
    x0=min(b[0] for b in bs);y0=min(b[1] for b in bs);x1=max(b[2] for b in bs);y1=max(b[3] for b in bs)
    if d is None: d=max(3,min(x1-x0,y1-y0)*0.13)
    pad=lw+d+4; bx,by=P(x0-pad),P(y0-pad); w,h=P(x1+pad)-bx,P(y1+pad)-by
    if w<=0 or h<=0: return
    m=Image.new('L',(w,h),0); dprims(ImageDraw.Draw(m),prims,255,bx,by)
    lay=Image.new('RGB',(w,h),fill)
    if pattern: pattern(ImageDraw.Draw(lay),bx,by,w,h)
    if shade:
        sh=ImageChops.subtract(m,ImageChops.offset(m,-P(d),-P(d)))
        lay.paste(sc(fill,shade),mask=sh)
    if hi:
        hh=ImageChops.subtract(m,ImageChops.offset(m,P(d*.35),P(d*.35)))
        lay.paste(mix(fill,(255,255,255),.28),mask=hh)
    if line:
        o=ImageChops.subtract(m.filter(ImageFilter.MaxFilter(2*P(lw/2)*2+1 if lw>2 else 2*P(lw)+1)),m)
        img.paste(K,(bx,by),mask=o)
    if alpha<255: m=m.point(lambda v:v*alpha//255)
    img.paste(lay,(bx,by),mask=m)
def ln(img,pts,col,w):
    ImageDraw.Draw(img).line([(P(x),P(y)) for x,y in pts],fill=col,width=P(w),joint='curve')
def arc(img,box,a0,a1,col,w):
    ImageDraw.Draw(img).arc([P(v) for v in box],a0,a1,fill=col,width=P(w))
def glow(img,cx,cy,r,col,a):
    m=Image.new('L',(P(2*r),P(2*r)),0); ImageDraw.Draw(m).ellipse((0,0,P(2*r)-1,P(2*r)-1),fill=a)
    m=m.filter(ImageFilter.GaussianBlur(P(r/4)))
    img.paste(col,(P(cx-r),P(cy-r)),mask=m)
def vgrad(img,x0,y0,x1,y1,c1,c2):
    dr=ImageDraw.Draw(img)
    for y in range(P(y0),P(y1)):
        dr.line((P(x0),y,P(x1),y),fill=mix(c1,c2,(y-P(y0))/max(1,P(y1)-P(y0))))
def stripes(col,step=18,width=6,vertical=True):
    def f(dr,bx,by,w,h):
        s=P(step)
        for k in range(-(bx%s),w,s): dr.line((k,0,k,h),fill=col,width=P(width))
    def g(dr,bx,by,w,h):
        s=P(step)
        for k in range(-(by%s),h,s): dr.line((0,k,w,k),fill=col,width=P(width))
    return f if vertical else g
# ---------- character ----------
SKIN=(255,206,165)
def hand(img,x,y,ang,kind,skin,size=1.0):
    a=math.radians(ang); dx,dy=math.cos(a),math.sin(a); px,py=-dy,dx; z=size
    pr=[('e',x-19*z,y-19*z,x+19*z,y+19*z)]
    if kind=='open':
        for o,L in((-13,25),(-4.5,30),(4.5,29),(13,23)):
            bx,by=x+dx*10*z+px*o*z,y+dy*10*z+py*o*z
            pr.append(('c',bx,by,bx+dx*L*z,by+dy*L*z,10*z))
        pr.append(('c',x-px*15*z,y-py*15*z,x-px*30*z+dx*12*z,y-py*30*z+dy*12*z,11*z))
    else:
        pr.append(('c',x-px*14*z,y-py*14*z,x-px*16*z+dx*14*z,y-py*16*z+dy*14*z,11*z))
    shape(img,pr,skin,d=4*z,lw=2.6)
    if kind=='open':
        for o in(-8.75,0,8.75):
            ln(img,[(x+dx*16*z+px*o*z,y+dy*16*z+py*o*z),(x+dx*26*z+px*o*z,y+dy*26*z+py*o*z)],sc(skin,.55),2)
    else:
        for o in(-9,0,9):
            ln(img,[(x+dx*8*z+px*o*z,y+dy*8*z+py*o*z),(x+dx*17*z+px*o*z,y+dy*17*z+py*o*z)],sc(skin,.55),2)
def arm(img,sx,sy,ex,ey,hx,hy,sleeve,fore,skin,kind,ang,glove=None):
    shape(img,[('c',sx,sy,ex,ey,44)],sleeve,d=8)
    shape(img,[('c',ex,ey,hx,hy,38)],fore,d=7)
    if glove: shape(img,[('e',hx-22,hy-22,hx+22,hy+22),('c',hx,hy,hx+math.cos(math.radians(ang-70))*24,hy+math.sin(math.radians(ang-70))*24,14)],glove,d=6)
    else: hand(img,hx,hy,ang,kind,skin)
HAIR=[(-84,-5),(-89,-45),(-75,-82),(-50,-102),(-18,-114),(12,-112),(42,-104),(68,-88),(86,-58),(89,-20),(84,-5),(74,-30),(62,-50),(46,-40),(30,-60),(10,-46),(-10,-62),(-30,-46),(-48,-58),(-62,-36),(-74,-30)]
def head(img,cx,hy,c,t):
    skin=c.get('skin',SKIN)
    for s in(-1,1):
        shape(img,[('e',cx+s*76-16,hy-12,cx+s*76+16,hy+30)],skin,d=5)
        arc(img,(cx+s*76-8,hy-4,cx+s*76+8,hy+20),90 if s>0 else -90,270 if s>0 else 90,sc(skin,.6),2.5)
    shape(img,[('e',cx-80,hy-88,cx+80,hy+86)],skin,d=13)
    blush=mix(skin,(255,110,110),.35)
    if c.get('expr')=='puff':
        for s in(-1,1): shape(img,[('e',cx+s*52-30,hy+12,cx+s*52+30,hy+66)],skin,d=8)
        for s in(-1,1): shape(img,[('e',cx+s*56-18,hy+30,cx+s*56+18,hy+50)],blush,line=False,shade=0,hi=0)
    else:
        for s in(-1,1): shape(img,[('e',cx+s*50-16,hy+28,cx+s*50+16,hy+44)],blush,line=False,shade=0,hi=0)
    if not c.get('hidehair'):
        hs=c.get('hairfloat',0)
        pts=[(cx+x*1.0,hy+y*(1+ (hs if y<-60 else 0))) for x,y in HAIR]
        shape(img,[('p',pts)],c.get('hair',(95,58,32)),d=12)
        for q in((-40,-90,-20,-70),(10,-98,25,-78),(48,-88,58,-66)):
            ln(img,[(cx+q[0],hy+q[1]),(cx+q[2],hy+q[3])],sc(c.get('hair',(95,58,32)),.7),3)
    # eyes
    lx,ly=c.get('look',(0,0)); lid=c.get('lid',0.0)
    per=c.get('blinkp',3.7); ph=(t+c.get('bo',0))%per
    if ph<0.13: lid=max(lid,1-abs(ph-0.065)/0.065*0.9)
    for s in(-1,1):
        ex,ey=cx+s*32,hy+2
        shape(img,[('e',ex-19,ey-23,ex+19,ey+23)],(255,255,255),shade=.88,hi=0,d=4,lw=2.6)
        shape(img,[('e',ex-11+lx,ey-12+ly,ex+11+lx,ey+12+ly)],c.get('iris',(110,70,40)),line=False,d=3,shade=.7,hi=0)
        shape(img,[('e',ex-6+lx,ey-6+ly,ex+6+lx,ey+6+ly)],(20,15,20),line=False,shade=0,hi=0)
        shape(img,[('e',ex-6+lx+3,ey-8+ly,ex+lx+3,ey-2+ly)],(255,255,255),line=False,shade=0,hi=0)
        if lid>0.02:
            yl=ey-23+46*lid
            shape(img,[('r',ex-23,ey-28,ex+23,yl,3)],skin,line=False,shade=0,hi=0)
            hw=19*math.sqrt(max(0,1-((yl-ey)/23)**2))+1
            ln(img,[(ex-hw,yl),(ex+hw,yl)],K,3)
        if c.get('bags'):
            arc(img,(ex-17,ey+8,ex+17,ey+34),25,155,(150,100,170),3.5); arc(img,(ex-14,ey+14,ex+14,ey+38),35,145,(170,130,190),2.5)
        tilt={'happy':0,'worried':-11,'angry':10,'tired':-5,'puff':-8}.get(c.get('brow','happy'),0)
        by=hy-32-(4 if c.get('brow')=='worried' else 0)
        shape(img,[('c',ex-s*15,by-tilt*0.5*-1 if False else by+tilt*0.5,ex+s*15,by-tilt*0.5,9)],c.get('browc',sc(c.get('hair',(95,58,32)),.8)),line=False,shade=0,hi=0)
    shape(img,[('e',cx-11,hy+17,cx+11,hy+35)],sc(skin,.93),d=5,lw=2.4)
    mouth(img,cx,hy,c.get('expr','smile'),t,skin)
def mouth(img,cx,hy,e,t,skin):
    MD=(125,30,45); TO=(240,110,130)
    if e in('smile','grin'):
        w=38 if e=='grin' else 30
        shape(img,[('ch',cx-w,hy+34,cx+w,hy+84,0,180)],MD,shade=0,hi=0,lw=3)
        shape(img,[('r',cx-w+8,hy+59,cx+w-8,hy+66,2)],(255,255,255),line=False,shade=0,hi=0)
        shape(img,[('ch',cx-w*.5,hy+68,cx+w*.5,hy+90,180,360)],TO,line=False,shade=0,hi=0)
        ImageDraw.Draw(img).chord([P(cx-w),P(hy+34),P(cx+w),P(hy+84)],0,180,outline=K,width=P(3))
    elif e=='puff':
        shape(img,[('e',cx-9,hy+50,cx+9,hy+62)],MD,lw=2.5,shade=0)
    elif e=='chatter':
        o=3*abs(math.sin(t*20))
        shape(img,[('r',cx-30,hy+46-o,cx+30,hy+72+o,9)],MD,shade=0,hi=0)
        shape(img,[('r',cx-26,hy+48-o,cx+26,hy+57-o,3)],(255,255,255),line=False,shade=0,hi=0)
        shape(img,[('r',cx-26,hy+61+o,cx+26,hy+70+o,3)],(255,255,255),line=False,shade=0,hi=0)
        for k in(-13,0,13): ln(img,[(cx+k,hy+48-o),(cx+k,hy+70+o)],(150,150,150),1.6)
    elif e=='tongue':
        shape(img,[('e',cx-24,hy+44,cx+24,hy+78)],MD,shade=0,hi=0)
        sw=math.sin(t*3)*3
        shape(img,[('r',cx-14+sw,hy+60,cx+14+sw,hy+102,14)],TO,d=5,lw=2.6)
        ln(img,[(cx+sw,hy+70),(cx+sw,hy+92)],sc(TO,.7),2.5)
    elif e=='yawn':
        a=0.5+0.5*math.sin(t*1.3)
        shape(img,[('e',cx-18-4*a,hy+42,cx+18+4*a,hy+70+22*a)],MD,shade=0,hi=0)
        shape(img,[('ch',cx-12,hy+58+16*a,cx+12,hy+72+22*a,180,360)],TO,line=False,shade=0,hi=0)
    elif e=='frown':
        arc(img,(cx-26,hy+56,cx+26,hy+86),200,340,K,4)
        ln(img,[(cx-8,hy+60),(cx+8,hy+59)],sc(skin,.75),2)
def person(img,cx,fy,c,t):
    hy=fy-512; sy=hy+100; hipy=sy+190; skin=c.get('skin',SKIN)
    br=math.sin(t*2*math.pi/3.6)*2.0
    hy+=br*0.6; sy+=br*0.6
    if c.get('back'): c['back'](img,cx,hy,sy,hipy,fy,t)
    legs=c.get('legs',lambda t:(0,0))(t)
    for s,ang in((-1,legs[0]),(1,legs[1])):
        ax=cx+s*36+math.sin(math.radians(ang))*200; ay=fy-28-(1-math.cos(math.radians(ang)))*200
        if c.get('shorts'):
            mx,my=(cx+s*34+ax)/2,(hipy+ay)/2
            shape(img,[('c',mx,my,ax,ay,46)],skin,d=7)
            shape(img,[('c',cx+s*34,hipy-10,mx,my+8,64)],c['pants'],d=10,pattern=c.get('ppat'))
        else:
            shape(img,[('c',cx+s*34,hipy-10,ax,ay,60)],c['pants'],d=10,pattern=c.get('ppat'))
        if c.get('barefoot'):
            shape(img,[('e',ax-26+s*8,ay+4,ax+26+s*8,ay+30)],skin,d=5)
        else:
            sh=c.get('shoe',(70,55,50))
            shape(img,[('e',ax-36+s*12,ay-10,ax+36+s*12,ay+30)],sh,d=7)
            ln(img,[(ax-30+s*12,ay+18),(ax+30+s*12,ay+18)],(235,235,235),4)
    shape(img,[('r',cx-21,hy+55,cx+21,sy+12,8)],sc(skin,.86),shade=.8,hi=0)
    top=c.get('top',c['shirt'])
    shape(img,[('r',cx-78,sy-12,cx+78,hipy+16,48)],c['shirt'],d=14,pattern=c.get('spat'))
    if c.get('belt',True) and not c.get('coat'):
        shape(img,[('r',cx-74,hipy-4,cx+74,hipy+16,6)],sc(c['pants'],.7),hi=0,shade=0,lw=2.5)
        shape(img,[('r',cx-11,hipy-3,cx+11,hipy+15,3)],(230,190,70),lw=2,d=3)
    if c.get('collar',True):
        shape(img,[('p',[(cx-24,sy-12),(cx+24,sy-12),(cx,sy+24)])],skin,shade=0,hi=0,lw=2.5)
        for s in(-1,1): shape(img,[('p',[(cx+s*26,sy-14),(cx+s*44,sy-6),(cx+s*6,sy+30),(cx+s*2,sy+26)])],sc(c['shirt'],.9),d=4,lw=2.5)
    if c.get('deco'): c['deco'](img,cx,sy,hipy,t)
    head(img,cx,hy,c,t)
    if c.get('hat'): c['hat'](img,cx,hy,t)
    if c.get('front'): c['front'](img,cx,hy,sy,hipy,fy,t)
    for side,a in c['arms'](t,cx,sy,hy).items():
        s=-1 if side=='L' else 1
        arm(img,cx+s*66,sy+18,a[0],a[1],a[2],a[3],c.get('sleeve',c['shirt']),c.get('fore',skin),skin,a[4],a[5],c.get('glove'))
    if c.get('over'): c['over'](img,cx,hy,sy,hipy,fy,t)
    shape(img,[('e',cx-110,fy+10,cx+110,fy+36)],(0,0,0),line=False,shade=0,hi=0,alpha=0) if False else None
# ---------- scenes ----------
def ground_shadow(img,cx,y,w,col):
    shape(img,[('e',cx-w,y-14,cx+w,y+14)],col,line=False,shade=0,hi=0)
def flake(img,x,y,r,col=(255,255,255)):
    for a in(0,60,120):
        dx,dy=r*math.cos(math.radians(a)),r*math.sin(math.radians(a))
        ln(img,[(x-dx,y-dy),(x+dx,y+dy)],col,2.2)
def heart(img,x,y,r,col):
    shape(img,[('e',x-r,y-r*.6,x,y+r*.3),('e',x,y-r*.6,x+r,y+r*.3),('p',[(x-r*.97,y),(x+r*.97,y),(x,y+r*1.1)])],col,d=r*.25,lw=2.5)
def cloud(img,x,y,r,col):
    shape(img,[('e',x-r,y-r*.5,x+r*.2,y+r*.5),('e',x-r*.4,y-r*.9,x+r*.6,y+r*.3),('e',x,y-r*.5,x+r*1.1,y+r*.5)],col,lw=2.5,d=r*.2)
def scene_start(img):
    vgrad(img,0,0,CW,SH,(255,236,150),(255,200,90))
    for k in range(0,CW,40): ImageDraw.Draw(img).rectangle((P(k),0,P(k+20),P(SH)),fill=(255,226,130))
    vgrad(img,0,800,CW,SH,(200,130,70),(160,95,50))
    for k in range(0,CW,60): ln(img,[(k,800),(k,SH)],(140,85,45),2)
    ln(img,[(0,800),(CW,800)],K,3)
    ln(img,[(-10,60),(90,100),(190,80),(290,110),(380,70)],K,2.5)
    cols=[(240,70,70),(70,150,240),(80,200,110),(250,200,50)]
    pts=[(-10,60),(90,100),(190,80),(290,110),(380,70)]
    for k in range(16):
        u=k/16*4; i=int(u); f=u-i; x=pts[i][0]+(pts[i+1][0]-pts[i][0])*f; y=pts[i][1]+(pts[i+1][1]-pts[i][1])*f
        shape(img,[('p',[(x-11,y),(x+11,y),(x,y+28)])],cols[k%4],d=4,lw=2)
    for bx,by,bc in((60,250,(240,70,70)),(300,220,(70,150,240)),(330,330,(160,90,220))):
        ln(img,[(bx,by+52),(bx+8,by+120),(bx-4,by+190)],(90,90,90),2)
        shape(img,[('e',bx-34,by-42,bx+34,by+48)],bc,d=10)
        shape(img,[('p',[(bx-7,by+56),(bx+7,by+56),(bx,by+46)])],bc,d=2,lw=2)
        shape(img,[('e',bx-18,by-28,bx-6,by-8)],(255,255,255),line=False,shade=0,hi=0)
    # gift box
    shape(img,[('r',250,700,340,790,4)],(80,170,230),d=10); shape(img,[('r',288,700,302,790,1)],(250,210,60),d=2,lw=2)
    shape(img,[('r',244,688,346,712,4)],(70,150,210),d=5)
    ground_shadow(img,180,960,120,(140,85,45))
def scene_air(img):
    vgrad(img,0,0,CW,SH,(70,170,225),(15,55,120))
    for k,(x,w) in enumerate(((40,40),(150,60),(270,45))):
        m=Image.new('L',img.size,0); ImageDraw.Draw(m).polygon([(P(x),0),(P(x+w),0),(P(x+w*2.5),P(SH)),(P(x+w*1.2),P(SH))],fill=40)
        img.paste((180,230,255),mask=m.filter(ImageFilter.GaussianBlur(P(8))))
    vgrad(img,0,900,CW,SH,(230,205,140),(200,170,110))
    for k in range(30): shape(img,[('e',(k*53)%CW,905+(k*37)%120,(k*53)%CW+5,909+(k*37)%120)],(180,150,95),line=False,shade=0,hi=0)
    shape(img,[('e',250,870,340,940)],(120,120,130),d=12); shape(img,[('e',10,890,80,940)],(110,110,120),d=10)
    shape(img,[('e',300,880,360,930)],(240,120,140),d=8)
def scene_cold(img):
    vgrad(img,0,0,CW,SH,(20,30,80),(80,120,190))
    for k in range(25):
        x,y=(k*67)%CW,(k*41)%420; shape(img,[('e',x-2,y-2,x+2,y+2)],(255,255,220),line=False,shade=0,hi=0)
    glow(img,280,110,90,(220,230,255),90); shape(img,[('e',250,80,310,140)],(250,250,235),d=8)
    shape(img,[('e',272,96,284,108)],(220,220,205),line=False,shade=0,hi=0)
    shape(img,[('p',[(-40,700),(90,330),(220,700)])],(110,130,180),d=20); shape(img,[('p',[(90,330),(60,400),(80,390),(95,420),(115,395),(125,410)])],(240,245,255),line=False,shade=0,hi=0)
    shape(img,[('p',[(150,700),(300,280),(450,700)])],(90,110,165),d=20); shape(img,[('p',[(300,280),(262,380),(285,365),(300,395),(318,365),(340,385)])],(240,245,255),line=False,shade=0,hi=0)
    for tx,ts in((40,1.0),(320,1.2),(250,0.7)):
        base=760
        shape(img,[('r',tx-8*ts,base-20*ts,tx+8*ts,base+10,2)],(100,70,50),d=3,lw=2)
        for k in range(3):
            w=(70-k*18)*ts; y=base-30*ts-k*55*ts
            shape(img,[('p',[(tx-w/2,y),(tx+w/2,y),(tx,y-80*ts)])],(40,110,80),d=8)
            shape(img,[('p',[(tx-w/4,y-40*ts),(tx+w/4,y-40*ts),(tx,y-80*ts)])],(245,250,255),line=False,shade=0,hi=0)
    vgrad(img,0,760,CW,SH,(235,242,255),(200,215,240))
    shape(img,[('e',-60,740,180,820),('e',140,750,420,830)],(245,248,255),d=12)
    ground_shadow(img,180,968,120,(185,200,230))
def scene_water(img):
    vgrad(img,0,0,CW,SH,(255,170,80),(255,225,140))
    shape(img,[('e',-60,600,240,760)],(235,170,90),d=20); shape(img,[('e',140,580,460,780)],(225,155,80),d=20)
    vgrad(img,0,720,CW,SH,(245,205,130),(225,175,100))
    shape(img,[('e',-40,700,420,800)],(245,205,130),line=False,shade=0,hi=0)
    for k in range(25): arc(img,((k*61)%CW,760+(k*43)%250,(k*61)%CW+24,770+(k*43)%250),200,340,(210,160,90),2)
    cx,cy=70,740
    shape(img,[('r',cx-16,cy-180,cx+16,cy+20,16),('c',cx-16,cy-80,cx-45,cy-80,26),('c',cx-45,cy-80,cx-45,cy-130,26),('c',cx+16,cy-110,cx+42,cy-110,24),('c',cx+42,cy-110,cx+42,cy-150,24)],(70,160,80),d=8)
    for k in range(6): ln(img,[(cx-6+k*2-5,cy-170+k*28),(cx-12+k*2-5,cy-174+k*28)],(240,240,200),1.5)
    shape(img,[('e',290,700,330,730)],(240,235,225),d=6)
    shape(img,[('e',180,850,250,880)],(205,160,95),line=False,shade=0,hi=0)
    ground_shadow(img,180,968,120,(205,155,85))
def scene_sleep(img):
    vgrad(img,0,0,CW,SH,(60,45,110),(40,30,80))
    for k in range(0,CW,30): ln(img,[(k,0),(k,760)],(55,42,100),3)
    shape(img,[('r',30,40,170,230,6)],(30,30,70),d=6,lw=5)
    glow(img,100,120,60,(200,210,255),60); shape(img,[('e',80,80,130,130)],(250,245,220),d=8)
    shape(img,[('e',95,74,140,120)],(30,30,70),line=False,shade=0,hi=0)
    for x,y in((50,70),(150,200),(60,200),(155,60)): flake(img,x,y,5,(255,255,200))
    ln(img,[(100,40),(100,230)],K,4); ln(img,[(30,135),(170,135)],K,4)
    shape(img,[('e',250,60,340,150)],(250,250,250),d=10); 
    for a in range(0,360,30): ln(img,[(295+36*math.cos(math.radians(a)),105+36*math.sin(math.radians(a))),(295+41*math.cos(math.radians(a)),105+41*math.sin(math.radians(a)))],K,2.5)
    ln(img,[(295,105),(295,78)],K,4); ln(img,[(295,105),(310,112)],K,4)
    shape(img,[('r',220,560,370,760,10)],(150,95,60),d=10)
    shape(img,[('r',228,520,370,575,20)],(245,245,255),d=8)
    shape(img,[('r',200,640,370,760,8)],(90,140,220),d=12)
    vgrad(img,0,760,CW,SH,(110,75,60),(85,55,45)); ln(img,[(0,760),(CW,760)],K,3)
    shape(img,[('r',10,620,80,760,4)],(130,85,55),d=8)
    shape(img,[('p',[(25,560),(65,560),(78,600),(12,600)])],(250,220,120),d=6); ln(img,[(45,600),(45,620)],K,4)
    glow(img,45,585,70,(255,230,150),70)
    ground_shadow(img,180,968,120,(70,45,35))
def scene_food(img):
    vgrad(img,0,0,CW,SH,(220,240,235),(190,220,215))
    for x in range(0,CW,45):ln(img,[(x,0),(x,620)],(170,200,195),2)
    for y in range(0,620,45):ln(img,[(0,y),(CW,y)],(170,200,195),2)
    shape(img,[('r',190,120,350,740,12)],(235,240,245),d=12)
    shape(img,[('r',202,135,338,725,8)],(250,252,255),shade=.92)
    glow(img,270,300,100,(255,255,220),80)
    for y in(300,460,600): shape(img,[('r',205,y,335,y+8,2)],(200,215,230),d=2,lw=2)
    shape(img,[('r',120,120,190,740,8)],(225,232,240),d=8); shape(img,[('r',172,360,182,480,4)],(160,170,180),d=3,lw=2)
    shape(img,[('e',300,590,330,600)],(250,230,150),d=2,lw=2)
    shape(img,[('r',-10,520,110,740,6)],(170,110,70),d=10); shape(img,[('r',-10,505,120,530,4)],(230,230,225),d=4)
    vgrad(img,0,740,CW,SH,(200,200,205),(170,170,180))
    for x in range(-40,CW,70):ln(img,[(x,740),(x+60,SH)],(150,150,160),2)
    ground_shadow(img,180,968,120,(150,150,160))
def scene_phone(img):
    vgrad(img,0,0,CW,SH,(150,215,170),(120,190,150))
    shape(img,[('r',30,90,150,200,4)],(250,245,230),d=6,lw=4); shape(img,[('e',60,120,120,180)],(240,130,90),line=False,shade=0,hi=0); shape(img,[('p',[(40,190),(90,140),(140,190)])],(70,160,110),line=False,shade=0,hi=0)
    shape(img,[('r',220,60,330,170,4)],(250,245,230),d=6,lw=4); shape(img,[('r',235,75,315,155,2)],(120,150,230),line=False,shade=0,hi=0)
    shape(img,[('r',-20,560,380,740,40)],(200,90,80),d=16); shape(img,[('r',-20,500,380,600,30)],(215,105,90),d=14)
    for x in(70,190,310): ln(img,[(x,520),(x,590)],sc((215,105,90),.75),3)
    vgrad(img,0,740,CW,SH,(170,130,95),(140,100,70)); ln(img,[(0,740),(CW,740)],K,3)
    shape(img,[('e',20,900,340,1010)],(80,140,200),d=10); shape(img,[('e',60,920,300,990)],(110,170,225),line=False,shade=0,hi=0)
    shape(img,[('r',320,380,340,740,6)],(60,60,60),d=4); shape(img,[('p',[(290,320),(370,320),(390,400),(270,400)])],(250,230,170),d=10)
    glow(img,330,420,80,(255,240,180),60)
# ---------- character configs ----------
def A(sx,sy,ex,ey,hx,hy,k,a): return (ex,ey,hx,hy,k,a)
def arms_wave(t,cx,sy,hy):
    w=math.sin(t*2*math.pi*1.2)*14
    return {'L':(cx-92,sy+105,cx-76,sy+170,'fist',100),
            'R':(cx+112,sy+50,cx+128+w*.6,sy-40,'open',-80+w)}
def party_hat(img,cx,hy,t):
    pts=[(cx-40,hy-85),(cx+30,hy-95),(cx-2,hy-185)]
    def pat(dr,bx,by,w,h):
        for k in range(-200,200,22): dr.line((P(cx-60)-bx,P(hy-180+k)-by,P(cx+60)-bx,P(hy-140+k)-by),fill=(250,210,60),width=P(7))
    shape(img,[('p',pts)],(240,80,120),d=8,pattern=pat)
    shape(img,[('e',cx-14,hy-200,cx+10,hy-176)],(255,255,255),d=5)
def deco_star(img,cx,sy,hipy,t):
    r=24;pts=[(cx+ (r if k%2==0 else r*.45)*math.cos(math.radians(-90+k*36)),sy+90+(r if k%2==0 else r*.45)*math.sin(math.radians(-90+k*36))) for k in range(10)]
    shape(img,[('p',pts)],(255,220,70),d=5,lw=2.5)
def goggles(img,cx,hy,t):
    shape(img,[('r',cx-84,hy-62,cx+84,hy-50,6)],(40,40,50),d=3,lw=2)
    for s in(-1,1): shape(img,[('e',cx+s*32-24,hy-76,cx+s*32+24,hy-38)],(120,220,240),d=6)
def arms_air(t,cx,sy,hy):
    p=math.sin(t*2*math.pi*.7)*16
    return {'L':(cx-120,sy+40+p*.5,cx-150,sy-30+p,'open',-120+p),
            'R':(cx+70,sy+70,cx+14,hy+34,'fist',-150)}
def beanie(img,cx,hy,t):
    shape(img,[('ch',cx-86,hy-110,cx+86,hy+40,180,360)],(220,50,60),d=14,pattern=stripes((190,35,50),14,4))
    shape(img,[('r',cx-90,hy-50,cx+90,hy-20,14)],(245,245,245),d=6)
    for a in range(0,360,45): shape(img,[('e',cx-14+12*math.cos(math.radians(a)),hy-128+12*math.sin(math.radians(a)),cx+14+12*math.cos(math.radians(a)),hy-100+12*math.sin(math.radians(a)))],(250,250,250),d=4,lw=2)
    for s in(-1,1): flake(img,cx+s*32,hy-34,0.1)
    for s in(-1,1): shape(img,[('c',cx+s*20,hy-36,cx+s*44,hy-34,9)],(235,245,255),line=False,shade=0,hi=0)
def scarf(img,cx,hy,sy,hipy,fy,t):
    sw=math.sin(t*2)*4
    shape(img,[('r',cx-62,sy-26,cx+62,sy+16,20)],(60,140,220),d=8,pattern=stripes((40,110,190),24,8))
    shape(img,[('p',[(cx+20,sy),(cx+52,sy),(cx+58+sw,sy+90),(cx+26+sw,sy+90)])],(60,140,220),d=6,pattern=stripes((40,110,190),24,8,False))
def coat_deco(img,cx,sy,hipy,t):
    ln(img,[(cx,sy+20),(cx,hipy+12)],sc((200,60,60),.6),3)
    for y in range(int(sy+40),int(hipy),40): shape(img,[('e',cx-16,y-6,cx-4,y+6)],(240,220,180),d=2,lw=2)
    for s in(-1,1): shape(img,[('r',cx+s*45-18,hipy-50,cx+s*45+18,hipy-20,4)],sc((200,60,60),.85),d=3,lw=2)
def arms_hug(t,cx,sy,hy):
    return {'L':(cx-92,sy+110,cx+42,sy+92,'fist',20),'R':(cx+92,sy+110,cx-42,sy+84,'fist',160)}
def breath(img,cx,hy,sy,hipy,fy,t):
    for k in range(3):
        ph=(t*0.6+k/3)%1
        r=10+ph*28; x=cx+50+ph*90; y=hy+60-ph*40
        a=int(200*(1-ph))
        if a>10: shape(img,[('e',x-r,y-r*.7,x+r,y+r*.7)],(235,245,255),line=False,shade=0,hi=0,alpha=a)
def cap(img,cx,hy,t):
    shape(img,[('ch',cx-84,hy-112,cx+84,hy+30,180,360)],(240,240,235),d=12)
    shape(img,[('r',cx-20,hy-50,cx+120,hy-34,8)],(220,220,215),d=4)
    shape(img,[('e',cx-8,hy-118,cx+8,hy-104)],(230,230,225),d=2,lw=2)
def arms_glass(t,cx,sy,hy):
    return {'L':(cx-100,sy+100,cx-86,sy+175,'fist',95),'R':(cx+108,sy+20,cx+62,hy-28,'fist',-140)}
def glass_over(img,cx,hy,sy,hipy,fy,t):
    gx,gy=cx+48,hy-60
    shape(img,[('p',[(gx-24,gy+40),(gx+24,gy+40),(gx+32,gy-40),(gx-32,gy-40)])],(215,240,250),d=6,lw=2.6)
    ln(img,[(gx-18,gy-30),(gx-14,gy+30)],(255,255,255),3)
    hand(img,cx+62,hy-28,-140,'fist',(255,175,140))
    ph=(t*0.8)%1; dy=gy+48+ph*ph*70
    shape(img,[('e',gx-6,dy-6,gx+6,dy+8),('p',[(gx-5,dy-2),(gx+5,dy-2),(gx,dy-14)])],(90,180,240),d=3,lw=2)
    for k,(sx,sy2) in enumerate(((-90,10),(85,-20))):
        ph2=(t*0.5+k*0.5)%1; x=cx+sx; y=hy+sy2+ph2*40
        shape(img,[('e',x-6,y-6,x+6,y+8),('p',[(x-5,y-2),(x+5,y-2),(x,y-15)])],(150,210,250),d=3,lw=2)
def mug_over(img,cx,hy,sy,hipy,fy,t):
    mx,my=cx+58,sy+70
    shape(img,[('r',mx-28,my-34,mx+28,my+30,8)],(240,240,240),d=7)
    shape(img,[('e',mx+20,my-18,mx+46,my+16)],(240,240,240),d=4)
    shape(img,[('e',mx+28,my-8,mx+38,my+6)],(80,60,130),line=False,shade=0,hi=0)
    shape(img,[('e',mx-24,my-38,mx+24,my-28)],(110,70,40),d=2,lw=2)
    hand(img,mx-26,my+6,0,'fist',SKIN)
    for k in range(2):
        ph=(t*0.5+k*0.5)%1; a=int(220*(1-ph))
        pts=[(mx-8+k*12+math.sin(ph*6+j)*6,my-40-j*10-ph*30) for j in range(5)]
        if a>10: ln(img,pts,(235,235,245),3)
def zzz(img,cx,hy,sy,hipy,fy,t):
    for k in range(3):
        ph=(t*0.35+k/3)%1; x=cx+80+ph*50+math.sin(ph*6)*8; y=hy-80-ph*170; sz=22+ph*26
        ImageDraw.Draw(img).text((P(x),P(y)),"Z",font=F(sz),fill=(255,255,255),anchor="mm",stroke_width=P(3),stroke_fill=K)
def arms_mug(t,cx,sy,hy):
    return {'L':(cx-92,sy+110,cx-82,sy+185,'fist',95),'R':(cx+95,sy+110,cx+32,sy+76,'fist',0)}
def plate_front(img,cx,hy,sy,hipy,fy,t):
    px,py=cx,sy+150
    shape(img,[('e',px-110,py-30,px+110,py+30)],(250,250,250),d=8)
    shape(img,[('e',px-75,py-18,px+75,py+18)],(232,236,240),line=False,shade=0,hi=0)
    arc(img,(px-75,py-18,px+75,py+18),180,360,(200,205,210),2)
    shape(img,[('e',px+10,py-4,px+18,py+2)],(220,180,120),line=False,shade=0,hi=0)
def plate_over(img,cx,hy,sy,hipy,fy,t):
    px,py=cx,sy+150
    hand(img,px-112,py,10,'fist',SKIN); hand(img,px+112,py,170,'fist',SKIN)
    a=0.5+0.5*math.sin(t*5)
    for k in range(3):
        r=20+k*14; arc(img,(cx-r-60,hipy-30-r,cx+r-60,hipy-30+r),120,240,(150,60,50),2.5+a*1.5)
        arc(img,(cx-r+60,hipy-30-r,cx+r+60,hipy-30+r),-60,60,(150,60,50),2.5+a*1.5)
def arms_plate(t,cx,sy,hy):
    return {'L':(cx-110,sy+90,cx-112,sy+150,'fist',10),'R':(cx+110,sy+90,cx+112,sy+150,'fist',170)}
def hood_back(img,cx,hy,sy,hipy,fy,t):
    shape(img,[('e',cx-96,sy-60,cx+96,sy+30)],(150,150,160),d=10)
def hoodie_deco(img,cx,sy,hipy,t):
    shape(img,[('r',cx-48,hipy-70,cx+48,hipy-16,14)],(140,140,150),d=5,lw=2.5)
    for s in(-1,1): ln(img,[(cx+s*16,sy+4),(cx+s*18,sy+60)],(240,240,240),3)
def phone_over(img,cx,hy,sy,hipy,fy,t):
    px,py=cx,sy+64
    glow(img,cx,sy+40,90,(140,210,255),30)
    shape(img,[('r',px-36,py-58,px+36,py+58,12)],(40,40,48),d=4)
    shape(img,[('r',px-29,py-48,px+29,py+46,6)],(110,190,255),line=False,shade=0,hi=0)
    for k in range(3): shape(img,[('r',px-22,py-38+k*28,px+22,py-20+k*28,4)],(230,245,255),line=False,shade=0,hi=0)
    hand(img,px-38,py+30,-30,'fist',SKIN); hand(img,px+38,py+30,-150,'fist',SKIN)
    for k in range(4):
        ph=(t*0.45+k/4)%1; x=cx+(-110 if k%2 else 110)+math.sin(ph*7+k)*10; y=sy+40-ph*300
        heart(img,x,y,12+ph*8,[(240,60,90),(255,120,150)][k%2])
def arms_phone(t,cx,sy,hy):
    return {'L':(cx-100,sy+105,cx-38,sy+94,'fist',-30),'R':(cx+100,sy+105,cx+38,sy+94,'fist',-150)}
def confetti(img,t):
    for k in range(18):
        ph=(t*0.25+k*0.137)%1; x=(k*71)%CW+math.sin(ph*9+k)*12; y=ph*SH
        a=ph*20+k; c=[(240,70,70),(70,150,240),(80,200,110),(250,200,50)][k%4]
        dx,dy=7*math.cos(a),4*math.sin(a)
        shape(img,[('p',[(x-dx,y-dy-4),(x+dx,y+dy-4),(x+dx,y+dy+4),(x-dx,y-dy+4)])],c,line=False,shade=0,hi=0)
def bubbles(img,t):
    for k in range(10):
        ph=(t*0.3+k*0.173)%1; x=(k*97)%CW+math.sin(ph*8+k)*10; y=SH-120-ph*(SH-80); r=5+(k%4)*4
        shape(img,[('e',x-r,y-r,x+r,y+r)],(200,235,255),lw=2,shade=.85,hi=0,d=r*.3)
        shape(img,[('e',x-r*.6,y-r*.6,x-r*.1,y-r*.1)],(255,255,255),line=False,shade=0,hi=0)
    for k in range(3):
        ph=(t*0.9+k/3)%1; x=176+math.sin(ph*6)*6; y=420-ph*260; r=4+k
        shape(img,[('e',x-r,y-r,x+r,y+r)],(210,240,255),lw=1.6,shade=0,hi=0)
    for k,(x,y,d) in enumerate(((60,700,1),(290,450,-1))):
        ox=((t*40*d+k*200)%500)-70 if d>0 else 430-((t*40+k*200)%500)
        c=[(250,150,50),(250,220,80)][k]
        shape(img,[('e',ox-26,y-14,ox+26,y+14),('p',[(ox-24*d,y),(ox-46*d,y-16),(ox-46*d,y+16)])],c,d=5,lw=2.5)
        shape(img,[('e',ox+12*d-4,y-6,ox+12*d+4,y+2)],(30,30,30),line=False,shade=0,hi=0)
    for k,x in enumerate((30,95,320)):
        pts=[(x+math.sin(t*1.5+j*0.6+k)*(4+j*2),SH-110-j*40) for j in range(7)]
        ln(img,pts,(40,140,80),14); ln(img,pts,(70,180,100),7)
def snow(img,t):
    for k in range(30):
        ph=(t*0.12+k*0.0337*3.1)%1; x=(k*53)%CW+math.sin(ph*10+k)*14; y=ph*SH; r=3+(k%3)*2.5
        flake(img,x,y,r)
def heat(img,t):
    for k in range(4):
        x=40+k*90; pts=[(x+math.sin(t*3+j*0.8+k)*6,640-j*30) for j in range(8)]
        ln(img,pts,(255,240,200),2)
    cx,cy=295,110; glow(img,cx,cy,120,(255,250,200),110)
    for k in range(12):
        a=math.radians(k*30+t*15); r1,r2=60,86+8*math.sin(t*3+k)
        ln(img,[(cx+r1*math.cos(a),cy+r1*math.sin(a)),(cx+r2*math.cos(a),cy+r2*math.sin(a))],(255,220,80),8)
    shape(img,[('e',cx-52,cy-52,cx+52,cy+52)],(255,215,70),d=10)
COLS=[None,
 dict(n="0",u="Seconds",lab="Start",bg=(250,190,40),scene=scene_start,fx=confetti,
      p=dict(shirt=(70,150,240),pants=(60,70,110),expr='grin',brow='happy',arms=arms_wave,hat=party_hat,deco=deco_star,bo=0.3)),
 dict(n="3",u="Minutes",lab="Air",bg=(60,150,225),scene=scene_air,fx=bubbles,fy=900,
      p=dict(shirt=SKIN,top=SKIN,collar=False,belt=False,pants=(240,90,80),shorts=True,barefoot=True,ppat=stripes((255,255,255),16,4),expr='puff',brow='worried',arms=arms_air,look=(0,-4),hat=None,over=lambda *a:goggles(a[0],a[1],a[2],a[-1]),hairfloat=0.15,
             legs=lambda t:(-12+10*math.sin(t*4),12-10*math.sin(t*4)),bo=1.1,sleeve=SKIN)),
 dict(n="3",u="Hours",lab="Freezing Cold",bg=(120,180,230),scene=scene_cold,fx=snow,
      p=dict(shirt=(200,60,60),coat=True,collar=False,pants=(50,60,90),shoe=(90,60,40),skin=(200,222,240),expr='chatter',brow='worried',arms=arms_hug,hat=beanie,hidehair=True,front=scarf,over=breath,glove=(60,140,220),deco=coat_deco,browc=(235,245,255),bo=2.0,sleeve=(200,60,60))),
 dict(n="3",u="Days",lab="Water",bg=(50,130,215),scene=scene_water,fx=heat,
      p=dict(shirt=(255,255,255),collar=False,pants=(190,160,110),shorts=True,skin=(255,175,140),expr='tongue',brow='worried',arms=arms_glass,hat=cap,hidehair=True,over=glass_over,look=(4,-8),bo=0.7,sleeve=(255,175,140))),
 dict(n="11",u="Days",lab="Sleep",bg=(110,80,180),scene=scene_sleep,fx=None,
      p=dict(shirt=(130,180,240),pants=(130,180,240),spat=stripes((100,150,220),20,6),ppat=stripes((100,150,220),20,6),shoe=(200,90,120),expr='yawn',brow='tired',lid=0.55,bags=True,arms=arms_mug,over=lambda *a:(mug_over(*a),zzz(*a)),bo=0.2,blinkp=2.4,belt=False)),
 dict(n="3",u="Weeks",lab="Food",bg=(240,130,50),scene=scene_food,fx=None,
      p=dict(shirt=(240,80,80),pants=(70,90,130),expr='frown',brow='worried',arms=arms_plate,front=plate_front,over=plate_over,look=(0,10),bo=1.6,collar=True)),
 dict(n="?",u="",lab="Your Phone",bg=(60,180,110),scene=scene_phone,fx=None,
      p=dict(shirt=(150,150,160),pants=(60,70,110),back=hood_back,deco=hoodie_deco,expr='grin',brow='happy',arms=arms_phone,over=phone_over,look=(0,12),collar=False,bo=0.9)),
 None]
# ---------- header + badge ----------
def header(i):
    c=COLS[i]; img=Image.new('RGB',(P(CW),P(LAB_END-TOP)),(30,30,34))
    if c is None: return img
    vgrad(img,0,0,CW,BADGE_END-TOP,mix(c['bg'],(255,255,255),.15),sc(c['bg'],.7))
    dr=ImageDraw.Draw(img)
    for k in range(-600,600,46): dr.line((P(k),0,P(k+530),P(530)),fill=sc(c['bg'],.9),width=P(14))
    vgrad(img,0,BADGE_END-TOP,CW,LAB_END-TOP,(255,255,255),(232,232,236))
    ln(img,[(0,BADGE_END-TOP),(CW,BADGE_END-TOP)],K,3); ln(img,[(0,LAB_END-TOP-1),(CW,LAB_END-TOP-1)],K,3)
    f=F(50 if len(c['lab'])<10 else 38)
    dr.text((P(CW/2+2),P((BADGE_END+LAB_END)/2-TOP+3)),c['lab'],font=f,fill=(190,190,195),anchor="mm")
    dr.text((P(CW/2),P((BADGE_END+LAB_END)/2-TOP)),c['lab'],font=f,fill=K,anchor="mm")
    return img
def badge(i):
    c=COLS[i]; R=150; sz=2*R+60; img=Image.new('RGBA',(P(sz),P(sz)),(0,0,0,0)); cx=cy=sz/2
    def hx(r,ox=0,oy=0): return [(P(cx+ox+r*math.cos(math.radians(60*k+30))),P(cy+oy+r*math.sin(math.radians(60*k+30)))) for k in range(6)]
    sh=Image.new('L',img.size,0); ImageDraw.Draw(sh).polygon(hx(R*1.13,6,10),fill=120)
    img.paste((0,0,0,255),mask=sh.filter(ImageFilter.GaussianBlur(P(8))))
    dr=ImageDraw.Draw(img)
    dr.polygon(hx(R*1.13),fill=K); dr.polygon(hx(R*1.1),fill=(255,255,255)); dr.polygon(hx(R*0.98),fill=K)
    m=Image.new('L',img.size,0); ImageDraw.Draw(m).polygon(hx(R*0.95),fill=255)
    g=Image.new('RGB',img.size); vgrad(g,0,0,sz,sz,(255,80,70),(180,15,25)); img.paste(g,mask=m)
    m2=Image.new('L',img.size,0); ImageDraw.Draw(m2).polygon(hx(R*0.82),fill=255)
    g2=Image.new('RGB',img.size); vgrad(g2,0,0,sz,sz,(250,60,55),(205,25,35)); img.paste(g2,mask=m2)
    gl=Image.new('L',img.size,0); ImageDraw.Draw(gl).ellipse((P(cx-R*.8),P(cy-R*1.3),P(cx+R*.8),P(cy-R*.15)),fill=55)
    img.paste((255,255,255,255),mask=ImageChops.multiply(gl,m2))
    if c['u']:
        n=c['n']; f=F(150 if len(n)<2 else 125)
        dr.text((P(cx+4),P(cy-38+6)),n,font=f,fill=(120,0,10),anchor="mm")
        dr.text((P(cx),P(cy-38)),n,font=f,fill=(255,255,255),anchor="mm")
        dr.text((P(cx),P(cy+72)),c['u'],font=F(38),fill=(255,255,255),anchor="mm",stroke_width=P(1),stroke_fill=(150,0,15))
    else:
        dr.text((P(cx+5),P(cy+7)),"?",font=F(200),fill=(120,0,10),anchor="mm"); dr.text((P(cx),P(cy)),"?",font=F(200),fill=(255,255,255),anchor="mm")
    return img
# ---------- timeline ----------
FPS=30; HOLD=3.4; MOVE=0.9; INTRO=1.4; N=6
DUR=INTRO+N*(HOLD+MOVE)+1.6; NF=int(DUR*FPS)
def camx(t):
    t-=INTRO
    if t<0: return 0.0
    k=min(int(t//(HOLD+MOVE)),N); r=t-k*(HOLD+MOVE); base=k*360
    if k>=N: return base
    if r<HOLD: return base+r*6
    return base+HOLD*6+(360-HOLD*6)*ease((r-HOLD)/MOVE)
def arrive(i):  # time column i becomes centered
    return 0.0 if i==1 else INTRO+(i-2)*(HOLD+MOVE)+HOLD+MOVE
CACHE={}
def get(i):
    if i not in CACHE:
        c=COLS[i]; bg=Image.new('RGB',(P(CW),P(SH)),(30,30,34))
        if c: c['scene'](bg)
        CACHE[i]=(header(i),bg,badge(i) if c else None)
    return CACHE[i]
def title():
    t=Image.new('RGB',(P(W),P(TOP)),(22,22,26)); d=ImageDraw.Draw(t)
    vgrad(t,0,0,W,TOP,(40,40,48),(18,18,22))
    d.text((P(W/2),P(80)),"HOW LONG CAN YOU",font=F(62),fill=(255,255,255),anchor="mm")
    d.text((P(W/2),P(160)),"SURVIVE WITHOUT...?",font=F(74),fill=(255,215,60),anchor="mm",stroke_width=P(3),stroke_fill=(120,70,0))
    ln(t,[(0,TOP-2),(W,TOP-2)],(255,215,60),4)
    return t
TITLE=None
def render(f):
    global TITLE
    if TITLE is None: TITLE=title()
    t=f/FPS; x=camx(t)
    fr=Image.new('RGB',(P(W),P(H)),(30,30,34))
    for i in range(int(x//CW),int((x+W)//CW)+1):
        if i<0 or i>=len(COLS): continue
        hd,bg,bd=get(i); ox=P(i*CW-x); c=COLS[i]
        fr.paste(hd,(ox,P(TOP)))
        sc_img=bg.copy()
        if c:
            if c.get('fx'): c['fx'](sc_img,t+i)
            person(sc_img,CW/2,c.get('fy',975),c['p'],t)
            ta=t-arrive(i); s=1.0
            if 0<=ta<0.5: s=1+0.14*math.sin(ta/0.5*math.pi)
            b=bd if s==1.0 else bd.resize((int(bd.width*s),int(bd.height*s)),Image.LANCZOS)
            hcx,hcy=ox+P(CW/2),P(TOP+(BADGE_END-TOP)/2+4)
            fr.paste(b,(hcx-b.width//2,hcy-b.height//2),b)
        fr.paste(sc_img,(ox,P(LAB_END)))
        ImageDraw.Draw(fr).line((ox,P(TOP),ox,P(H)),fill=K,width=P(3))
    fr.paste(TITLE,(0,0))
    return fr.resize((W,H),Image.LANCZOS).tobytes()
def audio():
    SR=44100; a=np.zeros(int(DUR*SR)+SR); tt=np.arange(len(a))/SR
    chords=[(261.6,329.6,392),(220,261.6,329.6),(174.6,220,261.6),(196,246.9,293.7)]
    for ci in range(int(DUR/2)+1):
        seg=slice(int(ci*2*SR),int((ci+1)*2*SR)); ts=tt[seg]-ci*2
        for fq in chords[ci%4]: a[seg]+=0.05*np.sin(2*np.pi*fq*ts)*np.exp(-ts*0.8)
        for b in range(4):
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
if __name__=="__main__":
    out=sys.argv[1]
    if len(sys.argv)>2 and sys.argv[2]=='still':
        for tt in map(float,sys.argv[3:]):
            Image.frombytes('RGB',(W,H),render(int(tt*FPS))).save(f"{out}_{tt:g}.png")
        sys.exit()
    audio()
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i","audio.wav",
       "-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-shortest",out],stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for b in pool.imap(render,range(NF),chunksize=6): p.stdin.write(b)
    p.stdin.close(); p.wait(); print("frames",NF,"dur",DUR)
