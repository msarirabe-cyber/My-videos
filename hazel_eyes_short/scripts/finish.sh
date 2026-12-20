#!/bin/bash
# hazel_eyes_short post: native 1080x1920 frames (0001.png..0442.png) -> red X over the teen -> subtitles ->
# voice (placeholder until the new recording) + SFX + music -> mp4 at 1.1x, LUFS -8, light grade.
# env: FRAMES (default /mnt/project-files/hazel_eyes_short/frames), OUT, T (scratch dir)
set -e
cd "$(dirname "$0")/../.."
LAST=$(python3 -c "import json;W=json.load(open('hazel_eyes_short/hz_words.json'));print(int(round((W[-1][1]+1.6)*24))+1)"); T=${T:-/tmp/hz_post}; rm -rf "${T:?}"; mkdir -p "$T"
D=hazel_eyes_short
FRAMES=${FRAMES:-/mnt/project-files/hazel_eyes_short/frames_v2}
python3 $D/scripts/hz_compose.py "$FRAMES" $T/x $LAST
python3 $D/scripts/subtitles.py $T/x $T/sub $LAST
/root/bvenv/bin/python $D/audio/make_audio.py $T/mix.wav
OUT=${OUT:-$D/outputs/hazel_eyes_final_v2.mp4}; mkdir -p "$(dirname "$OUT")"
SPEED=1.1 LUFS=-8 FLAGS=lanczos GRADE="eq=contrast=1.07:saturation=1.13" bash seagull_short/scripts/assemble.sh $T/sub "$OUT" 1080x1920 $LAST $T/mix.wav
