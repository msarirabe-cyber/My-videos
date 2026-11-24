#!/bin/bash
# Render one part of the Selfie video, exactly as built in the repo.
#   ./render_part.sh <first_frame> <last_frame> <out.mp4>
# e.g. part 2:  ./render_part.sh 412 870 ../part2.mp4
# Output: 720x1280 30 fps, captions/IDIOT/flash already on the frames, NO audio (audio is added at the join).
set -e
F0=$1; F1=$2; OUT=$(realpath -m "$3")
cd "$(dirname "$0")"
B=$(pwd)
# 1) Blender (bpy 4.2 in a Python 3.11 venv, see CLAUDE.md section 12)
if [ ! -x ~/bvenv/bin/python ]; then python3.11 -m venv ~/bvenv && ~/bvenv/bin/pip install -q bpy==4.2.0 numpy scipy pillow; fi
# 2) CC0 Poly Haven assets (not in git)
./fetch_polyhaven.sh
# 3) per-frame monitor images (not in git)
[ -f screen_room/0546.jpg ] || ~/bvenv/bin/python screens_seq.py
# 4) build the scene (deterministic) and render the frames
~/bvenv/bin/python build_video.py -- /tmp/selfie_final.blend > /tmp/selfie_build.log 2>&1 || grep -q SAVED /tmp/selfie_build.log
mkdir -p /tmp/selfie_frames
~/bvenv/bin/python render_video.py -- /tmp/selfie_final.blend /tmp/selfie_frames 720 1280 8 $F0-$F1 | grep --line-buffered FRAME
# 5) captions + IDIOT + shutter flash, then encode (video only, near lossless)
python3 -c "import post; post.overlay('/tmp/selfie_frames', '/tmp/selfie_frames_post', $F0, $F1)"
ffmpeg -y -loglevel error -framerate 30 -start_number $F0 -i /tmp/selfie_frames_post/%04d.png -frames:v $(($F1-$F0+1)) -c:v libx264 -crf 12 -preset medium -pix_fmt yuv420p "$OUT"
echo "WROTE $OUT"
