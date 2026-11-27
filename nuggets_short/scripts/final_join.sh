#!/bin/bash
# join the 4 rendered parts (720x1280) into frames, then assemble the final 1080x1920 with voice, sfx and the IDIOT pop-up
set -e
D=$(cd "$(dirname "$0")/.." && pwd)
FR=$(mktemp -d)
for p in "$D"/parts/part_*.mp4; do
  s=$(basename "$p" .mp4 | sed 's/part_0*\([0-9]*\)-.*/\1/')
  ffmpeg -v error -i "$p" -start_number $s "$FR/f_%04d.png"
done
n=$(ls "$FR" | wc -l); echo "frames: $n"
bash "$D/scripts/assemble.sh" "$FR" "$D/outputs/nuggets_final_1080x1920.mp4" 1080 1920 702
rm -rf "$FR"
