#!/bin/bash
# full test pipeline: bake (skipped when the VDBs exist; EXTRA=--force re-bakes)
# + 720x1280 stills + 360x640 mp4 for every effect
cd "$(dirname "$0")"
PY=~/bpyenv/bin/python
for args in "${@:-burner --stills 30 --anim}" ; do :; done
run() { $PY test_fire.py "$@" --samples 32 $EXTRA 2>&1 | grep --line-buffered -E "fx_fire\]|still |anim |rror"; }
if [ $# -gt 0 ]; then run "$@"; else
  run burner --stills 30 --anim
  run fireball --stills 24,27,35,50 --anim
  run plume --stills 120,140 --anim
  run garage --stills 80,110 --anim
fi
echo ALLDONE
