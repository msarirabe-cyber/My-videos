#!/bin/bash
# frames 720x1280 -> 1080x1920 (lanczos) -> word-timed subtitles -> mix -> mp4 at 1.1x, -8 LUFS (same as the earlier Slimey Shorts)
# usage: LAST=350 OUT=... SIZE=1080x1920 bash bz_finish.sh
set -e
LAST=${LAST:-350}; FR=${FR:-/mnt/project-files/gorilla_burp_short/frames}; T=/tmp/work/burp/post
S=/tmp/work/burp/scripts; SIZE=${SIZE:-1080x1920}
rm -rf $T/up $T/sub; mkdir -p $T/up $T/sub
python3 - <<PY
from PIL import Image
for f in range(1, $LAST + 1):
    Image.open(f'$FR/f{f:04d}.png').convert('RGB').resize((1080, 1920), Image.LANCZOS).save(f'$T/up/f{f:04d}.png')
PY
[ -n "$ICONS" ] && python3 $S/bz_icons.py $T/up $ICONS
(cd $S && LOOK=clean python3 bz_subtitles.py $T/up $T/sub $LAST > /dev/null)
MIX=${MIX:-$T/mix.wav}; [ -f $MIX ] || /tmp/bv/bin/python $S/bz_audio.py $MIX
SPEED=1.1; FPS=$(python3 -c "print(24*$SPEED)"); DUR=$(python3 -c "print($LAST/24/$SPEED)")
ffmpeg -y -loglevel error -framerate $FPS -start_number 1 -i "$T/sub/f%04d.png" -i $MIX \
  -frames:v $LAST -vf "scale=${SIZE/x/:}:flags=lanczos,format=yuv420p" -c:v libx264 -preset slow -crf 16 \
  -af "apad=pad_dur=2,atempo=$SPEED,acompressor=threshold=-20dB:ratio=4:attack=5:release=80:makeup=2,alimiter=limit=0.9,loudnorm=I=-8:TP=-0.5:LRA=9" -ar 48000 -c:a aac -b:a 192k -t $DUR "$OUT"
echo "wrote $OUT"
