#!/bin/bash
# Render whole shots at final settings and store them as high-quality JPGs in gator_short/build/parts/
# usage: bash render_range.sh SHOT [SHOT ...]
cd "$(dirname "$0")"
P=${PY:-/home/user/venv/bin/python}
OUT=../build/frames_final
mkdir -p $OUT ../build/parts
for s in "$@"; do
  $P shots.py -- $s --res 720x1280 --samples 12 --out $OUT > /tmp/render_shot$s.log 2>&1 || echo "shot $s FAILED"
  for f in $OUT/f*.png; do
    b=$(basename $f .png); [ -f ../build/parts/$b.jpg ] || python3 -c "from PIL import Image; Image.open('$f').convert('RGB').save('../build/parts/$b.jpg', quality=95)"
  done
  echo "shot $s done"
done
