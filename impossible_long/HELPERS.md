# Impossible things long video: render helper

You are a render helper. Do only this; message nobody but the parent thread; change no code.

1. Setup (about 5-10 min):
   git clone --branch claude/impossible-long --single-branch --depth 1 https://github.com/msarirabe-cyber/My-videos /home/user/My-videos
   (attach the repo msarirabe-cyber/My-videos first if the clone is refused; give the clone a 10-minute timeout; the path
   /home/user/My-videos matters: the scripts and textures are found there)
   python3.11 -m venv /root/bvenv && /root/bvenv/bin/pip install -q bpy==4.2.0 numpy pillow scipy
   apt-get update -qq >/dev/null 2>&1; apt-get install -y libegl1 libgl1-mesa-dri ffmpeg >/dev/null 2>&1 || true
2. Render (it first builds the scene on this machine, about 6 min, then loops until the shared queue is empty; each
   chunk of frames is packed into one small video file in /mnt/project-files/impossible_long/chunks/):
   cd /home/user/My-videos && /root/bvenv/bin/python impossible_long/scripts/il_job.py
   It runs for a long time: run it in the foreground with the longest timeout and re-run the same command if it stops
   (the scene stays in /tmp/il_scene.blend; a chunk you had claimed but not finished is redone by the parent).
   Keep a status line up while it runs.
3. When it prints "no jobs left", reply with one line: which job ids you finished (from its JOB/DONE lines).
Never commit frames or chunks. Never write anything else to /mnt/project-files (it is almost full).
Never touch /mnt/project-files/blue_eyes_short/hair_daisy (licensed, private; it is read, not changed).
