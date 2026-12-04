#!/bin/bash
# usage: assemble.sh FRAMES_DIR OUT.mp4 SIZE(540x960|1080x1920) [LAST_FRAME]
# PS1 frames are already 540x960 (270x480 -> 15-bit dither -> nearest x2); final = nearest x2 again to 1080x1920.
set -e
F=$1; OUT=$2; SIZE=${3:-540x960}; LAST=${4:-447}
HERE=$(cd "$(dirname "$0")" && pwd)
DUR=$(python3 -c "print($LAST/24)")
ffmpeg -y -loglevel error -framerate 24 -start_number 1 -i "$F/f_%04d.png" -i "$HERE/../audio/snakebite_mix.wav" \
  -frames:v $LAST -vf "scale=${SIZE/x/:}:flags=neighbor,format=yuv420p" -c:v libx264 -preset slow -crf 16 \
  -c:a aac -b:a 192k -t $DUR "$OUT"
echo "wrote $OUT"
