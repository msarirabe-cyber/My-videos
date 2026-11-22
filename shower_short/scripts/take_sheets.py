import sys, os, glob
from PIL import Image, ImageDraw, ImageFont
D="/home/user/My-videos/shower_short/render/low/"; O=D+"rawsheets/"; os.makedirs(O,exist_ok=True)
font=ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf",20)
for take in sys.argv[1:]:
    fs=sorted(glob.glob(D+f"{take}_[0-9]*.png"))
    for s0 in range(0,len(fs),30):
        W=Image.new('RGB',(6*170,5*302),(20,20,20))
        for k,p in enumerate(fs[s0:s0+30]):
            im=Image.open(p).convert('RGB').resize((170,302)); d=ImageDraw.Draw(im)
            d.text((4,3),os.path.basename(p)[len(take)+1:-4].lstrip('0'),font=font,fill=(255,50,50),stroke_width=2,stroke_fill=(0,0,0))
            W.paste(im,((k%6)*170,(k//6)*302))
        W.save(O+f"{take}_{s0//30:02d}.jpg",quality=80)
    print(take,len(fs))
