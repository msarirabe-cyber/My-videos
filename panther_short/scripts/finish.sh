#!/bin/bash
# frames (720x1280) -> 1080x1920 + glow + eyeline -> cut "make yourself look huge" + "open your jacket" (owner) -> subtitles -> pop-ups -> mix (same cut) -> mp4 at 1.1x
set -e
cd "$(dirname "$0")/../.."
T=${T:-/tmp/pt_post}; rm -rf "${T:?}"; mkdir -p $T
python3 panther_short/scripts/compose.py panther_short/frames panther_short/glow $T/comp 488
[ -f panther_short/outputs/eyes.json ] || (cd panther_short/scripts && EYES=../outputs/eyes.json /root/bvenv/bin/python pt_render.py -- 250 310 x > /dev/null 2>&1)
python3 panther_short/scripts/eyeline.py panther_short/outputs/eyes.json $T/comp
LAST=$(python3 panther_short/scripts/cut.py $T/comp $T/cut panther_short/panther_words.json $T/words_cut.json)
WORDS=$T/words_cut.json LOOK=clean python3 panther_short/scripts/subtitles.py $T/cut $T/sub $LAST
SPEED=1.1 python3 panther_short/scripts/subscribe_clean.py $T/sub $T/subs $LAST > /dev/null
python3 panther_short/audio/make_audio.py $T/mix_full.wav
ffmpeg -y -loglevel error -i $T/mix_full.wav -filter_complex "[0]atrim=0:3.3333,asetpts=PTS-STARTPTS[a];[0]atrim=4.875:5.875,asetpts=PTS-STARTPTS[b];[0]atrim=start=6.875,asetpts=PTS-STARTPTS[c];[a][b]acrossfade=d=0.04[ab];[ab][c]acrossfade=d=0.04" panther_short/audio/pt_mix.wav
mkdir -p panther_short/outputs
SPEED=1.1 LUFS=-8 FLAGS=lanczos GRADE="eq=contrast=1.07:saturation=1.13" bash seagull_short/scripts/assemble.sh $T/subs ${OUT:-panther_short/outputs/panther_final.mp4} 1080x1920 $LAST panther_short/audio/pt_mix.wav
echo "LAST=$LAST"
