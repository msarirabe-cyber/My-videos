#!/bin/bash
# ring_finger_short post: native 1080x1920 frames (0001.png..) -> red X over the young man on "aren't" -> subtitles ->
# voice + SFX + music -> mp4 at 1.1x, LUFS -8, light grade.  env: FRAMES, OUT, T (scratch dir), XPOS
set -e
cd "$(dirname "$0")/../.."
LAST=$(python3 -c "import json;W=json.load(open('ring_finger_short/rf_words.json'));print(int(round((W[-1][1]+1.6)*24))+1)"); T=${T:-/tmp/rf_post}; rm -rf "${T:?}"; mkdir -p "$T"
D=ring_finger_short
FRAMES=${FRAMES:-/mnt/project-files/ring_finger_short/frames}
python3 $D/scripts/rf_compose.py "$FRAMES" $T/x $LAST
python3 $D/scripts/subtitles.py $T/x $T/sub $LAST
/root/bvenv/bin/python $D/audio/make_audio.py $T/mix.wav
OUT=${OUT:-$D/outputs/ring_finger_final.mp4}; mkdir -p "$(dirname "$OUT")"
SPEED=${SPEED:-1.1} LUFS=-8 FLAGS=lanczos GRADE="eq=contrast=1.07:saturation=1.13" bash seagull_short/scripts/assemble.sh $T/sub "$OUT" 1080x1920 $LAST $T/mix.wav
