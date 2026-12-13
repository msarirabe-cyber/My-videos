#!/bin/bash
# frames (720x1280, panther_short/frames) -> 1080x1920 + glow -> subtitles -> subscribe/like pop-ups -> mix -> mp4 at 1.1x
set -e
cd "$(dirname "$0")/../.."
LAST=488; T=${T:-/tmp/pt_post}; rm -rf "${T:?}"; mkdir -p $T
python3 panther_short/scripts/compose.py panther_short/frames panther_short/glow $T/comp $LAST
[ -f panther_short/outputs/eyes.json ] || (cd panther_short/scripts && EYES=../outputs/eyes.json /root/bvenv/bin/python pt_render.py -- 250 300 x > /dev/null 2>&1)
python3 panther_short/scripts/eyeline.py panther_short/outputs/eyes.json $T/comp
LOOK=clean python3 panther_short/scripts/subtitles.py $T/comp $T/sub $LAST
SPEED=1.1 python3 panther_short/scripts/subscribe_clean.py $T/sub $T/subs $LAST > /dev/null
python3 panther_short/audio/make_audio.py panther_short/audio/pt_mix.wav
mkdir -p panther_short/outputs
SPEED=1.1 LUFS=-8 FLAGS=lanczos GRADE="eq=contrast=1.07:saturation=1.13" bash seagull_short/scripts/assemble.sh $T/subs ${OUT:-panther_short/outputs/panther_final.mp4} 1080x1920 $LAST panther_short/audio/pt_mix.wav
