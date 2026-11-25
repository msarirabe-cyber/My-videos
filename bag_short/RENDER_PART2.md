# Render part 2 of the Bag Short (second session)
The look is built and committed - reuse it exactly, change nothing. Render ONLY frames 397-730
(shots 9-12, 13.2-24.3 s). No background tasks, one render at a time.

```bash
git fetch origin claude/bag-short-video-80d334 && git checkout -B claude/bag-short-video-80d334 FETCH_HEAD
apt-get install -y libegl1 libegl-mesa0 libgl1-mesa-dri libgles2      # EEVEE needs EGL
python3.11 -m venv ~/bvenv && ~/bvenv/bin/pip install bpy==4.2.0 numpy pillow unrar-cffi
cd ~ && ~/bvenv/bin/python ~/My-videos/bag_short/scripts/build_scene.py      # -> /root/bag_scene.blend ("BUILD OK")
~/bvenv/bin/python ~/My-videos/bag_short/scripts/render_part.py 397 730 ~/My-videos/bag_short/part2.mp4
cd ~/My-videos && git add bag_short/part2.mp4 && git commit -m "bag_short: part 2 render" && git push origin claude/bag-short-video-80d334
```
(adjust ~/My-videos to the repo path; ~17-20 s per frame, about 1.7 h)
