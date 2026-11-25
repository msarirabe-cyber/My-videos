#!/bin/bash
# Join the render parts, upscale 720x1280 -> 1080x1920, burn captions, add voice+SFX.
set -e
V=$(cd "$(dirname "$0")/.." && pwd)
cd "$V"
ls parts/part*.mp4 | sort -V | sed "s|^|file '$V/|; s|$|'|" > /tmp/parts.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i /tmp/parts.txt -c copy /tmp/joined.mp4
ffmpeg -y -loglevel error -i /tmp/joined.mp4 -i outputs/invisible_mix.wav \
  -vf "scale=1080:1920:flags=lanczos,ass=subs.ass" \
  -c:v libx264 -crf 17 -preset medium -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 192k -shortest outputs/invisible_final.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 outputs/invisible_final.mp4
