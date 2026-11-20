#!/bin/bash
# Medium-quality pipeline: 720x1280 Cycles 32 spp (adaptive 0.02) -> Real-ESRGAN (general-x4v3) -> 1080x1920.
# Resumable: every stage skips frames already on disk. Stage timings are appended to medium_runs.txt.
cd /home/user/My-videos/lemon_short/work
MED="RES=720x1280 SELECTIVE_BLUR=1 ADAPT=0.02"
stage() { local name=$1; shift; [ -f stage_$name.done ] && return; local S=$(date +%s); eval "$@" >> medium_render.log 2>&1
  echo "$name RUN_SECONDS=$(( $(date +%s)-S ))" >> medium_runs.txt; touch stage_$name.done; }
stage clip720  "$MED python3 rframes.py film.blend 963-1034 frames_med 1 32 skip"
stage clip1080 "SELECTIVE_BLUR=1 ADAPT=0.02 python3 rframes.py film.blend 963-1034 frames_native1080 1 32 skip"
stage clipup   "python3 esrgan_up.py frames_med frames_med_up x4v3 963-1034 0.5"
stage full720  "$MED python3 rframes.py film.blend 1-1071 frames_med 1 32 skip"
stage fullup   "python3 esrgan_up.py frames_med frames_med_up x4v3 1-1071 0.5"
stage post     "python3 post.py frames_med_up ../outputs/final_medium/lemon_short_1080x1920_esrgan.mp4 1 1071 1080"
touch medium_pipeline.done
