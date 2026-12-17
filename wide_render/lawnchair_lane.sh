#!/bin/bash
# Render part of the lawn chair Short in true 16:9 at 1920x1080, 32 samples (denoised), then pack it as a near-lossless video part.
# usage (from the repo root): bash wide_render/lawnchair_lane.sh LANE "scene first last" ["scene first last" ...]
# scenes: sky 1-173, truck 174-312, yard 313-839, high 840-1293, dusk 1294-1725 (30 fps frames)
set -e
LANE=$1; shift
REPO=$(pwd); W=/home/user/lc_wt
[ -d $W ] || { git fetch -q origin ccr-391c220c-atr1p5 && git worktree add -q $W FETCH_HEAD; }
cp $REPO/wide_render/lawnchair_run.py $W/lawnchair_short/scripts/run.py
mkdir -p $W/lawnchair_short/work; [ -d $W/lawnchair_short/work/ph ] || tar -xf $W/lawnchair_short/render_deps.tar -C $W/lawnchair_short/work
PY=/home/user/bl/bin/python
[ -x $PY ] || { python3.11 -m venv /home/user/bl && $PY -m pip install -q bpy==4.2.0 numpy pillow; }
OUT=$W/lawnchair_short/work/wide_$LANE; mkdir -p $OUT
cd $W/lawnchair_short/scripts
for s in "$@"; do set -- $s
  WIDE_K=0.9 $PY run.py $1 render $2 $3 1920 1080 32 $OUT > $OUT/log_$1_$2.txt 2>&1 || true   # bpy segfaults at exit after the last frame: harmless
done
cd $REPO; mkdir -p wide_render/parts
F0=$(ls $OUT/f*.png | head -1 | sed 's/.*f0*\([0-9]*\)\.png/\1/')
ffmpeg -v error -y -framerate 30 -start_number $F0 -i $OUT/f%04d.png -c:v libx264 -crf 10 -preset slow -pix_fmt yuv420p wide_render/parts/lawnchair_lane$LANE.mp4
cp $OUT/head_*.json wide_render/parts/ 2>/dev/null || true
echo "lane $LANE frames $(ls $OUT/f*.png | wc -l)"
