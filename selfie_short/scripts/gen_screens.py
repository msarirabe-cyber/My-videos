"""text-free screen images: generic social feed (no logo, no words), WANTED post, camera, chat"""
from PIL import Image, ImageDraw, ImageFilter
import numpy as np, random
G='/home/user/My-videos/selfie_short/gen/'
BLUE=(59,89,152); BG=(233,235,240); CARD=(255,255,255); GREY=(206,210,218); DGREY=(150,156,166); RED=(212,38,38)
mug=Image.open(G+'mugshot.png').convert('RGB'); selfie=Image.open(G+'selfie.png').convert('RGB')
def rr(d,box,r,fill,outline=None,width=0): d.rounded_rectangle(box,r,fill=fill,outline=outline,width=width)
def badge(d,cx,cy,s,fill=(214,170,70)):
    pts=[(-0.9,-0.85),(-0.3,-1.0),(0,-1.1),(0.3,-1.0),(0.9,-0.85),(0.95,0.1),(0.7,0.6),(0.35,0.9),(0,1.1),(-0.35,0.9),(-0.7,0.6),(-0.95,0.1)]
    d.polygon([(cx+x*s,cy+y*s) for x,y in pts],fill=fill)
    st=[]
    for i in range(10):
        a=-np.pi/2+i*np.pi/5; r=s*0.5 if i%2==0 else s*0.2
        st.append((cx+r*np.cos(a),cy+r*np.sin(a)+s*0.05))
    d.polygon(st,fill=(246,226,160))
def avatar(img,d,cx,cy,r,kind,seed=0):
    if kind=='police':
        d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(28,44,92)); badge(d,cx,cy,r*0.62)
    else:
        rnd=random.Random(seed); c=rnd.choice([(170,120,90),(120,150,180),(150,170,120),(190,160,120),(140,110,150)])
        d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=c)
        d.ellipse([cx-r*0.38,cy-r*0.62,cx+r*0.38,cy+r*0.1],fill=(235,225,215))   # head silhouette
        d.pieslice([cx-r*0.72,cy+r*0.15,cx+r*0.72,cy+r*1.4],180,360,fill=(235,225,215))
def textlines(d,x,y,w,n,h=22,gap=18,seed=0):
    rnd=random.Random(seed)
    for i in range(n):
        ww=w*(rnd.uniform(0.55,0.95) if i<n-1 else rnd.uniform(0.3,0.6)); rr(d,[x,y,x+ww,y+h],h//2,GREY); y+=h+gap
    return y
def photo_landscape(w,h,seed):
    rnd=np.random.default_rng(seed); y=np.linspace(0,1,h)[:,None,None]
    top=np.array(rnd.uniform(120,220,3)); bot=np.array(rnd.uniform(60,160,3))
    a=(top*(1-y)+bot*y)*np.ones((1,w,1)); im=Image.fromarray(a.astype('uint8')); d=ImageDraw.Draw(im)
    for i in range(3):
        base=h*(0.55+0.13*i); c=tuple(int(v) for v in rnd.uniform(40,150,3))
        pts=[(0,h)]+[(x,base+h*0.07*np.sin(x/w*6+i*2+seed)) for x in range(0,w+10,10)]+[(w,h)]; d.polygon(pts,fill=c)
    return im.filter(ImageFilter.GaussianBlur(2))
def wanted_photo(w,h):
    im=Image.new('RGB',(w,h),RED); b=int(w*0.045)
    im.paste(mug.resize((w-2*b,h-2*b)),(b,b)); return im

def post(img,y,W,kind,seed,pic=None,pic_h=520,button=False):
    d=ImageDraw.Draw(img); x0,x1=24,W-24
    h=40+90+ (pic_h+30 if pic is not None else 0)+ (3*40)+ (110 if button else 0)+70
    rr(d,[x0,y,x1,y+h],22,CARD)
    avatar(img,d,x0+70,y+75,44,'police' if kind=='police' else 'person',seed)
    rr(d,[x0+135,y+52,x0+135+260,y+76],12,DGREY); rr(d,[x0+135,y+88,x0+135+150,y+106],9,GREY)
    yy=textlines(d,x0+40,y+150,x1-x0-80,2,seed=seed)
    if pic is not None:
        img.paste(pic.resize((x1-x0-80,pic_h)),(x0+40,yy+10)); yy+=pic_h+30
    if button:   # plain red rounded "subscribe-style" button, no text
        rr(d,[x0+40,yy+10,x0+40+300,yy+90],40,RED); yy+=110
    # like/comment/share row: plain icon shapes
    for i in range(3):
        cx=x0+120+i*(x1-x0-80)//3; rr(d,[cx-40,yy+20,cx+40,yy+44],12,GREY)
    return y+h+24

def feed(W=1080, with_wanted=True):
    H=9000; img=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(img)
    y=180
    y=post(img,y,W,'person',1,photo_landscape(900,480,1),480)
    y=post(img,y,W,'person',2)
    y=post(img,y,W,'person',3,photo_landscape(900,500,3),500,button=True)   # the red button post
    y=post(img,y,W,'person',4,photo_landscape(900,420,4),420)
    marks={'button':None}
    # police page header block
    wy=y
    if with_wanted:
        y=post(img,y,W,'police',0,wanted_photo(860,1000),1000)
    y=post(img,y,W,'person',5,photo_landscape(900,480,5),480)
    y=post(img,y,W,'person',6)
    img=img.crop((0,0,W,y+200)); return img,wy
def topbar(img,W):
    d=ImageDraw.Draw(img); d.rectangle([0,0,W,150],fill=BLUE)
    # plain round icons only (no words, no logo)
    for i,cx in enumerate((W-90,W-200)): d.ellipse([cx-34,62,cx+34,130],fill=(92,122,186))
    rr(d,[40,70,40+520,124],27,(92,122,186))
f,wy=feed(); f.save(G+'feed_tall.png'); print('feed',f.size,'wanted y',wy)
open(G+'feed_marks.txt','w').write(f'{f.size[0]} {f.size[1]} {wy}\n')
# separate top bar overlay image (stays fixed while the feed scrolls)
tb=Image.new('RGB',(1080,150),BLUE); topbar(tb,1080); tb.save(G+'feed_topbar.png')
# phone camera (selfie) screen: live view + white round shutter
W,H=1080,2340; cam=Image.new('RGB',(W,H),(0,0,0))
sv=selfie.resize((W,int(W*selfie.size[1]/selfie.size[0]))); cam.paste(sv,(0,(H-sv.size[1])//2-120))
d=ImageDraw.Draw(cam); d.rectangle([0,H-380,W,H],fill=(0,0,0)); d.ellipse([W/2-95,H-285,W/2+95,H-95],fill=(255,255,255)); d.ellipse([W/2-80,H-270,W/2+80,H-110],fill=(235,235,235),outline=(20,20,20),width=6)
rr(d,[90,H-230,190,H-130],18,(60,60,60)); cam.save(G+'phone_camera.png')
# chat screen with the selfie in a bubble + send (paper-plane) button
ch=Image.new('RGB',(W,H),(238,241,246)); d=ImageDraw.Draw(ch); d.rectangle([0,0,W,200],fill=BLUE)
avatar(ch,d,120,110,55,'police'); rr(d,[200,85,520,130],20,(92,122,186))
for i,(y,me) in enumerate(((300,False),(470,True))): rr(d,[60 if not me else W-560,y,500 if not me else W-60,y+110],40,(255,255,255) if not me else (66,133,244))
bw=640; bh=int(bw*selfie.size[1]/selfie.size[0]); rr(d,[W-60-bw-20,700-20,W-40,700+bh+20],44,(66,133,244)); ch.paste(selfie.resize((bw,bh)),(W-60-bw,700))
d.rectangle([0,H-220,W,H],fill=(255,255,255)); rr(d,[40,H-180,W-200,H-60],60,(232,234,238))
d.ellipse([W-170,H-185,W-40,H-55],fill=(66,133,244)); d.polygon([(W-140,H-150),(W-60,H-120),(W-140,H-90),(W-125,H-120)],fill=(255,255,255))
ch.save(G+'phone_chat.png')
# desktop (monitor) - police page with the WANTED post, and same with the new selfie message
def desktop(new_msg):
    W,H=1920,1080; im=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(im); d.rectangle([0,0,W,90],fill=BLUE)
    rr(d,[30,22,560,68],23,(92,122,186)); [d.ellipse([W-80-i*90,20,W-30-i*90,70],fill=(92,122,186)) for i in range(3)]
    # left column
    rr(d,[30,120,420,1050],20,CARD); avatar(im,d,225,260,110,'police')
    for i in range(6): rr(d,[70,420+i*80,380,450+i*80],15,GREY)
    # center: wanted post
    rr(d,[450,120,1300,1050],20,CARD); avatar(im,d,520,190,45,'police'); rr(d,[585,165,800,190],12,DGREY)
    im.paste(wanted_photo(560,700),(595,250)); textlines(d,500,975,760,1,seed=9)
    # right: messages panel
    rr(d,[1330,120,1890,1050],20,CARD)
    for i in range(3): avatar(im,d,1395,200+i*120,40,'person',10+i); rr(d,[1455,180+i*120,1800,205+i*120],12,GREY)
    if new_msg:
        rr(d,[1345,545,1875,1035],20,(225,236,255)); avatar(im,d,1395,600,42,'person',99)
        d.ellipse([1418,560,1444,586],fill=RED)        # notification dot
        sw=300; sh=int(sw*selfie.size[1]/selfie.size[0]); im.paste(selfie.resize((sw,sh)),(1460,575))
    return im
desktop(False).save(G+'monitor_wanted.png'); desktop(True).save(G+'monitor_selfie.png')
# preview sheet
p=[Image.open(G+n).convert('RGB') for n in ('phone_camera.png','phone_chat.png')]
fp=f.crop((0,0,1080,2340*2)).resize((540,2340)); 
S=Image.new('RGB',(540*3+1100,1170),(40,40,40)); S.paste(fp.crop((0,0,540,1170)),(0,0)); S.paste(fp.crop((0,1170,540,2340)),(540,0))
S.paste(p[0].resize((540,1170)),(1080,0)); S.paste(p[1].resize((540,1170)),(1620,0))
S.paste(desktop(True).resize((1000,562)),(2170,0)); S.paste(Image.open(G+'monitor_wanted.png').resize((1000,562)),(2170,600)); S.save('/tmp/claude-0/look/screens.png')
