#!/bin/bash
# post.sh FRAMES_DIR W H FIRST LAST OUT.mp4 [upscale_WxH]
# frames + IDIOT pop-up (first 1.2 s) + voice + sfx (no music, no subtitles); optional lanczos upscale
set -e
D=$(cd "$(dirname "$0")/.." && pwd)
FR=$1; W=$2; H=$3; F0=$4; F1=$5; OUT=$6; UP=$7
N=$((F1 - F0 + 1))
OV=$D/build/idiot${W}
[ -f "$OV/o_0001.png" ] || ~/bvenv/bin/python $D/scripts/idiot_overlay.py draw $W $H $OV
python3 - "$OV" "$W" "$H" <<'PY'
import sys, os
from PIL import Image
ov, w, h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
e = None
for f in range(40, 600):
    p = f'{ov}/o_{f:04d}.png'
    if not os.path.exists(p):
        if e is None: e = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        e.save(p)
PY
T0=$(python3 -c "print(($F0-1)/30)"); DUR=$(python3 -c "print($N/30)")
SCALE=""; [ -n "$UP" ] && SCALE=",scale=${UP/x/:}:flags=lanczos"
ffmpeg -y -loglevel error -framerate 30 -start_number $F0 -i $FR/f_%04d.png -framerate 30 -start_number $F0 -i $OV/o_%04d.png \
  -ss $T0 -t $DUR -i $D/museum_voice.mp3 -ss $T0 -t $DUR -i $D/build/sfx.wav \
  -filter_complex "[0:v][1:v]overlay=0:0:shortest=1${SCALE},format=yuv420p[v];[2:a]volume=1.0,apad[va];[3:a]volume=0.6,apad[sa];[va][sa]amix=inputs=2:duration=first:normalize=0,atrim=0:$DUR[a]" \
  -map "[v]" -map "[a]" -frames:v $N -c:v libx264 -crf 17 -preset medium -c:a aac -b:a 192k -r 30 $OUT
echo "wrote $OUT"
