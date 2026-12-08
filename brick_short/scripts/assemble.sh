#!/bin/bash
# usage: assemble.sh FRAMES_DIR OUT.mp4 SIZE(540x960|1080x1920) [LAST_FRAME]
# PS1 frames are 540x960 (270x480 -> 15-bit dither -> nearest x2); final = nearest x2 again to 1080x1920. 24 fps.
# SPEED=1.3 (env) plays everything faster (owner 12-08): video setpts, audio atempo (pitch kept), 30 fps out.
set -e
F=$1; OUT=$2; SIZE=${3:-540x960}; LAST=${4:-440}
HERE=$(cd "$(dirname "$0")" && pwd)
SPEED=${SPEED:-1}
DUR=$(python3 -c "print($LAST/24/$SPEED)")
OFPS=$(python3 -c "print(30 if $SPEED != 1 else 24)")
ffmpeg -y -loglevel error -framerate 24 -start_number 1 -i "$F/f_%04d.png" -i "$HERE/../audio/brick_mix.wav" \
  -vf "setpts=PTS/$SPEED${SUBS:+,subtitles=$SUBS},scale=${SIZE/x/:}:flags=neighbor,fps=$OFPS,format=yuv420p" -c:v libx264 -preset slow -crf 16 \
  -af "atempo=$SPEED,loudnorm=I=-12:TP=-1.0:LRA=9" -ar 48000 -c:a aac -b:a 192k -t $DUR "$OUT"
echo "wrote $OUT"
