#!/bin/bash
# FINAL render of a part at 720x1280 -> work/final/fNNNN.png and parts/PART.mp4 (near-lossless, no audio)
# usage: render_part.sh PART "block f_a f_b" ["block f_a f_b" ...]
#  part1: render_part.sh part1 "room 1 110" "office 111 252" "room 253 273"
#  part2: render_part.sh part2 "lot 274 429" "house 430 511" "arrest 512 588"
set -e
cd "$(dirname "$0")/.."
P=${PY:-$HOME/bvenv/bin/python}
PART=$1; shift
mkdir -p work/final parts
FIRST=""; LAST=""
for spec in "$@"; do
  set -- $spec
  [ -z "$FIRST" ] && FIRST=$2; LAST=$3
  $P scripts/render_block.py -- $1 $2 $3 --res 720x1280 --samples 20 --out work/final/ > work/final_$1_$2.log 2>&1
  echo "$spec rendered"
done
ffmpeg -v error -y -framerate 30 -start_number $FIRST -i work/final/f%04d.png -frames:v $((LAST - FIRST + 1)) -c:v libx264 -crf 10 -preset slow -pix_fmt yuv444p parts/$PART.mp4
echo "parts/$PART.mp4 frames $FIRST-$LAST"
