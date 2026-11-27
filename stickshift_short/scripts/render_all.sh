#!/bin/bash
# render_all.sh OUTDIR RES SAMPLES SHOT... : renders each shot's frames into OUTDIR (global frame numbers)
OUT=$1; RES=$2; SM=$3; shift 3
D=$(dirname "$0")
for sh in "$@"; do
  /opt/bvenv/bin/python "$D/render.py" $sh --res $RES --samples $SM --out "$OUT" 2>&1 | grep -E "RENDER_TIME|Error|Traceback" | grep -v "pack file"
done
