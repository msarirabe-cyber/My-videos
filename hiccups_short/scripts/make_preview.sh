#!/bin/bash
# usage: make_preview.sh FRAMES_DIR(fNNNN.png) LAST_FRAME OUT.mp4 [SIZE]  -> subtitles + subscribe/like pop-ups + grade + mix
set -e
HERE=$(cd "$(dirname "$0")" && pwd); V=$HERE/..
SRC=$1; LAST=$2; OUT=$3; SIZE=${4:-540x960}
T=/tmp/hc_post; rm -rf "${T:?}"; mkdir -p $T/named
for p in "$SRC"/f[0-9]*.png; do b=$(basename $p .png); ln -sf "$(realpath $p)" $T/named/f_${b#f}.png; done
LOOK=clean python3 "$HERE/subtitles.py" $T/named $T/sub "$LAST" > /dev/null
SPEED=${SPEED:-1.1} python3 "$HERE/subscribe_clean.py" $T/sub $T/subs "$LAST" > /dev/null
python3 "$V/audio/make_audio.py" > /dev/null
SPEED=${SPEED:-1.1} LUFS=${LUFS:--8} FLAGS=lanczos GRADE="eq=contrast=1.07:saturation=1.13" bash "$HERE/assemble.sh" $T/subs "$OUT" "$SIZE" "$LAST" "$V/audio/hiccups_mix.wav"
