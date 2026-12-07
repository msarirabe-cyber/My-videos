#!/bin/bash
# renders every shot into ../work/frames (PS1 pass), one process at a time
cd "$(dirname "$0")"
for s in ${SHOTS:-1 2 3 4 5 6 7}; do
  /opt/bpyenv/bin/python shots.py -- $s ps1 ../work/frames > ../work/log_render_$s.txt 2>&1
  echo "shot $s done $(date +%T) $(grep -c FRAME ../work/log_render_$s.txt) frames"
done
