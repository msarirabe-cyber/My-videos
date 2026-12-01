from PIL import Image, ImageDraw, ImageFont
import sys,os,glob
FACES=['neutral','blink','smile','big grin','scared','scream','shocked','sad','angry','eyes closed']
k,v1,v2,out,title=sys.argv[1:6]
T='/tmp/claude-0/x/tiles/'
font=ImageFont.truetype(glob.glob('/usr/share/fonts/**/DejaVuSans-Bold.ttf',recursive=True)[0],26)
fs=ImageFont.truetype(glob.glob('/usr/share/fonts/**/DejaVuSans-Bold.ttf',recursive=True)[0],20)
S=240; W=S*10; rows=3
im=Image.new('RGB',(W+170,S*rows+60),(118,122,130)); d=ImageDraw.Draw(im)
labels=['approved\nsheet','ours\n(same\nangle)','ours\n(front)']
for r,l in enumerate(labels): d.multiline_text((8,r*S+S//2-40),l,fill='white',font=fs)
alias={'smile':'big grin'} if k=='girl' else {}
for i,n in enumerate(FACES):
    x=170+i*S
    p=T+f'{k}_{alias.get(n,n)}.png'
    if os.path.exists(p) and not (k=='walk' and n in('big grin','scared')):
        t=Image.open(p); t.thumbnail((S-8,S-8)); im.paste(t,(x+(S-t.width)//2,(S-t.height)//2))
    elif k=='walk' and n=='big grin':
        t=Image.open(p); t.thumbnail((S-8,S-8)); im.paste(t,(x+(S-t.width)//2,(S-t.height)//2)); d.text((x+10,S-40),'(old eyes)',fill='yellow',font=fs)
    else:
        d.text((x+40,S//2-10),'(none on\n sheet)',fill='yellow',font=fs)
    for r,v in ((1,v1),(2,v2)):
        t=Image.open(f'/tmp/claude-0/x/sheet/{k}/{v}_{i}.png'); t=t.resize((S,S)); im.paste(t,(x,r*S))
    tw=d.textlength(n,font=font); d.text((x+(S-tw)/2,rows*S+14),n,fill='white',font=font,stroke_width=2,stroke_fill='black')
im.save(out)
