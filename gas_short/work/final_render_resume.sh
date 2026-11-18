#!/bin/bash
# resume after container restart: first run covered frames 1-673 (18:03-22:09 = 14760 s)
cd /home/user/My-videos/gas_short
START=$(date +%s)
RES=720x1280 SELECTIVE_BLUR=1 python3 work/rframes.py work/film.blend 1-816 work/frames_final 1 10 skip > work/final_render_resume.log 2>&1
MID=$(date +%s)
RES=720x1280 SELECTIVE_BLUR=1 CAMERA=CAM_J2 python3 work/rframes.py work/film.blend 639-663 work/frames_final_j2 1 10 skip > work/final_render_j2.log 2>&1
END=$(date +%s)
echo "MAIN_SECONDS=$((14760 + MID-START)) J2_SECONDS=$((END-MID)) (main split over two runs: 14760 s for 1-673, $((MID-START)) s for 674-816)" > work/final_render_times.txt
