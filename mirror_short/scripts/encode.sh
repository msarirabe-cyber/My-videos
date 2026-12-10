#!/bin/bash
# subtitles -> 1080x1920 (nearest-neighbour upscale, PS1 pixels) + mixed audio -> outputs/$1
set -e
X=/tmp/claude-0/x/mir; D=$(cd "$(dirname "$0")" && pwd)
rm -rf $X/subbed $X/circ; python3 $D/circles.py $X/frames $X/circ $X/proj.json; python3 $D/subs.py $X/circ $X/subbed
ffmpeg -y -v error -framerate 24 -i $X/subbed/%04d.png -i $X/aud_final.wav -vf "scale=1080:1920:flags=neighbor,format=yuv420p" \
  -c:v libx264 -preset slow -crf 16 -c:a aac -b:a 256k -shortest -movflags +faststart $D/../outputs/$1
ffprobe -v error -show_entries format=duration -of csv=p=0 $D/../outputs/$1
