#!/bin/bash
# edit frames as they land: compose (upscale, glow, red X) + subtitles, until all LAST are done
cd "$(dirname "$0")/.."
T=/tmp/om_post; mkdir -p $T/comp $T/sub; LAST=494
while true; do
  INCR=1 python3 scripts/compose.py frames glow outputs/xpos.json $T/comp $LAST > /dev/null
  INCR=1 python3 scripts/subtitles.py $T/comp $T/sub $LAST > /dev/null
  n=$(ls $T/sub | wc -l); echo "$(date +%T) edited $n"
  [ "$n" -ge $LAST ] && break
  sleep 30
done
