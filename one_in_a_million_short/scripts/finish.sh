#!/bin/bash
# frames (720x1280, one_in_a_million_short/frames) -> 1080x1920 + glow + red X -> subtitles -> mix -> mp4 at 1.1x
set -e
cd "$(dirname "$0")/../.."
LAST=494; T=${T:-/tmp/om_post}; rm -rf "${T:?}"; mkdir -p $T
D=one_in_a_million_short
[ -d $D/glow ] || (cd $D/scripts && GLOW=../glow /root/bvenv/bin/python om_render.py -- 1 494 x > /dev/null 2>&1)
[ -f $D/outputs/xpos.json ] || (mkdir -p $D/outputs && cd $D/scripts && XPOS=../outputs/xpos.json /root/bvenv/bin/python om_render.py -- 1 494 x > /dev/null 2>&1)
python3 $D/scripts/compose.py $D/frames $D/glow $D/outputs/xpos.json $T/comp $LAST
python3 $D/scripts/subtitles.py $T/comp $T/sub $LAST
/root/bvenv/bin/python $D/audio/make_audio.py $D/audio/om_mix.wav
mkdir -p $D/outputs
SPEED=1.1 LUFS=-8 FLAGS=lanczos GRADE="eq=contrast=1.07:saturation=1.13" bash seagull_short/scripts/assemble.sh $T/sub ${OUT:-$D/outputs/one_in_a_million_final.mp4} 1080x1920 $LAST $D/audio/om_mix.wav
