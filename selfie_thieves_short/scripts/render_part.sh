#!/bin/bash
# usage: bash scripts/render_part.sh <shots e.g. 5-8> <first_frame> <last_frame> <name>
# renders the final 720x1280 frames for a part and encodes parts/<name>.mp4 (no audio)
set -e
cd "$(dirname "$0")/.."
PY=${PY:-/home/user/bvenv/bin/python}
$PY scripts/render.py $1 work/final 720 1280 24 $2 $3 || true   # bpy segfaults at exit
mkdir -p parts
ffmpeg -y -loglevel error -framerate 30 -start_number $2 -i work/final/f%04d.png -frames:v $(( $3 - $2 + 1 )) -c:v libx264 -crf 12 -preset slow -pix_fmt yuv420p parts/$4.mp4
echo PART_DONE parts/$4.mp4
