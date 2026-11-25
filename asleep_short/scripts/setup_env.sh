#!/bin/bash
# one-time: Blender as a Python module + libs (download.blender.org is blocked; pip works)
set -e
if [ ! -x ~/bvenv/bin/python ]; then python3.11 -m venv ~/bvenv; fi
~/bvenv/bin/pip install -q bpy==4.2.0 numpy scipy pillow
~/bvenv/bin/python -c "import bpy; print('bpy', bpy.app.version_string)"
