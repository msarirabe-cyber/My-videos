#!/bin/bash
# every frame at 360x640 for the frame-by-frame check (contact sheets)
cd "$(dirname "$0")/.."
P=~/bvenv/bin/python; O=work/check/
mkdir -p $O
r(){ $P scripts/render_block.py -- $1 $2 $3 --res 360x640 --samples 8 --out $O > work/check_$1_$2.log 2>&1; }
r room 1 110 & r office 111 252 & wait
r room 253 273 & r lot 274 429 & wait
r house 430 511 & r arrest 512 588 & wait
