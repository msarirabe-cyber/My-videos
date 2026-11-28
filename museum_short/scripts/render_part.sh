#!/bin/bash
# render_part.sh F0 F1 OUT.mp4  - rebuild the scene exactly from the committed scripts and render frames F0..F1
# (720x1280, Cycles 32 spp + denoise), encode near-lossless. Needs: python3.11, apt EGL libs, bpy==4.2.0 venv.
set -e
D=$(cd "$(dirname "$0")/.." && pwd)
F0=$1; F1=$2; OUT=$3
if [ ! -x ~/bvenv/bin/python ]; then
  python3.11 -m venv ~/bvenv && ~/bvenv/bin/pip install -q bpy==4.2.0 numpy scipy pillow
fi
(apt-get update -qq && apt-get install -y -qq libegl1 libegl-mesa0 libgl1-mesa-dri libgles2) >/dev/null 2>&1 || true
cd $D/scripts
~/bvenv/bin/python build.py 2>&1 | grep -E "BUILD|Error"
~/bvenv/bin/python anim.py 2>&1 | grep -E "SAVED|Error"
~/bvenv/bin/python render_range.py -- $F0 $F1 $D/build/final 720 1280 32 2>&1 | grep -E "RENDER DONE|Error"
ffmpeg -y -loglevel error -framerate 30 -start_number $F0 -i $D/build/final/f_%04d.png -frames:v $((F1 - F0 + 1)) -c:v libx264 -crf 10 -preset slow -pix_fmt yuv420p $OUT
echo "wrote $OUT"
