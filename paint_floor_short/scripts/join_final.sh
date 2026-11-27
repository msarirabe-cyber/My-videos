#!/bin/bash
# join_final.sh: local frames 1-272 + part3.mp4 (273-367) + part4.mp4 (368-462) -> outputs/paint_floor_final_1080x1920.mp4
set -e
D=$(cd "$(dirname "$0")/.." && pwd)
ffmpeg -y -loglevel error -i $D/part3.mp4 -start_number 273 $D/build/final/f_%04d.png
ffmpeg -y -loglevel error -i $D/part4.mp4 -start_number 368 $D/build/final/f_%04d.png
n=$(ls $D/build/final/f_*.png | wc -l); [ "$n" -eq 462 ] || { echo "have $n frames"; exit 1; }
~/bvenv/bin/python $D/scripts/sfx.py $D/build/anim.pkl $D/build/sfx.wav
mkdir -p $D/outputs
bash $D/scripts/post.sh $D/build/final 720 1280 1 462 $D/outputs/paint_floor_final_1080x1920.mp4 1080x1920
