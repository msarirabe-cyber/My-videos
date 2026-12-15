#!/bin/bash
# swap re-rendered frames (frames_fix) into frames and re-edit just those
cd "$(dirname "$0")/.."
T=/tmp/om_post; FX=/mnt/project-files/one_in_a_million_short/frames_fix; n=0
for p in $FX/f*.png; do
  [ -e "$p" ] || continue
  [ $(( $(date +%s) - $(stat -c %Y "$p") )) -lt 8 ] && continue
  b=$(basename $p); k=${b#f}; cp -p "$p" frames/$b; rm -f $T/comp/f_$k $T/sub/f_$k; rm "$p"; n=$((n+1))
done
INCR=1 python3 scripts/compose.py frames glow outputs/xpos.json $T/comp 494 > /dev/null
INCR=1 python3 scripts/subtitles.py $T/comp $T/sub 494 > /dev/null
echo "$(date +%T) swapped $n, edited $(ls $T/sub | wc -l)"
