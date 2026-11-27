import subprocess, os
from PIL import Image, ImageDraw, ImageFont
FB="/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"; FR="/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
# ascending: build up to the richest
P=[("Nikola Jović","Heat · $16.2M","Overpaid 2nd Team","Nikola_Jovic",(0.5,0.4,0.85)),
("Patrick Williams","Bulls · $18M","Never developed as hoped","Patrick_Williams",(0.6,0.4,0.6)),
("Jakob Poeltl","Raptors · $19.5M","Overpaid 2nd Team","Jakob_Poeltl",(0.57,0.45,0.6)),
("Christian Braun","Nuggets · $21.6M","Three-point shot fell off","Christian_Braun",(0.5,0.4,1.0)),
("Jordan Poole","Pelicans · $34M","Overpaid 2nd Team","Jordan_Poole",(0.66,0.36,0.5)),
("Jerami Grant","Grizzlies · $34.2M","Overpaid 2nd Team","Jerami_Grant",(0.45,0.5,0.6)),
("Jalen Green","Suns · $36.3M","Overpaid 2nd Team","Jalen_Green",(0.5,0.4,0.95)),
("Ja Morant","Blazers · $42.2M","Only 79 games in 3 seasons","Ja_Morant",(0.55,0.4,0.9)),
("Paul George","Celtics · $54.1M","Age 36, 25-game suspension","Paul_George",(0.5,0.35,0.95)),
("Joel Embiid","76ers · $58.1M","No 60-game season since 2022","Joel_Embiid",(0.55,0.4,0.85))]
import json
try: OV=json.load(open("crops.json"))
except Exception: OV={}
W,H=1920,1080; CW=440; GAP=40; STEP=CW+GAP; PH_T,PH_B=90,700; PW,PHh=CW,PH_B-PH_T
BG=(16,22,20); RED=(200,30,36); GREEN=(214,96,16)
def fit(d,t,font,size,maxw):
    while size>20 and d.textlength(t,font=ImageFont.truetype(font,size))>maxw: size-=2
    return ImageFont.truetype(font,size)
def photo(key,box):
    fn=f"raw/{key}.jpg" if key else None
    if not fn or not os.path.exists(fn):
        im=Image.new("RGB",(PW,PHh),(46,52,50)); d=ImageDraw.Draw(im)
        d.ellipse([PW/2-95,130,PW/2+95,350],fill=(72,80,77)); d.rounded_rectangle([PW/2-185,375,PW/2+185,PHh+60],radius=120,fill=(72,80,77)); return im
    src=Image.open(fn).convert("RGB"); box=OV.get(key,box); cx,cy,wf=box
    w=wf*src.width; h=w*PHh/PW
    if h>src.height: h=src.height; w=h*PW/PHh
    x0=min(max(0,cx*src.width-w/2),src.width-w); y0=min(max(0,cy*src.height-h/2),src.height-h)
    return src.crop((int(x0),int(y0),int(x0+w),int(y0+h))).resize((PW,PHh),Image.LANCZOS)
def card(p):
    name,worth,line,key,box=p; im=Image.new("RGB",(CW,H),BG); d=ImageDraw.Draw(im)
    im.paste(photo(key,box),(0,PH_T))
    d.rectangle([0,PH_B,CW,PH_B+100],fill=RED); f=fit(d,name,FB,54,CW-30); d.text(((CW-d.textlength(name,font=f))/2,PH_B+50),name,font=f,fill="white",anchor="lm")
    t=worth; d.rectangle([0,PH_B+100,CW,PH_B+200],fill=GREEN); f2=fit(d,t,FB,56,CW-30); d.text(((CW-d.textlength(t,font=f2))/2,PH_B+150),t,font=f2,fill="white",anchor="lm")
    f3=fit(d,line,FR,30,CW-20); d.text(((CW-d.textlength(line,font=f3))/2,PH_B+235),line,font=f3,fill=(210,218,214),anchor="lm")
    return im
P=[p for p in P if p[3] and os.path.exists(f"raw/{p[3]}.jpg")]
N=len(P); LEAD=1100; stripW=LEAD+N*STEP+200
strip=Image.new("RGB",(stripW,H),BG)
for i,p in enumerate(P): strip.paste(card(p),(LEAD+i*STEP+GAP//2,0))
strip.save("strip.png")
t=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(t)
for txt,y,sz,c in [("MOST OVERPAID",440,150,(255,255,255)),("NBA PLAYERS · 2026-27",590,70,(240,120,30))]:
    f=ImageFont.truetype(FB,sz); d.text(((W-d.textlength(txt,font=f))/2,y),txt,font=f,fill=c)
t.save("title.png")
SPEED=150; dur=(stripW-W)/SPEED+1.5
subprocess.run(["ffmpeg","-y","-loglevel","error","-loop","1","-framerate","30","-t","3","-i","title.png","-vf","zoompan=z='1+0.0008*on':d=1:s=1920x1080:fps=30,fade=t=out:st=2.6:d=0.4","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","t.mp4"],check=True)
subprocess.run(["ffmpeg","-y","-loglevel","error","-loop","1","-framerate","30","-t",f"{dur:.2f}","-i","strip.png","-vf",f"crop=1920:1080:x='min(t*{SPEED},{stripW-W})':y=0,fade=t=in:d=0.4","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","s.mp4"],check=True)
open("l.txt","w").write("file 't.mp4'\nfile 's.mp4'\n")
subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-i","l.txt","-c","copy","overpaid_nba.mp4"],check=True)
print("dur",3+dur)
