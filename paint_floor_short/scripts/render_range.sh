#!/bin/bash
# Final render of a frame range (720x1280, 12 samples) -> paint_floor_short/<name>.mp4 (video only, near-lossless)
# usage: bash paint_floor_short/scripts/render_range.sh FIRST LAST NAME
# Rebuilds the exact same scene from the committed scripts (deterministic).
set -e
D=$(cd "$(dirname "$0")/.." && pwd)
F0=$1; F1=$2; NAME=$3
if ! ~/bvenv/bin/python -c "import bpy, scipy, PIL" 2>/dev/null; then
  python3.11 -m venv ~/bvenv && ~/bvenv/bin/pip install -q bpy==4.2.0 numpy scipy pillow
fi
mkdir -p $D/build
[ -f $D/build/full.blend ] || ~/bvenv/bin/python $D/scripts/build_all.py -- $D/build/full.blend
~/bvenv/bin/python $D/scripts/render_part.py -- $D/build/full.blend $F0 $F1 $D/build/final 720x1280 12
ffmpeg -y -loglevel error -framerate 30 -start_number $F0 -i $D/build/final/f_%04d.png -frames:v $((F1 - F0 + 1)) \
  -c:v libx264 -crf 10 -preset slow -pix_fmt yuv444p $D/$NAME.mp4
echo "wrote $D/$NAME.mp4"
