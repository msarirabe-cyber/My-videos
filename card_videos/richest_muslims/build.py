import subprocess, os
from PIL import Image, ImageDraw, ImageFont
FB="/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"; FR="/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
# ascending: build up to the richest
P=[("Bahaa Hariri","$2.3B","Lebanon · construction","Bahaa_Hariri",(0.5,0.4,0.9)),
("Abdullah Al Rajhi","$2.6B","Saudi Arabia · Al Rajhi Bank","Abdullah_Al_Rajhi",(0.5,0.45,0.62)),
("Mohamed Alabbar","$3B","UAE · Emaar, Burj Khalifa","Mohamed_Alabbar",(0.37,0.35,0.7)),
("Issad Rebrab","$3.6B","Algeria · Cevital food","Issad_Rebrab",(0.45,0.32,0.62)),
("Najib Mikati","$3.6B","Lebanon · telecom","Najib_Mikati",(0.79,0.42,0.3)),
("Mohamed Mansour","$4B","Egypt · cars & machinery","Mohamed_Mansour",(0.47,0.36,0.75)),
("Abdulla Al Ghurair","$4.5B","UAE · banking & food",None,None),
("Abdulla Al Futtaim","$4.8B","UAE · cars & retail",None,None),
("Hamad bin Jassim","$5.2B","Qatar · investments","Hamad_bin_Jassim_Al_Thani",(0.71,0.55,0.3)),
("Azim Premji","$8.7B","India · Wipro software","Azim_Premji",(0.72,0.45,0.42)),
("Sulaiman Al Habib","$10.2B","Saudi Arabia · hospitals",None,None),
("Shahid Khan","$15.3B","USA · car parts, Jaguars","Shahid_Khan",(0.5,0.4,0.8)),
("Hussain Sajwani","$15.3B","UAE · DAMAC Properties","Hussain_Sajwani",(0.55,0.45,0.8)),
("Prince Alwaleed","$19.9B","Saudi Arabia · Kingdom Holding","Prince_Alwaleed_bin_Talal",(0.5,0.5,1.0)),
("Aliko Dangote","$28.5B","Nigeria · cement, oil refinery","Aliko_Dangote",(0.5,0.4,0.9))]
import json
try: OV=json.load(open("crops.json"))
except Exception: OV={}
W,H=1920,1080; CW=440; GAP=40; STEP=CW+GAP; PH_T,PH_B=90,700; PW,PHh=CW,PH_B-PH_T
BG=(16,22,20); RED=(200,30,36); GREEN=(0,122,74)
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
    t="Muslim · "+worth; d.rectangle([0,PH_B+100,CW,PH_B+200],fill=GREEN); f2=fit(d,t,FB,56,CW-30); d.text(((CW-d.textlength(t,font=f2))/2,PH_B+150),t,font=f2,fill="white",anchor="lm")
    f3=fit(d,line,FR,30,CW-20); d.text(((CW-d.textlength(line,font=f3))/2,PH_B+235),line,font=f3,fill=(210,218,214),anchor="lm")
    return im
P=[p for p in P if p[3] and os.path.exists(f"raw/{p[3]}.jpg")]
N=len(P); LEAD=1100; stripW=LEAD+N*STEP+200
strip=Image.new("RGB",(stripW,H),BG)
for i,p in enumerate(P): strip.paste(card(p),(LEAD+i*STEP+GAP//2,0))
strip.save("strip.png")
t=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(t)
for txt,y,sz,c in [("RICHEST MUSLIMS",440,150,(255,255,255)),("IN THE WORLD · 2026",590,70,(0,170,100))]:
    f=ImageFont.truetype(FB,sz); d.text(((W-d.textlength(txt,font=f))/2,y),txt,font=f,fill=c)
t.save("title.png")
SPEED=150; dur=(stripW-W)/SPEED+1.5
subprocess.run(["ffmpeg","-y","-loglevel","error","-loop","1","-framerate","30","-t","3","-i","title.png","-vf","zoompan=z='1+0.0008*on':d=1:s=1920x1080:fps=30,fade=t=out:st=2.6:d=0.4","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","t.mp4"],check=True)
subprocess.run(["ffmpeg","-y","-loglevel","error","-loop","1","-framerate","30","-t",f"{dur:.2f}","-i","strip.png","-vf",f"crop=1920:1080:x='min(t*{SPEED},{stripW-W})':y=0,fade=t=in:d=0.4","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","s.mp4"],check=True)
open("l.txt","w").write("file 't.mp4'\nfile 's.mp4'\n")
subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-i","l.txt","-c","copy","richest_muslims.mp4"],check=True)
print("dur",3+dur)
