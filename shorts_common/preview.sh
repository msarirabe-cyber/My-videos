#!/usr/bin/env bash
# Checkpoint 2: 6-second 540x960 previews of the openings of both shorts.
cd "$(dirname "$0")/.."
PY=/opt/bpyenv/bin/python
for sh in A BC; do
  f=$([ $sh = A ] && echo 0-102 || echo 103-143)
  $PY shorts_common/render.py bullet $sh --frames $f --res 540 960 --samples 8 --out build/bullet/preview --skip-existing 2>&1 | grep --line-buffered -E 'BUILD|TOTAL|Error|Trace'
done
for sh in A B1; do
  f=$([ $sh = A ] && echo 0-102 || echo 103-143)
  $PY shorts_common/render.py plane $sh --frames $f --res 540 960 --samples 8 --out build/plane/preview --skip-existing 2>&1 | grep --line-buffered -E 'BUILD|TOTAL|Error|Trace'
done
$PY shorts_common/post_common.py bullet build/bullet/preview outputs/bullet_preview_6s_540x960.mp4 --end 143 2>&1 | tail -2
$PY shorts_common/post_common.py plane build/plane/preview outputs/plane_preview_6s_540x960.mp4 --end 143 2>&1 | tail -2
echo PREVIEW_DONE
