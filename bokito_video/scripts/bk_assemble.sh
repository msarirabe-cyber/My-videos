#!/bin/bash
# Bokito video: finished mp4 (16:9 1920x1080, 30 fps, H.264 + AAC).
#   frames (960x540, $FR/NNNNN.png, 3165 frames) -> bk_post.py (dissolves at the joins, white flash at 80.1 s,
#   lanczos upscale, grade eq contrast 1.07 / saturation 1.13, captions) -> x264
#   sound: bk_audio.py mix (voice never ducked; whole mix already at -9 LUFS, so NO loudnorm here - a loudnorm or
#   compressor over the whole mix is what pulled the voice down under the burps in the gorilla Short)
# usage:  OUT=/mnt/project-files/bokito_video/bokito_final.mp4 bash bk_assemble.sh
#         START=80 END=90 OUT=... bash bk_assemble.sh            (a piece; times in seconds)
# env:    FR, XF (dissolve frames), MIX (made if missing), REMIX=1 (make the mix again), HOLD_MISSING=1, CRF=16
set -e
S=$(cd "$(dirname "$0")" && pwd)
FR=${FR:-/mnt/project-files/bokito_video/frames}; export FR; export XF=${XF:-/tmp/bk_asm/xfade}
START=${START:-0}; END=${END:-105.5}; CRF=${CRF:-16}
OUT=${OUT:-/mnt/project-files/bokito_video/bokito_final.mp4}
MIX=${MIX:-/tmp/bk_asm/mix.wav}; mkdir -p "$(dirname "$MIX")"
if [ ! -f "$MIX" ] || [ -n "$REMIX" ]; then python3 "$S/bk_audio.py" "$MIX"; fi
read F0 F1 DUR <<< $(python3 -c "s,e=$START,$END; print(1+round(s*30), round(e*30), e-s)")
echo "frames $F0-$F1 ($DUR s) -> $OUT"
python3 "$S/bk_post.py" "$F0" "$F1" | ffmpeg -y -v error -stats \
  -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - \
  -ss "$START" -t "$DUR" -i "$MIX" -map 0:v -map 1:a \
  -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -c:v libx264 -preset slow -crf "$CRF" -profile:v high -pix_fmt yuv420p \
  -c:a aac -b:a 256k -ar 48000 -movflags +faststart -t "$DUR" "$OUT"
ffprobe -v error -show_entries format=duration -of default=nw=1 "$OUT"
ffmpeg -nostats -i "$OUT" -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak):"
