import sys, math, subprocess, numpy as np
sys.path.insert(0,'/home/user/My-videos/style_samples'); sys.path.insert(0,'/home/user/My-videos/comparison_sample')
import artstyles as A, make2 as M
from PIL import Image, ImageDraw, ImageFont
M.S=0.5; P=M.P; W,H=1080,1920; K=(20,15,25)
poly,ell,fill,qb,halftone=A.poly,A.ell,A.fill,A.qb,A.halftone
SK=(245,195,155); SD=(190,120,95); HR=(70,45,30); TEE=(150,150,155)
def blank(c): return Image.new('RGB',(P(W),P(H)),c)
def donald_face(img,cx,cy,s=1.0,expr='smug',glow=True):
    X=lambda x:cx+(x-540)*s; Y=lambda y:cy+(y-1000)*s
    pp=lambda pts:[(X(x),Y(y)) for x,y in pts]
    poly(img,pp([(540,1250),(250,1340),(120,1450),(80,1920),(1000,1920),(960,1450),(830,1340)]),TEE,lw=7)
    halftone(img,pp([(250,1340),(120,1450),(80,1920),(330,1920),(330,1480)]),(90,90,100),r=5*s,step=14*s)
    poly(img,pp([(470,1080),(610,1080),(625,1280),(455,1280)]),SK,lw=6)
    poly(img,pp([(455,1260),(540,1300),(625,1260),(640,1300),(540,1340),(440,1300)]),(120,120,125),lw=5)
    face=[(400,760),(405,900),(420,1010),(470,1100),(540,1140),(610,1100),(660,1010),(675,900),(675,760),(540,700)]
    poly(img,pp(face),SK,lw=7)
    halftone(img,pp([(405,900),(470,1100),(540,1140),(470,1000)]),SD,r=4*s,step=11*s)
    for sd in(-1,1): ell(img,X(540+sd*148-20),Y(880),X(540+sd*148+20),Y(975),SK,lw=6)
    poly(img,pp([(540,880),(522,985),(552,992)]),SD,line=False); M.ln(img,pp([(552,992),(572,986)]),K,4*s)
    for sd in(-1,1):
        ex=540+sd*70
        poly(img,pp([(ex-sd*38,893),(ex+sd*42,880),(ex+sd*34,910),(ex-sd*30,912)]),(255,255,255),lw=4)
        ell(img,X(ex-11),Y(885),X(ex+11),Y(909),(90,60,40),lw=3); ell(img,X(ex-5),Y(891),X(ex+5),Y(903),K,line=False)
        ImageDraw.Draw(img).rounded_rectangle((P(X(ex-52)),P(Y(855)),P(X(ex+52)),P(Y(935))),radius=P(18*s),outline=K,width=P(8*s))
        poly(img,pp([(ex-sd*40,850+(0 if expr!='smug' else 8)),(ex+sd*48,835),(ex+sd*50,852),(ex-sd*38,866+(0 if expr!='smug' else 8))]),HR,lw=3)
    M.ln(img,pp([(488,895),(592,895)]),K,7*s)
    if expr=='smug':
        M.ln(img,qb(*pp([(490,1048),(560,1070),(600,1035)])),K,6*s)
    else:
        poly(img,pp([(500,1040),(580,1040),(570,1080),(510,1080)]),(120,30,40),lw=5)
    poly(img,pp([(515,1090),(565,1090),(555,1140),(540,1150),(525,1140)]),HR,lw=3)
    poly(img,pp([(500,1035),(530,1028),(540,1034),(550,1028),(580,1035),(570,1042),(510,1042)]),HR,line=False)
    hair=[(395,840),(380,730),(360,690),(410,660),(400,610),(460,620),(470,570),(530,610),(570,560),(600,615),(660,580),(650,640),(710,650),(680,700),(700,760),(680,850),(650,740),(560,720),(470,760),(430,720)]
    poly(img,pp(hair),HR,lw=7)
    for a in(qb((440,680),(500,650),(560,690)),qb((570,650),(620,640),(660,690))): M.ln(img,pp(a),(140,95,60),6*s)
    if glow: A._glow(img,X(540),Y(950),330*s,(120,190,255),70)
def panel_desk(t):
    img=blank((40,45,80)); 
    for k in range(0,W,60): M.ln(img,[(k,0),(k,H)],(48,53,92),20)
    halftone(img,[(0,0),(W,0),(W,H),(0,H)],(28,30,60),r=6,step=24)
    donald_face(img,540,980,1.05,'smug')
    poly(img,[(0,1600),(W,1600),(W,H),(0,H)],(110,70,45),lw=8)
    poly(img,[(330,1450),(750,1450),(780,1600),(300,1600)],(60,60,70),lw=6)
    return img
def panel_mouse(t):
    img=blank((110,70,45)); halftone(img,[(0,0),(W,0),(W,H),(0,H)],(85,52,34),r=7,step=22)
    for k in range(0,H,120): M.ln(img,[(0,k),(W,k+40)],(95,60,40),6)
    poly(img,[(200,600),(900,600),(950,1500),(150,1500)],(40,40,80),lw=8)
    click=1.0<t
    poly(img,[(360,820),(720,820),(760,1350),(320,1350)],(235,235,240),lw=8)
    M.ln(img,[(540,830),(540,1060)],K,6); M.ln(img,[(340,1060),(740,1060)],K,6)
    halftone(img,[(320,1060),(760,1060),(760,1350),(320,1350)],(180,180,190),r=6,step=18)
    dy=18 if (0.55<t<0.75) else 0
    poly(img,[(370+0,830+dy),(530,830+dy),(530,1050+dy),(380,1050+dy)],(210,210,220) if dy else (235,235,240),lw=6)
    poly(img,[(400,1900),(390,1300+dy),(420,1000+dy),(480,960+dy),(520,1000+dy),(540,1300+dy),(620,1350),(720,1500),(700,1900)],SK,lw=8)
    halftone(img,[(520,1000+dy),(540,1300+dy),(620,1350),(720,1500),(700,1900),(600,1900)],SD,r=5,step=14)
    ell(img,425,975+dy,505,1040+dy,(250,220,200),lw=4)
    if dy:
        for a in range(-60,61,30):
            r=math.radians(a-90); M.ln(img,[(450+120*math.cos(r),960+120*math.sin(r)),(450+200*math.cos(r),960+200*math.sin(r))],(255,240,80),12)
    return img
def panel_screen(t):
    img=blank((25,25,35))
    poly(img,[(80,400),(1000,400),(1000,1400),(80,1400)],(35,35,40),lw=10)
    M.vgrad(img,120,440,960,1360,(255,200,120),(255,150,170))
    donald_face(img,540,920,0.85,'grin',glow=False)
    ImageDraw.Draw(img).rectangle((P(120),P(440),P(960),P(1360)),outline=K,width=P(8))
    for k in range(6):
        a=math.radians(k*60+t*40); M.ln(img,[(250+30*math.cos(a),560+30*math.sin(a)),(250+60*math.cos(a),560+60*math.sin(a))],(255,255,255),8)
    poly(img,[(420,1400),(660,1400),(700,1560),(380,1560)],(40,40,45),lw=8)
    poly(img,[(0,1560),(W,1560),(W,H),(0,H)],(110,70,45),lw=8)
    return img
def panel_house(t):
    img=blank((120,190,250)); halftone(img,[(0,0),(W,0),(W,1200),(0,1200)],(90,165,240),r=6,step=22)
    poly(img,[(0,1300),(W,1300),(W,H),(0,H)],(90,170,80),lw=8)
    poly(img,[(0,1500),(W,1480),(W,1700),(0,1720)],(110,110,115),lw=8)
    for x in range(-50,1100,220): poly(img,[(x,1600),(x+120,1600),(x+120,1615),(x,1615)],(250,240,180),line=False)
    poly(img,[(200,900),(880,900),(880,1350),(200,1350)],(240,225,190),lw=8)
    halftone(img,[(700,900),(880,900),(880,1350),(700,1350)],(200,180,150),r=6,step=16)
    poly(img,[(150,920),(540,600),(930,920)],(170,60,50),lw=8)
    poly(img,[(470,1150),(590,1150),(590,1350),(470,1350)],(120,70,45),lw=7)
    for wx in(260,660):
        poly(img,[(wx,1000),(wx+160,1000),(wx+160,1130),(wx,1130)],(150,210,240),lw=7)
        A._glow(img,wx+80,1065,60,(200,230,255),60)
        M.ln(img,[(wx+80,1000),(wx+80,1130)],K,6); M.ln(img,[(wx,1065),(wx+160,1065)],K,6)
    return img
# timeline (rough, no whisper): shot spans
SHOTS=[(0.0,1.15,panel_desk,'push'),(1.15,2.15,panel_mouse,'pull'),(2.15,3.7,panel_screen,'push'),(3.7,5.2,panel_house,'pullwin')]
SUBS=[(0.0,0.6,"THIS IDIOT"),(0.6,1.15,""),(1.15,2.15,"SENT THE POLICE"),(2.15,2.9,"A SELFIE"),(2.9,3.7,"OF HIS UGLY FACE"),(3.7,4.4,"YOU SEE,"),(4.4,5.2,"IN 2016,")]
FPS=24; DUR=5.2; NF=int(DUR*FPS)
FB="/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
def cam(img,mode,u):
    e=u*u*(3-2*u); w,h=img.size
    if mode=='push': z=1.0+0.12*e
    elif mode=='pull': z=1.14-0.12*e
    elif mode=='pullwin': z=3.2-2.2*(1-(1-u)**3)
    cx,cy=w/2,h*0.5
    if mode=='pullwin': cx,cy=P(340),P(1065)*(1-e)+P(1100)*e
    cw,ch=w/z,h/z; x0=min(max(0,cx-cw/2),w-cw); y0=min(max(0,cy-ch/2),h-ch)
    return img.resize((540,960),Image.BILINEAR,box=(x0,y0,x0+cw,y0+ch))
def frame(f):
    t=f/FPS
    for i,(a,b,fn,mode) in enumerate(SHOTS):
        if a<=t<b: break
    fr=cam(fn(t-a),mode,(t-a)/(b-a))
    if i+1<len(SHOTS) and t>b-0.25:
        a2,b2,fn2,m2=SHOTS[i+1]; nx=cam(fn2(0),m2,0); k=(t-(b-0.25))/0.25; k=k*k*(3-2*k)
        out=Image.new('RGB',fr.size); off=int(540*k)
        out.paste(fr,(-off,0)); out.paste(nx,(540-off,0)); ImageDraw.Draw(out).rectangle((540-off-4,0,540-off+4,960),fill=(255,255,255)); fr=out
    d=ImageDraw.Draw(fr)
    if t<1.15:
        k=min(1,(t-0.15)/0.2) if t>0.15 else 0
        if k>0:
            f2=ImageFont.truetype(FB,int(80*(0.6+0.4*k)))
            d.text((270,170),"IDIOT",font=f2,fill=(255,40,40),anchor='mm',stroke_width=6,stroke_fill=(0,0,0))
            d.line((300,215,330,300),fill=(255,40,40),width=10); d.polygon([(310,300),(350,290),(335,330)],fill=(255,40,40))
    for a,b,s in SUBS:
        if a<=t<b and s: d.text((270,720),s,font=ImageFont.truetype(FB,46),fill=(255,255,255),anchor='mm',stroke_width=5,stroke_fill=(0,0,0))
    d.rectangle((0,0,539,959),outline=(0,0,0),width=6)
    return fr.tobytes()
if __name__=='__main__':
    from multiprocessing import Pool
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","540x960","-r",str(FPS),"-i","-","-ss","0","-t",str(DUR),"-i","/home/user/My-videos/selfie_short/selfie_voice.mp3","-c:v","libx264","-crf","23","-pix_fmt","yuv420p","-c:a","aac","-shortest","preview_5s.mp4"],stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for b in pool.imap(frame,range(NF),chunksize=4): p.stdin.write(b)
    p.stdin.close(); p.wait(); print('ok')
