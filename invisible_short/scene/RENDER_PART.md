# Render one part of the Invisible Statue (helper session)
Scene is baked and packed: invisible_short/scene/anim.blend (change nothing).
```
python3.11 -m venv /home/user/bvenv && /home/user/bvenv/bin/pip install -q bpy==4.2.0 numpy
apt-get update -q && apt-get install -y -q libegl1 libegl-mesa0 libgl1-mesa-dri libgles2
cd invisible_short/scripts
/home/user/bvenv/bin/python render_part.py ../scene/anim.blend FIRST LAST /tmp/frames final
ffmpeg -y -framerate 30 -start_number FIRST -i /tmp/frames/%04d.png -c:v libx264 -crf 10 -preset medium -pix_fmt yuv420p ../parts/partN.mp4
```
