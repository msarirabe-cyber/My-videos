#!/bin/bash
S=/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad; cd $S; source work/sued_envvars.sh; mkdir -p sued/qc
for sc in "$@"; do
  read n a b <<<"$(grep "^$sc " work/sued_ranges.sh)"
  QC=1 QC_STEP=${QC_STEP:-2} bpyenv/bin/python work/sued_shots.py $n sued/qc $a $b 4 360 640 > sued/qc/$n.log 2>&1
  grep -E "^QC|Traceback" sued/qc/$n.log
done
