#!/usr/bin/env bash
# Stage 4: final render at 720x1280 (Cycles, 8 samples + denoise), post (whips, captions, pop-ups, sound),
# upscale to 1080x1920. Logs per-shot render times to build/final_times.log.
set -e
cd "$(dirname "$0")"
PY=${PY:-/opt/bpyenv/bin/python}
OUT=../build/final
mkdir -p $OUT
: >> ../build/final_times.log
T0=$(date +%s)
for sh in s1 s2 s3 s4 s5a s5b s6 s7 s8 s9; do
  $PY render.py $sh --res 720 1280 --samples 8 --out $OUT --skip-existing 2>&1 | grep --line-buffered -E 'BUILD|TOTAL|Error|Trace' | tee -a ../build/final_times.log
done
T1=$(date +%s)
echo "RENDER_TOTAL $((T1-T0)) s" | tee -a ../build/final_times.log
$PY post.py $OUT ../outputs/chaim_weiss_short_1080x1920.mp4 --upscale 1080 1920 2>&1 | tail -2
T2=$(date +%s)
echo "POST_TOTAL $((T2-T1)) s" | tee -a ../build/final_times.log
