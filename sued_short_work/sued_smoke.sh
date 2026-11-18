#!/bin/bash
S=/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad; cd $S; source work/sued_envvars.sh
for sc in "$@"; do
  read n a b <<<"$(grep "^$sc " work/sued_ranges.sh)"
  m=$(( (a+b)/2 )); q1=$(( a + (b-a)/4 )); q3=$(( a + 3*(b-a)/4 ))
  mkdir -p sued/smk/$n; rm -f sued/smk/$n/*.jpg
  ONLY=$((a+3)),$q1,$m,$q3,$((b-3)) bpyenv/bin/python work/sued_shots.py $n sued/smk/$n $a $b 6 360 640 > sued/smk/$n.log 2>&1
  echo "$n $(ls sued/smk/$n/*.jpg 2>/dev/null | wc -l) $(grep -c Traceback sued/smk/$n.log)"
done
