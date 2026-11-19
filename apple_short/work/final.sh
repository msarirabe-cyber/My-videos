#!/usr/bin/env bash
# Final render (user: 540x960 instead of 720x1280), motion blur on, then post + upscale to 1080x1920.
cd "$(dirname "$0")/.."
V=${VERSION:-noppl}; PY=/opt/bpyenv/bin/python
OUT=build/$V/final; LOG=build/$V/final_times.log; : > $LOG
T0=$(date +%s)
for sh in A1 A2 A3 B1 B2 B3 C1 C2 D1 D2; do
  VERSION=$V $PY work/render.py $sh $OUT/$sh --res 540 960 --spp 10 2>&1 | grep --line-buffered -E '^BUILD|^TOTAL|Error|Trace' | tee -a $LOG
done
T1=$(date +%s); echo "RENDER_TOTAL $((T1-T0)) s" | tee -a $LOG
$PY work/post.py $OUT outputs/apple_short_noppl_1080x1920.mp4 --upscale 1080 1920 2>&1 | tail -1 | tee -a $LOG
T2=$(date +%s); echo "POST_TOTAL $((T2-T1)) s" | tee -a $LOG
echo FINAL_DONE | tee -a $LOG
