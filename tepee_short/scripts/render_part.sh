#!/usr/bin/env bash
# Helper-session render of a frame range.  usage: render_part.sh START END OUTDIR [RES_PCT] [SPP]
# Builds the scene from the repo, renders PNGs (skips existing), encodes OUTDIR.mp4 (video only).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
[ -x ~/bpyenv/bin/python ] || { python3.11 -m venv ~/bpyenv && ~/bpyenv/bin/pip install -q bpy==4.2.0 numpy scipy pillow; }
~/bpyenv/bin/python "$HERE/ph_get.py" > /dev/null
S=$1; E=$2; OUT=$3; PCT=${4:-100}; SPP=${5:-8}
cd "$HERE" && PCT=$PCT SPP=$SPP ~/bpyenv/bin/python scene.py -- --render "$S" "$E" "$OUT" || true   # bpy segfaults at exit (harmless)
n=$(ls "$OUT"/*.png | wc -l); echo "frames: $n of $((E-S+1))"
ffmpeg -y -v error -framerate 30 -start_number "$S" -i "$OUT/%04d.png" -c:v libx264 -crf 14 -pix_fmt yuv420p "$OUT.mp4"
