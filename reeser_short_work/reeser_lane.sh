#!/bin/bash
# usage: reeser_lane.sh OUTROOT SPP W H "SCENE FIRST LAST" ...
S=/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad; cd $S; source work/reeser_envvars.sh
ROOT=$1; SPP=$2; W=$3; H=$4; shift 4; mkdir -p $ROOT/logs
for spec in "$@"; do
  set -- $spec
  echo "START $1 $2-$3 $(date +%s)" >> $ROOT/logs/times.txt
  bpyenv/bin/python work/reeser_shots.py $1 $ROOT/$1 $2 $3 $SPP $W $H > $ROOT/logs/$1_$2.log 2>&1
  echo "END $1 $2-$3 $(date +%s) $(ls $ROOT/$1 | wc -l)" >> $ROOT/logs/times.txt
done
