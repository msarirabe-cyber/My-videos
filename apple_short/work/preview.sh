#!/usr/bin/env bash
# Checkpoint 2: 6-second 540x960 preview of the opening, both versions.
cd "$(dirname "$0")/.."
PY=/opt/bpyenv/bin/python
for V in people noppl; do
  T0=$(date +%s)
  for sh in A1 A2 A3 B1 B2; do
    VERSION=$V $PY work/render.py $sh build/$V/preview/$sh --frames 0-179 --res 540 960 --spp 10 2>&1 | grep --line-buffered -E '^BUILD|^TOTAL|Error|Trace'
  done
  T1=$(date +%s); echo "RENDER_$V $((T1-T0)) s"
  $PY work/post.py build/$V/preview outputs/preview_${V}_6s_540x960.mp4 --end 179 2>&1 | tail -1
done
echo PREVIEW_DONE
