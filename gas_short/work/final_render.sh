#!/bin/bash
# final 720x1280 render: main camera all frames, then the split-screen's second camera for shot J
cd /home/user/My-videos/gas_short
START=$(date +%s)
RES=720x1280 SELECTIVE_BLUR=1 python3 work/rframes.py work/film.blend 1-816 work/frames_final 1 10 skip > work/final_render.log 2>&1
MID=$(date +%s)
RES=720x1280 SELECTIVE_BLUR=1 CAMERA=CAM_J2 python3 work/rframes.py work/film.blend 639-663 work/frames_final_j2 1 10 skip > work/final_render_j2.log 2>&1
END=$(date +%s)
echo "MAIN_SECONDS=$((MID-START)) J2_SECONDS=$((END-MID))" > work/final_render_times.txt
