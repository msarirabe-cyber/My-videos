#!/bin/bash
# Second machine: render frames FIRST..LAST of scene dusk at final quality and pack them as a near-lossless video.
# usage: ./helper_render.sh 1422 1725
set -e
cd "$(dirname "$0")"; FIRST=$1; LAST=$2
[ -d ../work/ph ] || { mkdir -p ../work && tar -xf ../render_deps.tar -C ../work; }
PY=/home/user/bl/bin/python
[ -x $PY ] || { python3.11 -m venv /home/user/bl && $PY -m pip install -q bpy==4.2.0 numpy pillow; }
OUT=../work/final; mkdir -p $OUT
$PY run.py dusk render $FIRST $LAST 720 1280 24 $OUT
