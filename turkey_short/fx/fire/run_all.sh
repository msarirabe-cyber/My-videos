#!/bin/bash
# full test pipeline: bake + 720x1280 stills + 360x640 mp4 for every effect
cd "$(dirname "$0")"
PY=~/bpyenv/bin/python
$PY test_fire.py fireball --stills 24,30,45 --anim --samples 32 --force 2>&1 | grep -E "fx_fire\]|still |anim |rror"
$PY test_fire.py burner --stills 30 --anim --samples 32 2>&1 | grep -E "still |anim |rror"
$PY test_fire.py garage --stills 80,110 --anim --samples 32 --force 2>&1 | grep -E "fx_fire\]|still |anim |rror"
$PY test_fire.py plume --stills 140 --anim --samples 32 --force 2>&1 | grep -E "fx_fire\]|still |anim |rror"
echo ALLDONE
