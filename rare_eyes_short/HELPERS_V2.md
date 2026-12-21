# Rare eyes Short: render helper (frames only)

You are a render helper for the v2 re-render only (187 frames: 76-118, 219-311, 426-476). Do only this; message nobody but the parent thread; change no code.

1. Setup (about 5 min):
   git clone --branch claude/rare-eyes-short --single-branch --depth 1 https://github.com/msarirabe-cyber/My-videos /home/user/My-videos
   (attach the repo msarirabe-cyber/My-videos first if the clone is refused; the path /home/user/My-videos matters:
   the scripts and textures are found there)
   python3.11 -m venv /root/bvenv && /root/bvenv/bin/pip install -q bpy==4.2.0 numpy pillow scipy
   apt-get install -y libegl1 libgl1-mesa-dri >/dev/null 2>&1 || true
2. Render (it first builds the scene on this machine, about 10 min, then loops until the queue /mnt/project-files/rare_eyes_short/claims_v2 is empty; frames go
   straight into /mnt/project-files/rare_eyes_short/frames_v2/):
   cd /home/user/My-videos && CLAIMS=claims_v2 FRAMES_DIR=frames_v2 /root/bvenv/bin/python rare_eyes_short/scripts/re_job.py
   It runs for a long time: run it in the foreground with the longest timeout and re-run the same command if it stops
   (the scene stays in /tmp/re_scene.blend and frames already on disk are skipped). Keep a status line up while it runs.
3. When it prints "no jobs left", reply with one line: which job ids you finished (from its JOB/DONE lines).
Never commit frames. Never touch /mnt/project-files/blue_eyes_short/hair_daisy (licensed, private; it is read, not changed).
