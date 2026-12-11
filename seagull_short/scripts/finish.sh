#!/bin/bash
# collect helper renders -> compose (dissolve + 1080x1920 Lanczos) -> subtitles -> subscribe/like pop-ups -> mix -> mp4
set -e
cd "$(dirname "$0")/../.."
for b in 3 4 5 6 1 2; do git fetch -q origin claude/sg-r$b && git checkout FETCH_HEAD -- seagull_short/parts 2>/dev/null; git reset -q seagull_short/parts 2>/dev/null; true; done
[ -d /tmp/sg_local/jungle ] && cp /tmp/sg_local/jungle/*.png seagull_short/parts/jungle/
ls seagull_short/parts/beach | wc -l; ls seagull_short/parts/jungle | wc -l
T=/tmp/sg_post; rm -rf "${T:?}"; mkdir -p $T
python3 seagull_short/scripts/compose.py seagull_short/parts $T/comp
python3 seagull_short/scripts/eyeline.py seagull_short/outputs/eyes_beach.json $T/comp      # dotted eyeline on "look it dead in the eye"
LOOK=clean python3 seagull_short/scripts/subtitles.py $T/comp $T/sub 302
SPEED=1.1 python3 seagull_short/scripts/subscribe_clean.py $T/sub $T/subs 302 > /dev/null
python3 seagull_short/audio/make_audio.py seagull_short/audio/sg_mix.wav
mkdir -p seagull_short/outputs
SPEED=1.1 LUFS=-9 FLAGS=lanczos GRADE="eq=contrast=1.07:saturation=1.13" bash seagull_short/scripts/assemble.sh $T/subs seagull_short/outputs/seagull_final.mp4 1080x1920 302 seagull_short/audio/sg_mix.wav
