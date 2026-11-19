#!/bin/bash
# Step 5: full render at 720x1280 (resumable: existing frames are skipped), then post + upscale + encode
cd /home/user/franz_work
for s in A B CD EF GH I JK; do
  t0=$(date +%s); /home/user/bvenv/bin/python shot_$s.py -- final > log_final_$s.txt 2>&1
  echo "$s exit $? $(( ($(date +%s)-t0)/60 )) min $(grep -h AVG_FRAME log_final_$s.txt | tr '\n' ' ')"
done
ls full/final/frames | wc -l
