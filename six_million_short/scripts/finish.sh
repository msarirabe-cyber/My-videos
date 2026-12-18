#!/bin/bash
# six_million_short post: frames (540x960 Blender renders 0001.png..0405.png) -> Lanczos 1080x1920 + subtitles
# (blue_eyes look) -> voice + SFX + music mix -> mp4 at 1.1x, LUFS -8. No glow / comment card in this video.
# env: FRAMES (default /mnt/project-files/one_in_six_million_short/frames), OUT, T (scratch dir)
set -e
cd "$(dirname "$0")/../.."
LAST=405; T=${T:-/tmp/sm_post}; rm -rf "${T:?}"; mkdir -p "$T"
D=six_million_short
FRAMES=${FRAMES:-/mnt/project-files/one_in_six_million_short/frames}
[ -f $D/audio/voice.mp3 ] || cp /mnt/project-files/one_in_six_million_short/voice.mp3 $D/audio/voice.mp3
python3 $D/scripts/subtitles.py "$FRAMES" $T/sub $LAST
/root/bvenv/bin/python $D/audio/make_audio.py $T/mix.wav
OUT=${OUT:-$D/outputs/six_million_final.mp4}; mkdir -p "$(dirname "$OUT")"
SPEED=1.1 LUFS=-8 FLAGS=lanczos GRADE="eq=contrast=1.07:saturation=1.13" bash seagull_short/scripts/assemble.sh $T/sub "$OUT" 1080x1920 $LAST $T/mix.wav
