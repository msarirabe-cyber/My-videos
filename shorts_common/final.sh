#!/usr/bin/env bash
# Final render at 720x1280 (Cycles, 8 samples + denoise, motion blur), post, upscale to 1080x1920.
SHORT=$1
cd "$(dirname "$0")/.."
PY=/opt/bpyenv/bin/python
OUT=build/$SHORT/final; mkdir -p $OUT
LOG=build/$SHORT/final_times.log; : >> $LOG
SHOTS=$($PY -c "import sys;sys.path.insert(0,'${SHORT}_short');import ${SHORT}_timing as t;print(' '.join(t.SHOTS))")
T0=$(date +%s)
for sh in $SHOTS; do
  $PY shorts_common/render.py $SHORT $sh --res 720 1280 --samples 8 --out $OUT --skip-existing 2>&1 | grep --line-buffered -E '^BUILD|^TOTAL|Error|Trace' | tee -a $LOG
done
T1=$(date +%s); echo "RENDER_TOTAL $((T1-T0)) s" | tee -a $LOG
$PY shorts_common/post_common.py $SHORT $OUT outputs/${SHORT}_short_1080x1920.mp4 --upscale 1080 1920 2>&1 | tail -1
T2=$(date +%s); echo "POST_TOTAL $((T2-T1)) s" | tee -a $LOG
echo FINAL_DONE
