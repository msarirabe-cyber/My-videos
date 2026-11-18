#!/bin/bash
# usage: sued_fixlane.sh OUTROOT "SCENE A B" ...   (explicit frame sub-ranges; animation keyed over the scene's full range)
S=/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad; cd $S; source work/sued_envvars.sh
ROOT=$1; shift; mkdir -p $ROOT/logs
for job in "$@"; do
  read n a b <<<"$job"; read _ fa fb <<<"$(grep "^$n " work/sued_ranges.sh)"
  ONLY=$(seq -s, $a $b)
  echo "START $n $a-$b $(date +%s)" >> $ROOT/logs/times.txt
  ONLY=$ONLY bpyenv/bin/python work/sued_shots.py $n $ROOT/$n $fa $fb 8 720 1280 > $ROOT/logs/$n.$a.log 2>&1
  echo "END $n $a-$b $(date +%s) $(ls $ROOT/$n/*.jpg 2>/dev/null | wc -l)" >> $ROOT/logs/times.txt
done
