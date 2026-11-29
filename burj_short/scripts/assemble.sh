#!/usr/bin/env bash
# Assemble the Burj short: upscale 720x1280 -> 1080x1920 (lanczos), H.264 crf 18,
# yuv420p, mux burj_short/audio/sfx_mix.wav (AAC 192k), total 42.6 s.
# Usage:
#   assemble.sh frames_dir out.mp4                 (PNG 0001.png... at 30 fps)
#   assemble.sh --parts out.mp4 p1.mp4 p2.mp4 ...  (720x1280 30 fps video-only parts)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
AUDIO="$HERE/../audio/sfx_mix.wav"
DUR=42.6
VF="scale=1080:1920:flags=lanczos,fps=30,tpad=stop_mode=clone:stop_duration=$DUR,format=yuv420p"
ENC=(-map 0:v:0 -map 1:a:0 -vf "$VF" -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p
     -c:a aac -b:a 192k -ar 48000 -t "$DUR" -movflags +faststart)
[ -f "$AUDIO" ] || { echo "missing $AUDIO" >&2; exit 1; }

if [ "${1:-}" = "--parts" ]; then
  [ $# -ge 3 ] || { echo "usage: $0 --parts out.mp4 part1.mp4 ..." >&2; exit 1; }
  OUT="$2"; shift 2
  LIST="$(mktemp --suffix=.txt)"; trap 'rm -f "$LIST"' EXIT
  for p in "$@"; do printf "file '%s'\n" "$(realpath "$p")" >> "$LIST"; done
  ffmpeg -y -v error -stats -f concat -safe 0 -i "$LIST" -i "$AUDIO" "${ENC[@]}" "$OUT"
else
  [ $# -eq 2 ] || { echo "usage: $0 frames_dir out.mp4" >&2; exit 1; }
  ffmpeg -y -v error -stats -framerate 30 -start_number 1 -i "$1/%04d.png" -i "$AUDIO" "${ENC[@]}" "$2"
fi
ffprobe -v error -show_entries format=duration:stream=width,height,codec_name -of compact "${OUT:-$2}"
