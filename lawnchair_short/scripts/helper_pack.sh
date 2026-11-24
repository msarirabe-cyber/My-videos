#!/bin/bash
# Pack rendered frames FIRST..LAST losslessly into lawnchair_short/parts/part_<start>.mkv, 120 frames per file (<90 MB each)
set -e
cd "$(dirname "$0")"; FIRST=$1; LAST=$2; mkdir -p ../parts
for ((s=FIRST; s<=LAST; s+=120)); do n=$(( LAST-s+1 < 120 ? LAST-s+1 : 120 ))
  ffmpeg -loglevel error -y -framerate 30 -start_number $s -i ../work/final/f%04d.png -frames:v $n -c:v libx264rgb -qp 0 -preset veryslow ../parts/part_$(printf %04d $s).mkv
done
ls -la ../parts
