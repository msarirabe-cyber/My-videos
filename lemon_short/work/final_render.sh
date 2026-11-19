#!/bin/bash
# final 720x1280 render (fast settings: 10 samples + denoise, motion blur only on fast camera moves); resumable (skips finished frames)
cd /home/user/My-videos/lemon_short/work
S=$(date +%s)
RES=720x1280 SELECTIVE_BLUR=1 python3 rframes.py film.blend 1-1071 frames_final 1 10 skip >> final_render.log 2>&1
E=$(date +%s)
echo "RUN_SECONDS=$((E-S)) FRAMES_DONE=$(ls frames_final | wc -l)" >> final_render_runs.txt
[ "$(ls frames_final | wc -l)" -ge 1071 ] && touch final_render.done
