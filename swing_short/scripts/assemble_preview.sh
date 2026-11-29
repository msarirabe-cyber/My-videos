#!/bin/bash
# frames -> 540x960 mp4 with IDIOT pop-up (0-1.2 s), voice (loudest) + SFX bed
set -e; cd "$(dirname "$0")/.."
FR=${1:-/tmp/claude-0/pv540}; OUT=${2:-outputs/swing_preview_0_6.mp4}; mkdir -p outputs
read HX HY < $FR/idiot_head.txt
python3 scripts/make_overlay.py $HX $HY 540 960 /tmp/idiot_ov.png
ffmpeg -y -loglevel error -framerate 30 -start_number 1 -i $FR/f%04d.png -i /tmp/idiot_ov.png \
  -i swing_voice.mp3 -i audio/sfx_0_6.wav -filter_complex \
  "[0:v][1:v]overlay=0:0:enable='lt(t,1.2)',format=yuv420p[v];[2:a]atrim=0:6.1,volume=1.0[va];[3:a]volume=0.35[sa];[va][sa]amix=inputs=2:normalize=0:duration=first[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 17 -preset medium -c:a aac -b:a 192k -t 6.1 -movflags +faststart $OUT
ffprobe -v error -show_entries format=duration:stream=width,height -of csv=p=0 $OUT
