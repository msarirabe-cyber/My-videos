#!/bin/bash
# Render a part of skyscraper_short. usage: render_part.sh FIRST LAST W H SAMPLES NAME [--flash-from A --flash-to B]
# 1) builds skyscraper_short/scene.blend from scene.py (deterministic) 2) renders frames 3) encodes NAME.mp4 (near-lossless)
set -e
cd "$(dirname "$0")/../.."
F0=$1; F1=$2; W=$3; H=$4; S=$5; NAME=$6
[ -x ~/bpyenv/bin/python ] || (python3.11 -m venv ~/bpyenv && ~/bpyenv/bin/pip -q install bpy==4.2.0 numpy pillow)
bash skyscraper_short/scripts/fetch_ph.sh
[ -f skyscraper_short/scene.blend ] || ~/bpyenv/bin/python skyscraper_short/scripts/scene.py > /tmp/scene_build.log 2>&1 || true
grep -q SAVED /tmp/scene_build.log 2>/dev/null || [ -f skyscraper_short/scene.blend ]
OUT=~/render_$NAME
~/bpyenv/bin/python skyscraper_short/scripts/render_frames.py $OUT/main $W $H $S $F0-$F1 > $OUT.log 2>&1 || true
if [ "$7" == "--flash" ]; then
  ~/bpyenv/bin/python skyscraper_short/scripts/render_frames.py $OUT/flash $W $H $S $8 --cam CamFlash >> $OUT.log 2>&1 || true
fi
mkdir -p skyscraper_short/parts
ffmpeg -y -loglevel error -framerate 30 -start_number $F0 -i $OUT/main/%04d.png -c:v libx264 -preset slow -crf 8 -pix_fmt yuv444p skyscraper_short/parts/$NAME.mp4
[ -d $OUT/flash ] && (cd $OUT/flash && zip -q -r ../../${NAME}_flash.zip . ) && cp ~/${NAME}_flash.zip skyscraper_short/parts/ || true
echo "PART DONE $NAME"
