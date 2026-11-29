#!/bin/bash
# FINAL: 720x1280 parts -> join (later parts start on the previous part's last frame -> drop it)
# -> upscale 1080x1920 (lanczos) -> IDIOT pop-up 0-1.2 s -> new voice (loudest) + SFX -> 21.45 s
set -e; cd "$(dirname "$0")/.."
P=parts; mkdir -p outputs /tmp/fin; rm -f /tmp/fin/*
i=0
for f in $P/final_1_39.mp4 $P/final_40_78.mp4 $P/final_79_116.mp4 $P/final_117_154.mp4; do
  i=$((i+1)); ffmpeg -y -loglevel error -i $f -c:v libx264 -crf 12 -pix_fmt yuv420p -r 30 /tmp/fin/a$i.mp4; done
for b in beat45 beat67 beat89 beat10 beat1112; do
  i=$((i+1)); ffmpeg -y -loglevel error -i $P/${b}_720.mp4 -vf "select=gte(n\,1),setpts=N/FRAME_RATE/TB" -c:v libx264 -crf 12 -pix_fmt yuv420p -r 30 /tmp/fin/a$i.mp4; done
# 14.00: firefighters arrive (time jump) -> 5-frame dissolve from beat 8-9's last frame into beat 10
N7=$(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 /tmp/fin/a7.mp4)
ffmpeg -y -loglevel error -i /tmp/fin/a7.mp4 -i /tmp/fin/a8.mp4 -filter_complex \
  "[0:v]tpad=stop_mode=clone:stop=5[x];[x][1:v]xfade=transition=fade:duration=$(python3 -c "print(5/30)"):offset=$(python3 -c "print($N7/30)"),format=yuv420p[v]" \
  -map "[v]" -c:v libx264 -crf 12 -r 30 /tmp/fin/a7x.mp4 && rm /tmp/fin/a7.mp4 /tmp/fin/a8.mp4 && mv /tmp/fin/a7x.mp4 /tmp/fin/a7.mp4
# 16.20: medics arrive (time jump) -> same 5-frame dissolve into beat 11-12
N7=$(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 /tmp/fin/a7.mp4)
ffmpeg -y -loglevel error -i /tmp/fin/a7.mp4 -i /tmp/fin/a9.mp4 -filter_complex \
  "[0:v]tpad=stop_mode=clone:stop=5[x];[x][1:v]xfade=transition=fade:duration=$(python3 -c "print(5/30)"):offset=$(python3 -c "print($N7/30)"),format=yuv420p[v]" \
  -map "[v]" -c:v libx264 -crf 12 -r 30 /tmp/fin/a7x.mp4 && rm /tmp/fin/a7.mp4 /tmp/fin/a9.mp4 && mv /tmp/fin/a7x.mp4 /tmp/fin/a7.mp4
ls /tmp/fin/a*.mp4 | sort -V | sed "s#^#file '#;s#\$#'#" > /tmp/fin/list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i /tmp/fin/list.txt -c copy /tmp/fin/video.mp4
read HX HY < $P/idiot_head.txt; HX=$(python3 -c "print(min(max($HX,0.12),0.86))"); HY=$(python3 -c "print(min(max($HY,0.2),0.8))")
python3 scripts/make_overlay.py $HX $HY 1080 1920 /tmp/fin/ov.png
ffmpeg -y -loglevel error -i /tmp/fin/video.mp4 -i /tmp/fin/ov.png -i swing_voice.mp3 -i audio/sfx_final.wav -filter_complex \
  "[0:v]scale=1080:1920:flags=lanczos[s];[s][1:v]overlay=0:0:enable='lt(t,1.2)',format=yuv420p[v];[2:a]volume=1.0,apad[va];[3:a]volume=0.3[sa];[va][sa]amix=inputs=2:normalize=0:duration=longest[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 17 -preset medium -c:a aac -b:a 192k -t 21.45 -movflags +faststart outputs/swing_final.mp4
ffprobe -v error -show_entries format=duration:stream=width,height,nb_frames -of csv=p=0 outputs/swing_final.mp4
