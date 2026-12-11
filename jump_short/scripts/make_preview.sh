#!/bin/bash
# usage: make_preview.sh LOOK LAST_FRAME OUT.mp4 [SIZE]   (frames in outputs/frames_LOOK, subtitles burned in, mix for that look)
set -e
HERE=$(cd "$(dirname "$0")" && pwd); V=$HERE/..
LOOK=$1; LAST=$2; OUT=$3; SIZE=${4:-540x960}
mkdir -p /tmp/jump_named; for p in "$V"/outputs/frames_$LOOK/f[0-9]*.png; do b=$(basename $p .png); ln -sf "$(realpath $p)" /tmp/jump_named/f_${b#f}.png; done
python3 "$HERE/labels.py" /tmp/jump_named /tmp/jump_labeled "$LAST"        # seesaw weight labels (owner request)
LOOK=$LOOK python3 "$HERE/subtitles.py" /tmp/jump_labeled "$V/outputs/sub_$LOOK" "$LAST" > /dev/null
SPEED=${SPEED:-1.1} python3 "$HERE/$([ "$LOOK" = ps1 ] && echo subscribe.py || echo subscribe_clean.py)" "$V/outputs/sub_$LOOK" "$V/outputs/subs_$LOOK" "$LAST" > /dev/null
SPEED=${SPEED:-1.1} FLAGS=$([ "$LOOK" = ps1 ] && echo neighbor || echo lanczos) GRADE=$([ "$LOOK" = ps1 ] || echo "eq=contrast=1.07:saturation=1.13") bash "$HERE/assemble.sh" "$V/outputs/subs_$LOOK" "$OUT" "$SIZE" "$LAST" "$V/audio/jump_mix_$LOOK.wav"
