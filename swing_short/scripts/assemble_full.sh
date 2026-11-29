#!/bin/bash
# join all parts (later parts start on the previous part's last frame -> drop their first frame),
# IDIOT pop-up 0-1.2 s, voice loudest + SFX bed, 540x960, 24.8 s
set -e; cd "$(dirname "$0")/.."
P=parts; mkdir -p outputs /tmp/asm; rm -f /tmp/asm/*
i=0
for f in $P/prev_1_46.mp4 $P/prev_47_92.mp4 $P/prev_93_138.mp4 $P/prev_139_184.mp4; do
  i=$((i+1)); ffmpeg -y -loglevel error -i $f -c:v libx264 -crf 14 -pix_fmt yuv420p -r 30 /tmp/asm/a$i.mp4; done
for b in beat45 beat67 beat89 beat10 beat1112; do
  i=$((i+1)); ffmpeg -y -loglevel error -i $P/$b.mp4 -vf "select=gte(n\,1),setpts=N/FRAME_RATE/TB" -c:v libx264 -crf 14 -pix_fmt yuv420p -r 30 /tmp/asm/a$i.mp4; done
ls /tmp/asm/a*.mp4 | sort -V | sed "s#^#file '#;s#\$#'#" > /tmp/asm/list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i /tmp/asm/list.txt -c copy /tmp/asm/video.mp4
read HX HY < $P/idiot_head.txt; HX=$(python3 -c "print(min(max($HX,0.12),0.86))"); HY=$(python3 -c "print(min(max($HY,0.2),0.8))")
python3 scripts/make_overlay.py $HX $HY 540 960 /tmp/asm/ov.png
ffmpeg -y -loglevel error -i /tmp/asm/video.mp4 -i /tmp/asm/ov.png -i swing_voice.mp3 -i audio/sfx_full.wav -filter_complex \
  "[0:v][1:v]overlay=0:0:enable='lt(t,1.2)',format=yuv420p[v];[2:a]volume=1.0,apad[va];[3:a]volume=0.3[sa];[va][sa]amix=inputs=2:normalize=0:duration=longest[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 17 -preset medium -c:a aac -b:a 192k -t 24.8 -movflags +faststart outputs/swing_final_540.mp4
ffprobe -v error -show_entries format=duration:stream=width,height,nb_frames -of csv=p=0 outputs/swing_final_540.mp4
