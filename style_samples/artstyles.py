# 5 art styles: anime, chibi, rubber-hose, comic book, pixel art
import sys, math, subprocess, wave, numpy as np
sys.path.insert(0,'/home/user/My-videos/comparison_sample')
import make2 as M
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont
from multiprocessing import Pool
def _glow(img,cx,cy,r,col,a):
    R=r*1.7; m=Image.new('L',(M.P(2*R),M.P(2*R)),0); o=M.P(R-r)
    ImageDraw.Draw(m).ellipse((o,o,M.P(2*R)-o,M.P(2*R)-o),fill=a)
    img.paste(col,(M.P(cx-R),M.P(cy-R)),mask=m.filter(ImageFilter.GaussianBlur(M.P(r/3))))
M.glow=_glow
M.S=2; P=M.P; W,H=1080,1920; K=(25,20,30)
def blank(c=(0,0,0)): return Image.new('RGB',(P(W),P(H)),c)
def bez(p0,p1,p2,p3,n=24):
    out=[]
    for i in range(n+1):
        t=i/n; a=(1-t)**3; b=3*(1-t)**2*t; c=3*(1-t)*t*t; d=t**3
        out.append((a*p0[0]+b*p1[0]+c*p2[0]+d*p3[0],a*p0[1]+b*p1[1]+c*p2[1]+d*p3[1]))
    return out
def qb(p0,p1,p2,n=20): return [((1-t)**2*p0[0]+2*(1-t)*t*p1[0]+t*t*p2[0],(1-t)**2*p0[1]+2*(1-t)*t*p1[1]+t*t*p2[1]) for t in [i/n for i in range(n+1)]]
def taper(pts,w0,wm,w1):
    L=[];R=[];n=len(pts)
    for i,(x,y) in enumerate(pts):
        a=pts[max(0,i-1)];b=pts[min(n-1,i+1)]; dx,dy=b[0]-a[0],b[1]-a[1]; l=math.hypot(dx,dy) or 1
        u=i/(n-1); w=(w0+(wm-w0)*u*2) if u<.5 else (wm+(w1-wm)*(u-.5)*2)
        nx,ny=-dy/l*w/2,dx/l*w/2; L.append((x+nx,y+ny)); R.append((x-nx,y-ny))
    return L+R[::-1]
def poly(img,pts,col,line=True,lw=3,alpha=255):
    M.shape(img,[('p',pts)],col,line=line,shade=0,hi=0,lw=lw,alpha=alpha)
def ell(img,x0,y0,x1,y1,col,line=True,lw=3,alpha=255):
    M.shape(img,[('e',x0,y0,x1,y1)],col,line=line,shade=0,hi=0,lw=lw,alpha=alpha)
def fill(img,pts,col):  # no outline, raw polygon
    ImageDraw.Draw(img).polygon([(P(x),P(y)) for x,y in pts],fill=col)
def soft(img,cx,cy,r,col,a): M.glow(img,cx,cy,r,col,a)
def blinkv(t,times):
    for b in times:
        if abs(t-b)<0.09: return max(0,abs(t-b)/0.09)
    return 1
# ================= 1 ANIME =================
def anime(t):
    img=blank(); M.vgrad(img,0,0,W,H,(40,95,210),(175,220,255))
    soft(img,880,260,260,(255,255,240),150)
    ell(img,840,220,920,300,(255,255,250),line=False)
    for k,(x,y,r) in enumerate(((700,540,40),(610,640,22),(520,730,14))):
        poly(img,[(x+r*math.cos(math.radians(60*i)),y+r*math.sin(math.radians(60*i))) for i in range(6)],(255,255,255),line=False,alpha=50)
    def cloud(cx,cy,s):
        circ=[(-160,40,120),(-40,-30,150),(110,10,130),(220,70,90),(-260,90,80),(30,90,140)]
        M.shape(img,[('e',cx+(x-r)*s,cy+(y-r)*s+18,cx+(x+r)*s,cy+(y+r)*s+18) for x,y,r in circ],(175,195,235),line=False,shade=0,hi=0)
        M.shape(img,[('e',cx+(x-r)*s,cy+(y-r)*s,cx+(x+r)*s,cy+(y+r)*s-12) for x,y,r in circ],(255,255,255),line=False,shade=0,hi=0)
        M.shape(img,[('e',cx+(x-r*.6)*s,cy+(y-r*.8)*s,cx+(x+r*.4)*s,cy+(y-r*.1)*s) for x,y,r in circ[:3]],(255,255,255),line=False,shade=0,hi=0)
    cloud(260+t*8,1450,1.3); cloud(900-t*6,1650,1.1)
    poly(img,[(110,300),(140,300),(150,1920),(100,1920)],(35,40,80),line=False)
    for y in(420,470): poly(img,[(40,y),(220,y),(220,y+14),(40,y+14)],(35,40,80),line=False)
    for k in range(4):
        pts=qb((60+k*45,y_:=430+(k%2)*45),(600,520+k*40),(1200,380+k*30)); M.ln(img,pts,(35,40,80),3)
    for k in range(14):
        ph=(t*0.18+k*0.071)%1; x=(k*83)%W+math.sin(ph*8+k)*40+ph*120; y=ph*H; a=ph*12+k
        dx,dy=10*math.cos(a),6*math.sin(a)
        M.shape(img,[('e',x-11,y-6*abs(math.cos(a))-2,x+11,y+6*abs(math.cos(a))+2)],(255,190,215),line=False,shade=0,hi=0)
    cx=540; br=math.sin(t*2*math.pi/3.5)*3
    SK=(255,228,210); SKS=(240,180,168); HR=(60,48,92); HRS=(38,30,64); HRL=(125,115,185)
    sway=lambda i: math.sin(t*1.6+i*0.7)*7
    # back hair
    poly(img,[(360,720),(350,900),(355,1160+sway(1)),(420,1100),(450,1180+sway(2)),(540,700),(630,1180+sway(3)),(660,1100),(725,1160+sway(4)),(730,900),(720,720),(540,600)],HRS,lw=3.5)
    # torso
    poly(img,[(540,1150+br),(300,1250+br),(190,1330+br),(140,1920),(940,1920),(890,1330+br),(780,1250+br)],(40,50,90),lw=4)
    poly(img,[(300,1250+br),(190,1330+br),(140,1920),(250,1920),(270,1400)],(28,34,66),line=False)
    poly(img,[(470,1160+br),(540,1330+br),(610,1160+br)],(250,250,255),lw=3)
    poly(img,[(520,1220+br),(560,1220+br),(575,1300+br),(540,1340+br),(505,1300+br)],(210,40,60),lw=3)
    for s in(-1,1): poly(img,[(540+s*70,1155+br),(540+s*150,1230+br),(540+s*20,1360+br),(540+s*5,1300+br)],(52,64,112),lw=3)
    # neck
    poly(img,[(495,1000),(585,1000),(590,1185+br),(490,1185+br)],SK,lw=3)
    poly(img,[(495,1040),(585,1040),(588,1110),(540,1130),(492,1110)],SKS,line=False)
    # face
    face=[(395,820),(400,930),(425,1005),(480,1065),(540,1092),(600,1065),(655,1005),(680,930),(685,820),(675,740),(630,690),(540,670),(450,690),(405,740)]
    poly(img,face,SK,lw=3.5)
    for s in(-1,1): ell(img,540+s*150-18,880,540+s*150+18,950,SK,lw=3)
    poly(img,[(400,930),(425,1005),(480,1065),(540,1092),(470,1020),(430,950)],SKS,line=False)
    # blush
    for s in(-1,1):
        soft(img,540+s*92,985,48,(255,150,160),120)
        for k in range(3): M.ln(img,[(540+s*92-22+k*16,996),(540+s*92-12+k*16,976)],(240,120,130),2.5)
    # eyes
    v=blinkv(t,(1.7,4.1))
    for s in(-1,1):
        ex,ey=540+s*78,905
        if v<0.3:
            pts=qb((ex-s*42,ey+10),(ex,ey+28),(ex+s*50,ey+2)); poly(img,taper(pts,3,9,6),K,line=False); continue
        def Y(y): return ey+50-(ey+50-y)*v
        top=bez((ex-s*42,Y(ey-5)),(ex-s*25,Y(ey-55)),(ex+s*30,Y(ey-62)),(ex+s*50,Y(ey-28)))
        bot=bez((ex+s*50,Y(ey-28)),(ex+s*42,Y(ey+30)),(ex-s*10,Y(ey+52)),(ex-s*42,Y(ey-5)))
        white=top+bot
        m=Image.new('L',img.size,0); ImageDraw.Draw(m).polygon([(P(x),P(y)) for x,y in white],fill=255)
        lay=Image.new('RGB',img.size,(255,255,255)); dl=ImageDraw.Draw(lay)
        ix,iy=ex+s*4,Y(ey-2)
        for k in range(40):
            u=k/39; c=M.mix((25,55,95),(110,215,230),u**1.3)
            yy=iy-50*v+u*100*v; dl.ellipse((P(ix-36),P(iy-50*v),P(ix+36),P(iy+50*v)),fill=None) if False else None
        ir=Image.new('L',img.size,0); ImageDraw.Draw(ir).ellipse((P(ix-36),P(iy-52*v),P(ix+36),P(iy+52*v)),fill=255)
        g=Image.new('RGB',img.size); M.vgrad(g,ix-40,iy-55*v,ix+40,iy+55*v,(20,45,85),(115,220,235)); lay.paste(g,mask=ir)
        dl.ellipse((P(ix-36),P(iy-52*v),P(ix+36),P(iy+52*v)),outline=(15,30,60),width=P(3))
        dl.ellipse((P(ix-17),P(iy-25*v),P(ix+17),P(iy+22*v)),fill=(10,20,45))
        dl.polygon([(P(x),P(y)) for x,y in bez((ex-s*42,Y(ey-5)),(ex-s*25,Y(ey-55)),(ex+s*30,Y(ey-62)),(ex+s*50,Y(ey-28)))+[(ex+s*50,Y(ey-8)),(ex-s*42,Y(ey+12))]],fill=None)
        sh=Image.new('L',img.size,0); ImageDraw.Draw(sh).polygon([(P(x),P(y+14)) for x,y in top]+[(P(ex+s*50),P(ey-80)),(P(ex-s*42),P(ey-80))],fill=90)
        lay.paste((60,50,110),mask=sh)
        dl.ellipse((P(ix-s*14-11),P(iy-30*v-12),P(ix-s*14+11),P(iy-30*v+12)),fill=(255,255,255))
        dl.ellipse((P(ix+s*12-6),P(iy+18*v-6),P(ix+s*12+6),P(iy+18*v+6)),fill=(255,255,255))
        img.paste(lay,mask=m)
        poly(img,taper(top+[(ex+s*64,Y(ey-48))],4,12,9),K,line=False)
        poly(img,taper(qb((ex+s*46,Y(ey-10)),(ex+s*30,Y(ey+42)),(ex-s*5,Y(ey+48))),5,3,1),K,line=False)
        poly(img,taper(qb((ex-s*30,Y(ey-70)),(ex,Y(ey-82)),(ex+s*40,Y(ey-70))),1,3,1),(200,150,140),line=False)
    for s in(-1,1): poly(img,taper(qb((540+s*30,808),(540+s*80,790),(540+s*125,805)),3,8,2),HRS,line=False)
    M.ln(img,[(542,960),(548,982)],(220,160,150),3)
    op=max(0,math.sin(t*9))*(1 if 0.6<t<3.8 else 0)
    if op>0.1:
        poly(img,[(522,1022),(558,1022),(552,1022+16*op),(528,1022+16*op)],(150,40,60),lw=2.5)
        poly(img,[(530,1022+10*op),(550,1022+10*op),(548,1022+16*op),(532,1022+16*op)],(240,120,130),line=False)
    else: M.ln(img,qb((524,1022),(540,1030),(556,1022)),(120,50,60),3)
    # hair crown + bangs (+ shadow on forehead)
    M.shape(img,[('ch',372,600,708,880,180,360)],HR,shade=0,hi=0,lw=3.5)
    locks=[(385,700,388,1050,70,'side'),(695,700,692,1050,70,'side'),(420,690,410,860,80,''),(470,680,470,880,80,''),(520,675,530,890,80,''),(575,675,590,875,80,''),(630,685,640,860,80,''),(670,700,675,840,60,'')]
    for x0,y0,x1,y1,w,k in locks[2:]:
        poly(img,[(x0-w/2,y0),(x0+w/2,y0),(x1+sway(x0)+4,y1+22)],SKS,line=False)
    for i,(x0,y0,x1,y1,w,k) in enumerate(locks):
        sx=sway(i)
        l=bez((x0-w/2,y0),(x0-w/2,(y0+y1)/2),(x1+sx-6,y1-60),(x1+sx,y1)); r=bez((x1+sx,y1),(x1+sx+10,y1-70),(x0+w/2,(y0+y1)/2),(x0+w/2,y0))
        poly(img,l+r,HR,lw=3)
        M.ln(img,qb((x0,y0+20),(x0+5,(y0+y1)/2),(x1+sx,y1-30)),HRS,2.5)
    for k,(a0,a1) in enumerate(((200,232),(240,272),(282,310),(318,340))):
        M.arc(img,(420,650,660,820),a0,a1,HRL,9)
    for s in(-1,1): poly(img,taper(qb((540+s*20,640),(540+s*60,560),(540+s*90,585)),18,10,2),HR,lw=3) if s>0 else None
    return img,(0,0)
# ================= 2 CHIBI =================
def chibi(t):
    img=blank(); M.vgrad(img,0,0,W,H,(255,215,232),(215,205,255))
    for k in range(40):
        x,y=(k*137)%W,(k*251)%H; ell(img,x-14,y-14,x+14,y+14,(255,240,250),line=False,alpha=150)
    for k in range(8):
        x,y=(k*211+90)%W,(k*173+150)%1300; s=8+10*abs(math.sin(t*3+k))
        poly(img,[(x,y-s*2),(x+s*.5,y-s*.5),(x+s*2,y),(x+s*.5,y+s*.5),(x,y+s*2),(x-s*.5,y+s*.5),(x-s*2,y),(x-s*.5,y-s*.5)],(255,255,255),line=False)
    M.vgrad(img,0,1500,W,H,(255,200,220),(240,170,200))
    ph=(t*1.5)%1; hop=abs(math.sin(ph*math.pi)); up=hop*110
    sq=1-0.1*max(0,1-hop*5) ; st=1+0.06*max(0,1-hop*5)
    soft(img,540,1610,230*(1-hop*.35),(200,120,160),140)
    ch=Image.new('RGBA',(P(W),P(H)),(0,0,0,0))
    sk=(255,232,215); hood=(250,250,255); hair=(205,140,95)
    def sh(prims,col,**kw):
        tmp=Image.new('RGB',ch.size,(0,0,0)); 
        M.shape(tmp,prims,col,**kw)
    # draw on RGB then build alpha by drawing white on mask
    cimg=Image.new('RGB',ch.size,(1,2,3))
    S=lambda prims,col,**kw: M.shape(cimg,prims,col,**kw)
    cx,cy=540,860
    arm=math.sin(t*2*math.pi*1.5)*20
    S([('e',cx-120,1430,cx-40,1500)],(255,170,190),d=8); S([('e',cx+40,1430,cx+120,1500)],(255,170,190),d=8)
    S([('r',cx-150,1110,cx+150,1460,110)],hood,d=26)
    S([('e',cx-40,1320,cx+40,1360)],(255,190,210),line=False,shade=0,hi=0)
    S([('c',cx-130,1200,cx-230,1060+arm,62)],hood,d=12); S([('e',cx-268,1010+arm,cx-196,1082+arm)],sk,d=8)
    S([('c',cx+130,1200,cx+230,1060-arm,62)],hood,d=12); S([('e',cx+196,1010-arm,cx+268,1082-arm)],sk,d=8)
    for s in(-1,1):
        S([('p',[(cx+s*120,640),(cx+s*270,520),(cx+s*250,720)])],hood,d=14)
        S([('p',[(cx+s*150,640),(cx+s*245,570),(cx+s*235,690)])],(255,190,210),line=False,shade=0,hi=0)
    S([('e',cx-300,580,cx+300,1160)],hood,d=30)
    S([('e',cx-260,640,cx+260,1120)],sk,d=26,hi=0)
    S([('ch',cx-262,560,cx+262,1000,180,360)]+[('e',cx-250+k*72-44,700,cx-250+k*72+44,800) for k in range(8)],hair,d=16)
    for k in range(5): M.ln(cimg,qb((cx-180+k*90,650),(cx-170+k*90,720),(cx-185+k*90,780)),M.sc(hair,.75),4)
    for s in(-1,1): S([('r',cx+s*235-40,700,cx+s*235+40,990,40)],hair,d=12)
    happy=(t%2.5)>1.7
    for s in(-1,1):
        ex,ey=cx+s*110,930
        if happy:
            M.ln(cimg,qb((ex-45,ey+10),(ex,ey-40),(ex+45,ey+10)),K,10)
        else:
            S([('e',ex-52,ey-68,ex+52,ey+68)],(70,40,40),shade=0,hi=0,lw=4)
            g=Image.new('RGB',cimg.size); M.vgrad(g,ex-52,ey-68,ex+52,ey+68,(60,30,30),(200,110,90))
            mm=Image.new('L',cimg.size,0); ImageDraw.Draw(mm).ellipse((P(ex-46),P(ey-62),P(ex+46),P(ey+62)),fill=255); cimg.paste(g,mask=mm)
            S([('e',ex-30-s*4,ey-52,ex+8-s*4,ey-10)],(255,255,255),line=False,shade=0,hi=0)
            S([('e',ex+10,ey+18,ex+28,ey+36)],(255,255,255),line=False,shade=0,hi=0)
            S([('e',ex-8,ey+40,ex+2,ey+50)],(255,255,255),line=False,shade=0,hi=0)
        S([('e',ex+s*30-46,ey+70,ex+s*30+46,ey+108)],(255,165,180),line=False,shade=0,hi=0)
    if happy: S([('ch',cx-40,1000,cx+40,1080,0,180)],(200,60,80),shade=0,hi=0,lw=3)
    else:
        M.ln(cimg,qb((cx-30,1028),(cx-15,1045),(cx,1030)),K,4); M.ln(cimg,qb((cx,1030),(cx+15,1045),(cx+30,1028)),K,4)
    a=np.array(cimg); alpha=np.where((a[...,0]==1)&(a[...,1]==2)&(a[...,2]==3),0,255).astype(np.uint8)
    ch=Image.fromarray(np.dstack([a,alpha]))
    w,h=ch.size; nw,nh=int(w*st),int(h*sq)
    ch=ch.resize((nw,nh),Image.BILINEAR)
    img.paste(ch,((w-nw)//2,int(P(1500)-(P(1500))*sq)-P(up)),ch)
    for k in range(3):
        ph2=(t*0.6+k/3)%1; x=540+(k-1)*260+math.sin(ph2*6)*20; y=650-ph2*450
        M.heart(img,x,y,26+ph2*16,(255,90,140))
    return img,(0,0)
# ================= 3 RUBBER HOSE =================
def hose(t):
    img=blank((230,225,210)); M.vgrad(img,0,0,W,H,(215,212,200),(240,236,224))
    beat=t*2.0; b=math.sin(beat*math.pi*2)
    BK=(20,20,20); GR=(140,140,140); WH=(250,250,245)
    for k,(x,y,r) in enumerate(((180,300,70),(800,420,90))):
        M.shape(img,[('e',x-r,y-r*.5,x+r,y+r*.5),('e',x-r*.5,y-r*.9,x+r*.5,y+r*.3)],WH,shade=0,hi=0,lw=4)
    M.shape(img,[('e',-200,1250,700,1700),('e',400,1300,1300,1750)],(190,190,185),shade=0,hi=0,lw=4)
    poly(img,[(0,1500),(W,1500),(W,H),(0,H)],(170,170,165),line=False); M.ln(img,[(0,1500),(W,1500)],BK,4)
    tb=b*25
    M.ln(img,qb((880,1500),(880+tb,1250),(860+tb*2,1050)),BK,40); M.ln(img,qb((880,1500),(880+tb,1250),(860+tb*2,1050)),GR,28)
    M.shape(img,[('e',740+tb*2,880,980+tb*2,1100)],(120,120,120),shade=0,hi=0,lw=4)
    for k in range(4): ell(img,780+k*45+tb*2,940+(k%2)*60,800+k*45+tb*2,960+(k%2)*60,WH,lw=2)
    cx=540; bounce=abs(b)*40; fy=1560; sq=1+0.06*(1-abs(b))
    hip=(cx,1250-bounce)
    for s,ph in((-1,0),(1,math.pi)):
        k=math.sin(beat*math.pi*2+ph)
        foot=(cx+s*120+k*40,fy-max(0,k)*60)
        pts=qb((cx+s*40,hip[1]),(cx+s*90+k*30,(hip[1]+foot[1])/2-20),foot)
        M.ln(img,pts,BK,30)
        M.shape(img,[('e',foot[0]-40+s*30,foot[1]-30,foot[0]+60+s*30,foot[1]+25)],(60,60,60),shade=0,hi=0,lw=4)
        ell(img,foot[0]-10+s*30,foot[1]-20,foot[0]+20+s*30,foot[1]-8,WH,line=False)
    def vest(dr,bx,by,w,h):
        st=P(36)
        for k in range(-(bx%st),w,st): dr.line((k,0,k,h),fill=(110,110,110),width=P(12))
    M.shape(img,[('e',cx-150,1000-bounce,cx+150,1320-bounce)],(185,185,180),shade=0,hi=0,lw=4,pattern=vest)
    M.shape(img,[('p',[(cx-50,1010-bounce),(cx+50,1010-bounce),(cx,1150-bounce)])],WH,shade=0,hi=0,lw=4)
    for y in(1180,1230,1280): ell(img,cx-12,y-bounce,cx+12,y+24-bounce,BK,line=False)
    for s,ph in((-1,0),(1,math.pi)):
        k=math.sin(beat*math.pi*2+ph)
        sh_=(cx+s*130,1080-bounce); hand=(cx+s*260,980-bounce-k*120)
        pts=qb(sh_,(cx+s*250,1150-bounce),hand); M.ln(img,pts,BK,26)
        hx,hy=hand
        M.shape(img,[('e',hx-55,hy-45,hx+55,hy+45),('c',hx-40,hy-30,hx-55,hy-75,30),('c',hx-10,hy-40,hx-15,hy-90,30),('c',hx+20,hy-40,hx+25,hy-88,30),('c',hx+s*45,hy,hx+s*80,hy-25,28)],WH,shade=0,hi=0,lw=4)
        M.shape(img,[('r',hx-50,hy+30,hx+50,hy+60,10)],WH,shade=0,hi=0,lw=4)
        M.ln(img,[(hx-30,hy+44),(hx+30,hy+44)],BK,3)
    hx,hy=cx+math.sin(beat*math.pi)*20,800-bounce; tilt=math.sin(beat*math.pi)*10
    M.shape(img,[('e',hx-180,hy-170,hx+180,hy+185)],(245,238,220),shade=0,hi=0,lw=4)
    for s in(-1,1): M.shape(img,[('e',hx+s*160-34,hy-10,hx+s*160+34,hy+70)],(245,238,220),shade=0,hi=0,lw=4)
    M.shape(img,[('p',[(hx-30,hy-175),(hx+10,hy-235),(hx+15,hy-180),(hx+50,hy-215),(hx+40,hy-168)])],BK,shade=0,hi=0,lw=3)
    v=blinkv(t,(2.2,))
    for s in(-1,1):
        ex=hx+s*50
        M.shape(img,[('e',ex-28,hy-110,ex+28,hy+10)],WH,shade=0,hi=0,lw=4)
        if v>0.3:
            M.shape(img,[('e',ex-18+s*4,hy-70,ex+18+s*4,hy+5)],BK,line=False,shade=0,hi=0)
            ImageDraw.Draw(img).pieslice((P(ex-18+s*4),P(hy-70),P(ex+18+s*4),P(hy+5)),200,245,fill=WH)
        else: M.ln(img,[(ex-24,hy-30),(ex+24,hy-30)],BK,6)
    ell(img,hx-40,hy+20,hx+40,hy+75,BK)
    ell(img,hx-22,hy+28,hx-2,hy+42,(120,120,120),line=False)
    M.shape(img,[('ch',hx-100,hy+30,hx+100,hy+175,0,180)],BK,shade=0,hi=0,lw=4)
    M.shape(img,[('ch',hx-40,hy+120,hx+40,hy+180,180,360)],(150,150,150),line=False,shade=0,hi=0)
    M.shape(img,[('p',[(hx,hy+200),(hx-90,hy+160),(hx-90,hy+250)]),('p',[(hx,hy+200),(hx+90,hy+160),(hx+90,hy+250)]),('e',hx-22,hy+180,hx+22,hy+220)],BK,shade=0,hi=0,lw=4)
    M.shape(img,[('r',hx-150,hy-200,hx+150,hy-170,12),('e',hx-95,hy-330,hx+95,hy-150)],BK,shade=0,hi=0,lw=4)
    M.shape(img,[('r',hx-95,hy-215,hx+95,hy-195,4)],(110,110,110),line=False,shade=0,hi=0)
    return img,('hose',t)
# ================= 4 COMIC =================
DOTS=None
def halftone(img,mask_pts,col,r=7,step=18):
    m=Image.new('L',img.size,0); ImageDraw.Draw(m).polygon([(P(x),P(y)) for x,y in mask_pts],fill=255)
    d=Image.new('L',img.size,0); dd=ImageDraw.Draw(d); st=P(step); rr=P(r)
    bb=m.getbbox()
    if not bb: return
    for y in range(bb[1]-bb[1]%st,bb[3],st):
        off=(y//st)%2*st//2
        for x in range(bb[0]-bb[0]%st+off,bb[2],st): dd.ellipse((x-rr,y-rr,x+rr,y+rr),fill=255)
    img.paste(col,mask=ImageChops.multiply(m,d))
def comic(t):
    img=blank((255,255,255))
    cx,cy=540,1000; rot=t*6
    for k in range(24):
        a0=math.radians(rot+k*15); a1=math.radians(rot+k*15+15)
        fill(img,[(cx,cy),(cx+2000*math.cos(a0),cy+2000*math.sin(a0)),(cx+2000*math.cos(a1),cy+2000*math.sin(a1))],(255,210,40) if k%2 else (255,150,30))
    halftone(img,[(0,0),(W,0),(W,H),(0,H)],(235,90,30),r=5,step=22)
    for k in range(30):
        a=math.radians(k*12+(int(t*8)%3)*4); r0=620+((k*53)%200)
        M.ln(img,[(cx+r0*math.cos(a),cy+r0*math.sin(a)),(cx+1600*math.cos(a),cy+1600*math.sin(a))],(255,255,255),4+(k%3)*3)
    SK=(250,200,160); SD=(205,130,100); HR=(30,30,45); JK=(200,30,40)
    br=math.sin(t*2*math.pi/3)*3
    poly(img,[(540,1260+br),(250,1350+br),(120,1450),(80,1920),(1000,1920),(960,1450),(830,1350+br)],JK,lw=7)
    poly(img,[(250,1350+br),(120,1450),(80,1920),(300,1920),(330,1500)],(110,10,20),line=False)
    poly(img,[(540,1260+br),(420,1290),(500,1520),(540,1400),(580,1520),(660,1290)],(240,240,240),lw=6)
    for s in(-1,1): poly(img,[(540+s*120,1290),(540+s*230,1340),(540+s*90,1560),(540+s*40,1470)],(170,20,30),lw=6)
    poly(img,[(470,1080),(610,1080),(625,1290),(455,1290)],SK,lw=6)
    poly(img,[(470,1080),(540,1080),(530,1290),(455,1290)],SD,line=False)
    poly(img,[(470,1120),(610,1120),(540,1200)],(40,25,25),line=False)
    face=[(400,760),(405,900),(420,1010),(470,1110),(540,1150),(620,1110),(665,1010),(680,900),(680,760),(540,700)]
    poly(img,face,SK,lw=7)
    halftone(img,[(420,900),(540,1080),(470,1110),(420,1010)],SD,r=5,step=12)
    fill(img,[(405,900),(420,1010),(470,1110),(540,1150),(500,1080),(450,990),(440,900)],(40,25,25))
    fill(img,[(540,880),(520,990),(545,1000)],(40,25,25))
    M.ln(img,[(545,1000),(575,995)],K,5)
    for s in(-1,1): ell(img,540+s*150-20,880,540+s*150+20,980,SK,lw=6)
    v=blinkv(t,(2.6,))
    for s in(-1,1):
        ex=540+s*70
        if v>0.3:
            poly(img,[(ex-s*40,890),(ex+s*45,872),(ex+s*35,905),(ex-s*30,910)],(255,255,255),lw=5)
            ell(img,ex-12+s*2,880,ex+12+s*2,906,(40,120,200),lw=3); ell(img,ex-5+s*2,887,ex+5+s*2,899,K,line=False)
        else: M.ln(img,[(ex-s*40,895),(ex+s*45,880)],K,7)
        poly(img,[(ex-s*50,858),(ex+s*55,830),(ex+s*58,850),(ex-s*45,875)],HR,lw=4)
    poly(img,[(480,1048),(600,1040),(590,1072),(490,1076)],(255,255,255),lw=6)
    M.ln(img,[(485,1060),(595,1056)],K,3)
    for x in(510,540,570): M.ln(img,[(x,1046),(x,1074)],K,2.5)
    M.ln(img,[(470,1020),(500,1035)],K,4); M.ln(img,[(610,1012),(585,1030)],K,4)
    w=math.sin(t*3)*12
    hair=[(390,840),(370,700),(420,600),(520,560),(640,570),(720,620+w*.3),(780,600+w),(700,690),(690,800),(660,720),(600,700),(560,760),(520,700),(470,760),(440,720),(420,850)]
    poly(img,hair,HR,lw=7)
    for pts in(qb((450,620),(560,590),(690,640)),qb((480,660),(570,640),(650,670))): M.ln(img,pts,(70,110,190),8)
    poly(img,[(0,0),(W,0),(W,40),(0,40)],(255,255,255),line=False); poly(img,[(0,H-40),(W,H-40),(W,H),(0,H)],(255,255,255),line=False)
    poly(img,[(0,0),(40,0),(40,H),(0,H)],(255,255,255),line=False); poly(img,[(W-40,0),(W,0),(W,H),(W-40,H)],(255,255,255),line=False)
    ImageDraw.Draw(img).rectangle((P(40),P(40),P(W-40),P(H-40)),outline=K,width=P(9))
    d=ImageDraw.Draw(img); d.rectangle((P(60),P(240),P(470),P(330)),fill=(255,245,170),outline=K,width=P(5))
    d.text((P(265),P(285)),"MEANWHILE...",font=M.F(40),fill=K,anchor='mm')
    return img,(0,0)
# ================= 5 PIXEL ART =================
PW,PH=180,320
def pixel(t):
    im=Image.new('RGB',(PW,PH)); d=ImageDraw.Draw(im)
    bands=[(40,30,90),(70,40,120),(120,50,130),(180,70,120),(230,110,100),(250,160,90),(255,200,110)]
    bh=26
    for i,c in enumerate(bands):
        y0=i*bh; d.rectangle((0,y0,PW,y0+bh),fill=c)
        if i+1<len(bands):
            for y in range(y0+bh-6,y0+bh):
                for x in range((y%2),PW,2 if y>y0+bh-4 else 4): d.point((x,y),fill=bands[i+1])
    d.ellipse((60,110,120,170),fill=(255,230,150)); 
    for y in(150,156,162): d.line((60,y,120,y),fill=bands[5])
    for k in range(25): x,y=(k*37)%PW,(k*23)%90; d.point((x,y),fill=(255,255,220) if (int(t*4)+k)%5 else (120,100,160))
    sc1=int(t*6); sc2=int(t*14); sc3=int(t*30)
    for L,(col,base,amp,per,sc) in enumerate(((  (90,60,130),190,40,70,sc1),((60,40,100),215,25,45,sc2))):
        for x in range(PW):
            xx=x+sc; hgt=base-int(amp*abs(((xx%per)/per)*2-1))
            d.line((x,hgt,x,PH),fill=col)
    for k in range(10):
        x=(k*29-sc2)%(PW+20)-10; y=212
        d.rectangle((x+3,y,x+4,y+10),fill=(40,25,40)); d.polygon([(x,y+4),(x+7,y+4),(x+3,y-10)],fill=(30,70,70))
    gy=250
    d.rectangle((0,gy,PW,PH),fill=(120,70,50))
    for x in range(PW):
        xx=x+sc3; d.line((x,gy,x,gy+4),fill=(80,170,70)); d.point((x,gy+5),fill=(50,120,60))
        if xx%7==0: d.point((x,gy-1),fill=(80,170,70))
        if (xx*13)%29==0: d.rectangle((x,gy+12+(xx%17),x+1,gy+13+(xx%17)),fill=(90,50,40))
    for k in range(3):
        x=(k*70+40-sc3)%(PW+20)-10; y=222+int(3*math.sin(t*6+k)); w_=[3,2,1,2][int(t*8+k)%4]
        d.rectangle((x-w_,y-3,x+w_,y+3),fill=(255,210,60)); d.point((x,y-1),fill=(255,250,200))
    sp=Image.new('RGBA',(30,48),(0,0,0,0)); s=ImageDraw.Draw(sp)
    f=int(t*8)%4; leg=[(-2,2),(0,0),(2,-2),(0,0)][f]; bob=[0,1,0,1][f]
    SK=(250,200,160);HRc=(90,50,30);SH=(60,110,200);PN=(50,50,80);BT=(120,60,30)
    s.rectangle((12+leg[0],34,14+leg[0],42),fill=PN); s.rectangle((16+leg[1],34,18+leg[1],42),fill=PN)
    s.rectangle((11+leg[0],42,15+leg[0],44),fill=BT); s.rectangle((15+leg[1],42,19+leg[1],44),fill=BT)
    s.rectangle((7,23+bob,9,31+bob),fill=SK) if False else None
    s.rectangle((11,22+bob,19,34+bob),fill=SH); s.rectangle((11,32+bob,19,34+bob),fill=PN)
    a=[2,0,-2,0][f]
    s.rectangle((8,23+bob+a,10,31+bob+a),fill=SH); s.rectangle((8,31+bob+a,10,33+bob+a),fill=SK)
    s.rectangle((20,23+bob-a,22,31+bob-a),fill=SH); s.rectangle((20,31+bob-a,22,33+bob-a),fill=SK)
    s.rectangle((10,10+bob,21,22+bob),fill=SK)
    s.rectangle((9,7+bob,22,12+bob),fill=HRc); s.rectangle((9,12+bob,11,17+bob),fill=HRc); s.rectangle((15,6+bob,20,7+bob),fill=HRc)
    blink=(t%3)<0.12
    s.rectangle((18,14+bob,18,15+bob if not blink else 14+bob),fill=(20,20,30)); s.rectangle((14,14+bob,14,15+bob if not blink else 14+bob),fill=(20,20,30))
    s.point((19,18+bob),fill=(200,120,110)); s.rectangle((16,19+bob,18,19+bob),fill=(150,70,70))
    s.rectangle((12,10+bob,13,11+bob),fill=(250,220,190))
    al=np.array(sp)[...,3]>0; dil=al.copy()
    for dx,dy in((1,0),(-1,0),(0,1),(0,-1)): dil|=np.roll(np.roll(al,dx,1),dy,0)
    arr=np.array(sp); arr[dil&~al]=(25,15,30,255); sp=Image.fromarray(arr)
    d.ellipse((76,gy-2,104,gy+2),fill=(80,45,35))
    im.paste(sp,(75,gy-45),sp)
    return im.resize((W,H),Image.NEAREST),('pixel',)
STYLES=[("1  Anime",anime),("2  Chibi / kawaii",chibi),("3  1930s rubber-hose",hose),("4  Comic book",comic),("5  Pixel art",pixel)]
SEG=5.0; FPS=30
GR=np.random.default_rng(5).random((H+200,W+200)).astype(np.float32)
def render(f):
    si=f//int(SEG*FPS); t=(f%int(SEG*FPS))/FPS; name,fn=STYLES[si]
    img,extra=fn(t)
    u=t/SEG; e=u*u*(3-2*u)
    if extra and extra[0]=='pixel':
        fr=img
    else:
        z=1.0+0.07*e if si%2==0 else 1.07-0.07*e
        w,h=img.size; cw,ch=w/z,h/z; x0=(w-cw)/2; y0=(h-ch)*0.45
        fr=img.resize((W,H),Image.LANCZOS,box=(x0,y0,x0+cw,y0+ch))
    if extra and extra[0]=='hose':
        a=np.array(fr.convert('L')).astype(np.float32)
        r=np.random.default_rng(f); a*=0.95+0.05*r.random()
        a+=(GR[f%200:f%200+H,(f*7)%200:(f*7)%200+W]-0.5)*28
        yy,xx=np.mgrid[0:H,0:W]; a*=1-0.55*(((xx-W/2)/(W*0.62))**2+((yy-H/2)/(H*0.62))**2)**1.5
        for k in range(r.integers(0,3)): x=r.integers(0,W); a[:,x:x+2]+=60
        for k in range(r.integers(2,8)):
            x,y=r.integers(0,W),r.integers(0,H); a[y:y+r.integers(2,6),x:x+r.integers(2,6)]=30
        a=np.clip(a,0,255); rgb=np.dstack([a*1.0,a*0.96,a*0.86]).clip(0,255).astype(np.uint8)
        fr=Image.fromarray(rgb)
    d=ImageDraw.Draw(fr)
    d.rounded_rectangle((60,70,W-60,170),radius=24,fill=(0,0,0))
    d.text((W/2,120),name,font=ImageFont.truetype(M.FB,54),fill=(255,255,255),anchor='mm')
    return fr.tobytes()
if __name__=='__main__':
    out=sys.argv[1]
    if len(sys.argv)>2 and sys.argv[2]=='still':
        for s in map(int,sys.argv[3:]): Image.frombytes('RGB',(W,H),render(s*int(SEG*FPS)+40)).save(f'{out}_{s}.png')
        sys.exit()
    NF=int(SEG*FPS)*5; SR=44100; dur=NF/FPS; tt=np.arange(int(dur*SR))/SR; a=np.zeros_like(tt)
    chords=[(261.6,329.6,392),(220,261.6,329.6),(174.6,220,261.6),(196,246.9,293.7)]
    for ci in range(int(dur/2)+1):
        sl=slice(int(ci*2*SR),int((ci+1)*2*SR)); ts=tt[sl]-ci*2
        for fq in chords[ci%4]: a[sl]+=0.06*np.sin(2*np.pi*fq*ts)*np.exp(-ts*0.6)
    a=a/np.abs(a).max()*0.6
    with wave.open('audio.wav','w') as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((a*32767).astype(np.int16).tobytes())
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i","audio.wav","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-shortest",out],stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for b in pool.imap(render,range(NF),chunksize=5): p.stdin.write(b)
    p.stdin.close(); p.wait(); print('done',NF)
