#!/bin/bash
# rebuild + render test frames at 270x480 into a labelled sheet
cd /home/user/My-videos/selfie_short/build
~/bvenv/bin/python build_video.py -- /home/user/selfie.blend > /tmp/claude-0/build.log 2>&1; grep -E "Error|Traceback" -A8 /tmp/claude-0/build.log | head -20
rm -rf /tmp/claude-0/t1; ~/bvenv/bin/python render_video.py -- /home/user/selfie.blend /tmp/claude-0/t1 270 480 4 "$1" 2>&1 | grep -E "Error" 
cd /tmp/claude-0/t1 && python3 -c "
from PIL import Image, ImageDraw
import glob
fs=sorted(glob.glob('*.png'))
W=Image.new('RGB',(270*7,505*((len(fs)+6)//7)),'white'); d=ImageDraw.Draw(W)
for i,f in enumerate(fs):
  x,y=(i%7)*270,(i//7)*505; W.paste(Image.open(f),(x,y+25)); d.text((x+5,y+5),f,fill='black')
W.save('/home/user/My-videos/selfie_short/build/peek_t1.jpg',quality=85)"
