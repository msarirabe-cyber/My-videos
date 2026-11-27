#!/bin/bash
# render_part.sh PARTNAME SHOT... : final 720x1280 render of the given shots, encoded to
# stickshift_short/parts/PARTNAME.mp4 (near-lossless, first frame number in PARTNAME.txt)
set -e
cd "$(dirname "$0")/../.."
if ! /opt/bvenv/bin/python -c "import bpy" 2>/dev/null; then
  python3.11 -m venv /opt/bvenv && /opt/bvenv/bin/pip install -q bpy==4.2.0 numpy pillow
fi
P=$1; shift
OUT=stickshift_short/work/final_$P; mkdir -p $OUT stickshift_short/parts
stickshift_short/scripts/render_all.sh $OUT 720x1280 24 "$@" | tee stickshift_short/work/final_$P.log
FIRST=$(ls $OUT | head -1 | sed 's/f0*\([0-9]*\).png/\1/')
ffmpeg -y -loglevel error -framerate 30 -start_number $FIRST -i $OUT/f%04d.png -c:v libx264 -crf 10 -preset slow -pix_fmt yuv444p stickshift_short/parts/$P.mp4
echo "$FIRST $(ls $OUT | wc -l)" > stickshift_short/parts/$P.txt
grep RENDER_TIME stickshift_short/work/final_$P.log >> stickshift_short/parts/$P.txt
