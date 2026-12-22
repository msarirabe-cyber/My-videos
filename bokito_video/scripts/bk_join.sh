#!/bin/bash
# join video-only pieces (in order) and lay the whole mix under them. usage: OUT=... MIX=... bash bk_join.sh p1.mp4 p2.mp4 ...
set -e
L=$(mktemp); for p in "$@"; do echo "file '$p'" >> "$L"; done
MIX=${MIX:-/tmp/bk_asm/mix.wav}
ffmpeg -y -v error -f concat -safe 0 -i "$L" -i "$MIX" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -ar 48000 \
  -movflags +faststart -t 105.5 "$OUT"
ffprobe -v error -show_entries format=duration -of default=nw=1 "$OUT"
ffmpeg -nostats -i "$OUT" -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak):"
