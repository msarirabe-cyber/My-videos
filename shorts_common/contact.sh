#!/usr/bin/env bash
# Stage 3: every frame at 360x640 (4 samples) for the frame-by-frame check, then contact sheets.
SHORT=$1; shift
cd "$(dirname "$0")/.."
PY=/opt/bpyenv/bin/python
export FAST_CHECK=1
SHOTS=$($PY -c "import sys;sys.path.insert(0,'${SHORT}_short');import ${SHORT}_timing as t;print(' '.join(t.SHOTS))")
for sh in ${@:-$SHOTS}; do
  $PY shorts_common/render.py $SHORT $sh --res 360 640 --samples 4 --out build/$SHORT/contact --skip-existing 2>&1 | grep --line-buffered -E '^BUILD|^TOTAL|Error|Trace'
done
echo CONTACT_DONE
