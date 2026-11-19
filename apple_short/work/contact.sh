#!/usr/bin/env bash
# Stage 4: every frame at 360x640 (fast settings) for the frame-by-frame check.
cd "$(dirname "$0")/.."
V=${VERSION:-noppl}; PY=/opt/bpyenv/bin/python
T0=$(date +%s)
for sh in A1 A2 A3 B1 B2 B3 C1 C2 D1 D2; do
  VERSION=$V FAST_CHECK=1 $PY work/render.py $sh build/$V/contact/$sh --res 360 640 --spp 4 2>&1 | grep --line-buffered -E '^BUILD|^TOTAL|Error|Trace'
done
echo "CONTACT_RENDER $(( $(date +%s)-T0 )) s"
echo CONTACT_DONE
