#!/bin/bash
# Render shots A..B of the TV short at final settings and pack them into one video-only file.
# usage: bash tv_short/scripts/render_part.sh <first shot> <last shot> <out.mp4>
set -e
cd "$(dirname "$0")/../.."
for s in $(seq $1 $2); do
  rm -rf tv_short/frames/s$s
  ~/bvenv/bin/python tv_short/scripts/render.py $s 720 1280 12 > /tmp/render_s$s.log 2>&1 || { tail -20 /tmp/render_s$s.log; exit 1; }
  grep DONE /tmp/render_s$s.log
done
LIST=$(mktemp)
for s in $(seq $1 $2); do for f in tv_short/frames/s$s/[0-9]*.png; do echo "file '$PWD/$f'"; echo "duration 0.0333333"; done; done > $LIST
ffmpeg -y -loglevel error -f concat -safe 0 -i $LIST -vsync cfr -r 30 -c:v libx264 -crf 10 -preset slow -pix_fmt yuv420p $3
echo "wrote $3"
