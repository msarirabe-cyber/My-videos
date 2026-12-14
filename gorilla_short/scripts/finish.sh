#!/bin/bash
# frames (432x768 renders) -> 1080x1920 + glow on "gorilla" -> subtitles -> mix -> mp4 at 1.1x
# usage: LAST=372 OUT=... bash gorilla_short/scripts/finish.sh   (LAST=158 for the 6 s preview)
set -e
cd "$(dirname "$0")/../.."
LAST=${LAST:-372}; FR=${FR:-/home/user/frames_gor}; GL=${GL:-/home/user/glow_gor}; T=${T:-/tmp/g_post}; rm -rf "${T:?}"; mkdir -p $T
python3 gorilla_short/scripts/compose.py $FR $GL $T/comp $LAST
(cd gorilla_short/scripts && LOOK=clean python3 subtitles.py $T/comp $T/sub $LAST > /dev/null)
[ -f gorilla_short/audio/gor_mix.wav ] || /home/claude/venv/bin/python gorilla_short/audio/make_audio.py gorilla_short/audio/gor_mix.wav
mkdir -p gorilla_short/outputs
SPEED=1.1 LUFS=-8 FLAGS=lanczos GRADE="${GRADE:-eq=contrast=1.07:saturation=1.13:gamma=1.18}" bash seagull_short/scripts/assemble.sh $T/sub ${OUT:-gorilla_short/outputs/gorilla_final.mp4} 1080x1920 $LAST gorilla_short/audio/gor_mix.wav
