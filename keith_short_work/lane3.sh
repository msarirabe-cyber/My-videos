#!/bin/bash
S=/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad; cd $S
export KEITH_ASSETS=$S/keith/x/keith_short KEITH_WORK=$S/keith/work SOLDIER_ASSETS=$S/soldier/x/soldier_short MARINE_BLEND=$S/marine/out/marine_rigged_fingers.blend SOLDIER_WORK=$S/work
while pgrep -f "keith_shots.py B " > /dev/null; do sleep 60; done
for spec in "G 901 990" "D 590 657"; do
  set -- $spec
  echo "START $1(lane3 $2-$3) $(date +%s)" >> keith/final_logs/times.txt
  bpyenv/bin/python work/keith_shots.py $1 keith/final/$1 $2 $3 8 720 1280 > keith/final_logs/${1}_lane3.log 2>&1
  echo "END $1(lane3 $2-$3) $(date +%s)" >> keith/final_logs/times.txt
done
