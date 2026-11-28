#!/bin/bash
# join parts/part1.mp4 + parts/part2.mp4, add the IDIOT pop-up and the voice/sfx mix, upscale to 1080x1920
set -e
cd "$(dirname "$0")/.."
python3 scripts/idiot_overlay.py draw 720 1280 work/overlay_720 >/dev/null
python3 - <<PY
import os
from PIL import Image
d='work/overlay_720'; e=Image.new('RGBA',(720,1280),(0,0,0,0))
for f in range(1, 589):
    p=f'{d}/o_{f:04d}.png'
    if not os.path.exists(p): e.save(p)
PY
python3 scripts/audio.py >/dev/null
printf "file '%s'\nfile '%s'\n" "$PWD/parts/part1.mp4" "$PWD/parts/part2.mp4" > work/parts.txt
ffmpeg -v error -y -f concat -safe 0 -i work/parts.txt -c copy work/joined.mp4
mkdir -p outputs
ffmpeg -v error -y -i work/joined.mp4 -framerate 30 -start_number 1 -i work/overlay_720/o_%04d.png -i work/mix.wav \
  -filter_complex "[0:v][1:v]overlay=0:0,scale=1080:1920:flags=lanczos,format=yuv420p[v]" -map "[v]" -map 2:a \
  -frames:v 588 -c:v libx264 -crf 16 -preset slow -c:a aac -b:a 192k outputs/wrongnumber_final_1080x1920.mp4
ffprobe -v error -show_entries stream=width,height,nb_frames -show_entries format=duration -of compact outputs/wrongnumber_final_1080x1920.mp4
