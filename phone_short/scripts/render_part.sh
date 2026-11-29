#!/usr/bin/env bash
# Helper-session render: renders frames S..E of phone_short at 720x1280 and encodes them to
# phone_short/parts/part_S_E.mp4 (video only, 30 fps, crf 14).
#   bash phone_short/scripts/render_part.sh S E
set -euo pipefail
S=$1; E=$2
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
if [ ! -x /opt/bvenv/bin/python ]; then
  python3.11 -m venv /opt/bvenv && /opt/bvenv/bin/pip install -q bpy==4.2.0 numpy
fi
bash "$REPO/phone_short/scripts/fetch_ph.sh"
OUT=/tmp/phone_frames_${S}_${E}; mkdir -p "$OUT"
cd "$REPO/phone_short/scripts"
# bpy can crash on exit or mid-run: loop until every frame exists
for try in 1 2 3 4 5 6; do
  FRAMES="$OUT" SKIP_EXISTING=1 /opt/bvenv/bin/python scene.py --render "$S" "$E" 720 1280 12 > /tmp/render_${S}.log 2>&1 || true
  n=$(ls "$OUT" | wc -l); [ "$n" -ge $((E - S + 1)) ] && break
done
mkdir -p "$REPO/phone_short/parts"
ffmpeg -y -v error -framerate 30 -start_number "$S" -i "$OUT/%04d.png" -frames:v $((E - S + 1)) \
  -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p "$REPO/phone_short/parts/part_$(printf %04d $S)_$(printf %04d $E).mp4"
echo "done $S-$E"
