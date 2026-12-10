#!/bin/bash
# usage: make_preview.sh LOOK LAST_FRAME OUT.mp4 [SIZE]   (frames in outputs/frames_LOOK, subtitles burned in, mix for that look)
set -e
HERE=$(cd "$(dirname "$0")" && pwd); V=$HERE/..
LOOK=$1; LAST=$2; OUT=$3; SIZE=${4:-540x960}
LOOK=$LOOK python3 "$HERE/subtitles.py" "$V/outputs/frames_$LOOK" "$V/outputs/sub_$LOOK" "$LAST" > /dev/null
FLAGS=$([ "$LOOK" = ps1 ] && echo neighbor || echo lanczos) bash "$HERE/assemble.sh" "$V/outputs/sub_$LOOK" "$OUT" "$SIZE" "$LAST" "$V/audio/pigeon_mix_$LOOK.wav"
