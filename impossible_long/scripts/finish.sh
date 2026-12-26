#!/bin/bash
# impossible_long post: chunk videos (c_FIRST.mp4, 1280x720) -> frames -> red lines/arrows (il_overlay.py, positions
# from PTS) -> subtitles + Lanczos upscale to 1920x1080 -> voice + SFX + music -> mp4 at 1x, LUFS -8, light grade.
# env: CHUNKS (dir), PTS (il_points json), OUT, T (scratch dir), SPEED (default 1.0)
set -e
cd "$(dirname "$0")/../.."
D=impossible_long; T=${T:-/tmp/il_post}; rm -rf "${T:?}"; mkdir -p "$T/raw"
LAST=$(python3 -c "import json;W=json.load(open('$D/il_words.json'));print(int(round((W[-1][1]+1.7)*24))+1)")
CHUNKS=${CHUNKS:-/mnt/project-files/impossible_long/chunks}
for c in "$CHUNKS"/c_*.mp4; do
  a=$(basename "$c" .mp4); a=$((10#${a#c_}))
  ffmpeg -loglevel error -i "$c" -start_number $a "$T/raw/%04d.png"
done
# redone chunks replace their first versions: chunks_cam (slowed camera move), then chunks_v2 (subscribe pull-back,
# mirror close-up, X-ray hair), then chunks_v3 (tickle X-ray, ring-hand angle, elbows hair, kiss-elbow camera)
for c in "${CHUNKS_CAM:-/mnt/project-files/impossible_long/chunks_cam}"/c_*.mp4 "${CHUNKS_V2:-/mnt/project-files/impossible_long/chunks_v2}"/c_*.mp4 \
         "${CHUNKS_V3:-/mnt/project-files/impossible_long/chunks_v3}"/c_*.mp4; do
  [ -f "$c" ] || continue; a=$(basename "$c" .mp4); a=$((10#${a#c_}))
  ffmpeg -y -loglevel error -i "$c" -start_number $a "$T/raw/%04d.png"
done
n=$(ls "$T/raw" | wc -l); echo "frames $n of $LAST"; [ "$n" -ge "$LAST" ] || { echo "missing frames"; exit 1; }
/root/bvenv/bin/python $D/scripts/il_overlay.py "${PTS:-$D/il_points_v3.json}" "$T/raw" "$T/ov"
/root/bvenv/bin/python $D/scripts/il_subtitles.py "$T/ov" "$T/sub" $LAST
/root/bvenv/bin/python $D/audio/make_audio.py $T/mix.wav
OUT=${OUT:-/tmp/impossible_long_final.mp4}
SPEED=${SPEED:-1.0} LUFS=-8 FLAGS=lanczos GRADE="eq=contrast=1.07:saturation=1.13" bash seagull_short/scripts/assemble.sh $T/sub "$OUT" 1920x1080 $LAST $T/mix.wav
