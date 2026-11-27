#!/bin/bash
# assemble.sh <frames_dir> <out.mp4> <width> <height> [last_frame]
# frames f_0001.png ... ; adds the IDIOT pop-up overlay, the voice + sound effects mix; scales to WxH (lanczos)
set -e
D=$(cd "$(dirname "$0")/.." && pwd)
FR=$1; OUT=$2; W=$3; H=$4; LAST=${5:-702}
python3 "$D/scripts/sfx.py" "$D/sfx.wav" >/dev/null
ffmpeg -v error -y -i "$D/nuggets_voice.mp3" -i "$D/sfx.wav" -filter_complex "[0]apad=whole_dur=23.4[v];[1]volume=0.6[s];[v][s]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95" -t 23.4 -ar 48000 "$D/mix.wav"
OV=$(mktemp -d); python3 "$D/scripts/idiot_overlay.py" draw $W $H $OV
DUR=$(python3 -c "print($LAST/30)")
ffmpeg -v error -y -framerate 30 -i "$FR/f_%04d.png" -framerate 30 -i "$OV/o_%04d.png" -i "$D/mix.wav" \
  -filter_complex "[0:v]scale=${W}:${H}:flags=lanczos,format=rgba[b];[b][1:v]overlay=0:0:eof_action=pass,format=yuv420p[v]" \
  -map "[v]" -map 2:a -t $DUR -c:v libx264 -preset slow -crf 16 -c:a aac -b:a 192k -movflags +faststart "$OUT"
rm -rf $OV
