#!/bin/bash
# usage: sued_lane.sh OUTROOT SPP W H SCENE...   (frame ranges from sued_ranges.sh)
S=/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad; cd $S; source work/sued_envvars.sh
ROOT=$1; SPP=$2; W=$3; H=$4; shift 4; mkdir -p $ROOT/logs
for sc in "$@"; do
  read n a b <<<"$(grep "^$sc " work/sued_ranges.sh)"
  echo "START $n $a-$b $(date +%s)" >> $ROOT/logs/times.txt
  bpyenv/bin/python work/sued_shots.py $n $ROOT/$n $a $b $SPP $W $H > $ROOT/logs/$n.log 2>&1
  echo "END $n $a-$b $(date +%s) $(ls $ROOT/$n/*.jpg 2>/dev/null | wc -l)" >> $ROOT/logs/times.txt
done
