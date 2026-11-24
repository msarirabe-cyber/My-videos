#!/bin/bash
# one-time setup for rendering posted_short in a fresh cloud session
set -e
cd "$(dirname "$0")"
if [ ! -x /root/bvenv/bin/python ]; then /usr/bin/python3.11 -m venv /root/bvenv && /root/bvenv/bin/pip install -q bpy==4.2.0 pillow; fi
(apt-get install -y -q libegl1 libegl-mesa0 libgl1-mesa-dri libgles2 >/dev/null 2>&1 || (apt-get update -q >/dev/null 2>&1 && apt-get install -y -q libegl1 libegl-mesa0 libgl1-mesa-dri libgles2 >/dev/null 2>&1)) || true
[ -d ../work/ph/steel_frame_shelves_01 ] || bash ../work/fetch_polyhaven.sh
echo "setup ok"
