#!/bin/bash
# frames (540x960, blue_eyes_short/frames) -> 1080x1920 lanczos + glow + comment card -> subtitles -> mix -> mp4 at 1.1x
set -e
cd "$(dirname "$0")/../.."
LAST=361; T=${T:-/tmp/be_post}; rm -rf "${T:?}"; mkdir -p $T
D=blue_eyes_short
python3 $D/scripts/compose.py $D/frames $D/glow $T/comp $LAST
python3 $D/scripts/subtitles.py $T/comp $T/sub $LAST
/root/bvenv/bin/python $D/audio/make_audio.py $T/mix.wav
mkdir -p $D/outputs
SPEED=1.1 LUFS=-8 FLAGS=lanczos GRADE="eq=contrast=1.07:saturation=1.13" bash seagull_short/scripts/assemble.sh $T/sub ${OUT:-$D/outputs/blue_eyes_final.mp4} 1080x1920 $LAST $T/mix.wav
