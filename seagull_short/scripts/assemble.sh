#!/bin/bash
# usage: assemble.sh FRAMES_DIR OUT.mp4 SIZE(540x960|1080x1920) LAST_FRAME MIX.wav   (seagull_short)
# PS1 frames are already 540x960 (270x480 -> 15-bit dither -> nearest x2); final = nearest x2 again to 1080x1920.
set -e
F=$1; OUT=$2; SIZE=${3:-540x960}; LAST=${4:-414}
HERE=$(cd "$(dirname "$0")" && pwd)
SPEED=${SPEED:-1.2}     # owner: whole video at 1.2x (every frame kept, 24 -> 28.8 fps; voice tempo 1.2x, same pitch)
FR=$(python3 -c "print(24*$SPEED)"); DUR=$(python3 -c "print($LAST/24/$SPEED)")
ffmpeg -y -loglevel error -framerate $FR -start_number 1 -i "$F/f_%04d.png" -i "$5" \
  -frames:v $LAST -vf "${GRADE:+$GRADE,}scale=${SIZE/x/:}:flags=${FLAGS:-neighbor},format=yuv420p" -c:v libx264 -preset slow -crf 16 \
  -af "apad=pad_dur=2,atempo=$SPEED,acompressor=threshold=-20dB:ratio=4:attack=5:release=80:makeup=2,alimiter=limit=0.9,loudnorm=I=${LUFS:--12}:TP=-0.5:LRA=9" -ar 48000 -c:a aac -b:a 192k -t $DUR "$OUT"
echo "wrote $OUT"
