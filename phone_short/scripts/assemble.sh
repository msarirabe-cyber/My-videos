#!/usr/bin/env bash
# Assemble phone_short: frames (or video-only parts) -> 1080x1920 H.264 + voice/SFX mix, 51.4 s.
#   assemble.sh frames_dir out.mp4 [W H]          (PNG 0001.png ... at 30 fps; W H = output size, default 1080 1920)
#   assemble.sh --parts out.mp4 p1.mp4 p2.mp4 ...
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
AUDIO="$HERE/../audio/sfx_mix.wav"
DUR=${DUR:-51.4}
OW=${OW:-1080}; OH=${OH:-1920}
AF="loudnorm=I=-11:TP=-1.0:LRA=11"
mk_enc() { ENC=(-map 0:v:0 -map 1:a:0 -vf "scale=$OW:$OH:flags=lanczos,fps=30,tpad=stop_mode=clone:stop_duration=$DUR,format=yuv420p"
     -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -af "$AF" -c:a aac -b:a 192k -ar 48000 -t "$DUR" -movflags +faststart); }
[ -f "$AUDIO" ] || { echo "missing $AUDIO" >&2; exit 1; }
if [ "${1:-}" = "--parts" ]; then
  OUT="$2"; shift 2; mk_enc
  LIST="$(mktemp --suffix=.txt)"; trap 'rm -f "$LIST"' EXIT
  for p in "$@"; do printf "file '%s'\n" "$(realpath "$p")" >> "$LIST"; done
  ffmpeg -y -v error -stats -f concat -safe 0 -i "$LIST" -i "$AUDIO" "${ENC[@]}" "$OUT"
else
  OUT="$2"; [ $# -ge 4 ] && { OW=$3; OH=$4; }; mk_enc
  START=$(ls "$1" | grep -E '^[0-9]{4}\.png$' | sort | head -1 | cut -c1-4)
  ffmpeg -y -v error -stats -framerate 30 -start_number $((10#$START)) -i "$1/%04d.png" -ss 0 -i "$AUDIO" "${ENC[@]}" "$OUT"
fi
ffprobe -v error -show_entries format=duration:stream=width,height,codec_name -of compact "$OUT"
