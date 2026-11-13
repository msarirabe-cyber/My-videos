#!/bin/bash
S=/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad; cd $S; source work/reeser_envvars.sh
L=reeser/final/logs/times.txt
for spec in "$@"; do set -- $spec
  echo "START FOOT $1 $(date +%s)" >> $L
  ONLY=$(cat reeser/foot/$4) bpyenv/bin/python work/reeser_shots.py $1 reeser/final/$1 $2 $3 8 720 1280 > reeser/final/logs/foot_$1_$4.log 2>&1
  echo "END FOOT $1 $4 $(date +%s)" >> $L
done
