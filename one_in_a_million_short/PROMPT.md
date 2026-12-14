# One in a million - render helper

The look is already built and committed. Reuse it exactly, change nothing.

Setup (once):
1. The repo must be at /home/user/My-videos (the scripts look there). If you cloned it elsewhere: `ln -s <clone> /home/user/My-videos`.
2. `git checkout claude/one-in-a-million-short && git pull`
3. Blender as a Python module: a Python 3.11 venv at /root/bvenv with `pip install bpy==4.2.0 numpy pillow` (see CLAUDE.md).

Render (720x1280, 16 samples, Cycles CPU + denoise):
```
cd /home/user/My-videos/one_in_a_million_short/scripts
/root/bvenv/bin/python om_render.py -- <first> <last> /mnt/project-files/one_in_a_million_short/frames 720 1280 16
```
- Frames that already exist are skipped, so two sessions can share the folder.
- The scene build takes about 10 minutes, then about 45 s a frame on 4 cores.
- One render at a time, no background tasks. Don't commit the frames; they live in /mnt/project-files.
