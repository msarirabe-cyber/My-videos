#!/bin/bash
# assemble frames + IDIOT pop-up + voice/sfx mix:  assemble.sh FRAMES_DIR W H OUT.mp4 [FIRST LAST] [UPSCALE_W UPSCALE_H]
set -e
cd "$(dirname "$0")/.."
D=$1; W=$2; H=$3; OUT=$4; A=${5:-1}; B=${6:-588}; UW=${7:-$W}; UH=${8:-$H}
python3 scripts/idiot_overlay.py draw $W $H work/overlay_${W} >/dev/null
# overlay frames exist for 1..39; build a full-length overlay sequence (transparent after)
python3 - <<PY
import os
from PIL import Image
d='work/overlay_${W}'; e=Image.new('RGBA',(${W},${H}),(0,0,0,0))
for f in range(1, ${B}+1):
    p=f'{d}/o_{f:04d}.png'
    if not os.path.exists(p): e.save(p)
PY
python3 scripts/audio.py >/dev/null
N=$((B - A + 1))
ffmpeg -v error -y -framerate 30 -start_number $A -i $D/f%04d.png -framerate 30 -start_number $A -i work/overlay_${W}/o_%04d.png \
  -ss $(python3 -c "print(($A-1)/30)") -i work/mix.wav \
  -filter_complex "[0:v][1:v]overlay=0:0,scale=${UW}:${UH}:flags=lanczos,format=yuv420p[v]" -map "[v]" -map 2:a \
  -frames:v $N -c:v libx264 -crf 17 -preset slow -c:a aac -b:a 192k -shortest $OUT
echo "-> $OUT"
