"""frame-by-frame check sheets: 30 frames per sheet (360x640 frames shown at half size), frame numbers on each"""
import sys, os
from PIL import Image, ImageDraw
ROOT='/home/user/My-videos/hijack_work'
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
out=ROOT+'/work/sheets'
for s0 in range(a, b+1, 30):
    fs=[f for f in range(s0, min(b, s0+29)+1) if os.path.exists(f'{d}/{f:04d}.png')]
    if not fs: continue
    sh=Image.new('RGB',(6*180,5*320))
    for i,f in enumerate(fs):
        im=Image.open(f'{d}/{f:04d}.png').convert('RGB').resize((360,640)).resize((180,320))
        ImageDraw.Draw(im).text((4,4),str(f),fill=(255,255,0)); sh.paste(im,((i%6)*180,(i//6)*320))
    sh.save(f'{out}/{os.path.basename(d.rstrip("/"))}_{s0:04d}.jpg',quality=85)
    print(f'{out}/{os.path.basename(d.rstrip("/"))}_{s0:04d}.jpg')
