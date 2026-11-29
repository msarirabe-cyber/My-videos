#!/bin/bash
# join parts -> upscale 1080x1920 -> IDIOT pop-up 0-1.2 s -> voice+SFX mix
set -e; cd "$(dirname "$0")/.."
printf "file '$PWD/%s'\n" parts/part1.mp4 parts/part2.mp4 parts/part3.mp4 parts/part4.mp4 parts/part5.mp4 > /tmp/parts.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i /tmp/parts.txt -i scripts/idiot_overlay.png -i audio/mix.wav \
  -filter_complex "[0:v]scale=1080:1920:flags=lanczos[v];[v][1:v]overlay=0:0:enable='lt(t,1.2)'[o]" \
  -map "[o]" -map 2:a -c:v libx264 -crf 17 -preset medium -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -t 18.9 -movflags +faststart \
  outputs/walmart_final.mp4
ffprobe -v error -show_entries format=duration:stream=width,height,nb_frames -of csv=p=0 outputs/walmart_final.mp4
