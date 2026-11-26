import subprocess, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FB="/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"; FR="/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
P=[("Monk Eastman","1890s–1910s","Early New York gang boss"),("Big Jack Zelig","1900s–1910s","Lower East Side gang boss"),("Gyp the Blood","1900s–1910s","Zelig gang gunman"),
("Arnold Rothstein","1910s–1920s","\"The Brain\" - 1919 World Series fix"),("Waxey Gordon","1920s–1930s","Prohibition bootlegger"),("Boo Boo Hoff","1920s–1930s","Philadelphia bootlegger"),("Abe Bernstein","1920s–1930s","Led Detroit's Purple Gang"),
("Dutch Schultz","1920s–1930s","Bronx beer baron"),("Louis \"Lepke\" Buchalter","1920s–1930s","Ran Murder, Inc."),
("Abe \"Kid Twist\" Reles","1930s","Mob informant"),("Bugsy Siegel","1920s–1940s","Built Las Vegas's Flamingo"),
("Meyer Lansky","1920s–1970s","\"The Mob's accountant\""),("Mickey Cohen","1930s–1960s","Los Angeles mob boss")]
FILE=[1,2,11,3,4,12,13,5,6,7,8,9,10]
BOX={11:(0,0,1,1),12:(0.1,0,0.9,0.75),13:(0.52,0,1,1),1:(0,0,1,1),2:(0,0,1,0.85),3:(0.13,0,0.77,0.62),4:(0.18,0,0.82,1),5:(0,0,1,1),6:(0.0,0,0.72,0.74),7:(0,0,1,0.93),8:(0.5,0,1,1),9:(0.12,0,0.87,0.78),10:(0.1,0,0.9,0.83)}
W,H=1920,1080; CW=440; GAP=40; STEP=CW+GAP; PH_T,PH_B=90,700
BG=(18,20,26); RED=(200,30,36); BLUE=(20,110,190)
def fit(d,t,font,size,maxw):
    while size>20 and d.textlength(t,font=ImageFont.truetype(font,size))>maxw: size-=2
    return ImageFont.truetype(font,size)
def silhouette(w,h,name):
    im=Image.new("RGB",(w,h),(46,50,58)); d=ImageDraw.Draw(im)
    d.ellipse([w/2-95,150,w/2+95,370],fill=(70,75,85)); d.rounded_rectangle([w/2-185,390,w/2+185,h+60],radius=120,fill=(70,75,85))
    d.polygon([(w/2-130,150),(w/2+130,150),(w/2+90,95),(w/2-90,95)],fill=(60,64,72)); d.rectangle([w/2-150,140,w/2+150,165],fill=(60,64,72))  # fedora
    f=ImageFont.truetype(FR,22); t="PHOTO GOES HERE"; d.text(((w-d.textlength(t,font=f))/2,30),t,font=f,fill=(140,146,156))
    return im
def card(i,p):
    name,era,known=p; im=Image.new("RGB",(CW,H),BG); d=ImageDraw.Draw(im)
    ph=f"photos/{FILE[i]:02d}.jpg"
    if os.path.exists(ph):
        src=Image.open(ph).convert("L").convert("RGB"); b=BOX[FILE[i]]; src=src.crop((int(b[0]*src.width),int(b[1]*src.height),int(b[2]*src.width),int(b[3]*src.height))); sw,sh=src.size; tw,th=CW,PH_B-PH_T; k=max(tw/sw,th/sh); src=src.resize((int(sw*k)+1,int(sh*k)+1),Image.LANCZOS)
        x0=(src.width-tw)//2; y0=int((src.height-th)*0.15); im.paste(src.crop((x0,y0,x0+tw,y0+th)),(0,PH_T))
    else: im.paste(silhouette(CW,PH_B-PH_T,name),(0,PH_T))
    d.rectangle([0,PH_B,CW,PH_B+100],fill=RED); f=fit(d,name,FB,54,CW-30); d.text(((CW-d.textlength(name,font=f))/2,PH_B+50),name,font=f,fill="white",anchor="lm" if False else None) if False else None
    tw=d.textlength(name,font=f); d.text(((CW-tw)/2,PH_B+50),name,font=f,fill="white",anchor="la" if False else "lm")
    d.rectangle([0,PH_B+100,CW,PH_B+200],fill=BLUE); t="Jewish · "+era; f2=fit(d,t,FB,50,CW-30); d.text(((CW-d.textlength(t,font=f2))/2,PH_B+150),t,font=f2,fill="white",anchor="lm")
    f3=fit(d,known,FR,30,CW-20); d.text(((CW-d.textlength(known,font=f3))/2,PH_B+235),known,font=f3,fill=(205,210,218),anchor="lm")
    return im
N=len(P); LEAD=1100; stripW=LEAD+N*STEP+200
strip=Image.new("RGB",(stripW,H),BG)
for i,p in enumerate(P): strip.paste(card(i,p),(LEAD+i*STEP+GAP//2,0))
strip.save("strip.png")
# title card
t=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(t)
for txt,y,sz,c in [("JEWISH GANGSTERS",440,150,(255,255,255)),("OF OLD AMERICA",590,70,(200,30,36))]:
    f=ImageFont.truetype(FB,sz); d.text(((W-d.textlength(txt,font=f))/2,y),txt,font=f,fill=c,anchor="la")
t.save("title.png")
SPEED=150; dur=(stripW-W)/SPEED
subprocess.run(["ffmpeg","-y","-loglevel","error","-loop","1","-framerate","30","-t","3","-i","title.png","-vf","zoompan=z='1+0.0008*on':d=1:s=1920x1080:fps=30,fade=t=out:st=2.6:d=0.4","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","t.mp4"],check=True)
subprocess.run(["ffmpeg","-y","-loglevel","error","-loop","1","-framerate","30","-t",f"{dur:.2f}","-i","strip.png","-vf",f"crop=1920:1080:x='min(t*{SPEED},{stripW-W})':y=0,fade=t=in:d=0.4","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","s.mp4"],check=True)
open("l.txt","w").write("file 't.mp4'\nfile 's.mp4'\n")
subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-i","l.txt","-c","copy","jewish_gangsters_draft.mp4"],check=True)
print("dur",3+dur)
