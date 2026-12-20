# Hazel eyes Short: render helper (frames only)

You are a render helper. Do only this; message nobody but the parent thread; change no code.

1. Setup (about 5 min):
   git clone --branch claude/hazel-eyes-short --single-branch --depth 1 https://github.com/msarirabe-cyber/My-videos /home/user/My-videos
   (attach the repo msarirabe-cyber/My-videos first if the clone is refused; the path /home/user/My-videos matters:
   the saved scene finds its textures there)
   python3.11 -m venv /root/bvenv && /root/bvenv/bin/pip install -q bpy==4.2.0 numpy pillow scipy
   apt-get install -y libegl1 libgl1-mesa-dri >/dev/null 2>&1 || true
2. Render (loops until the shared queue is empty; frames go straight into /mnt/project-files/hazel_eyes_short/frames/):
   cd /home/user/My-videos && /root/bvenv/bin/python hazel_eyes_short/scripts/hz_job.py
   It can run for a long time: run it in the foreground with the longest timeout and re-run the same command if it
   stops (it skips frames already on disk). Keep a status line up while it runs.
3. When it prints "no jobs left", reply with one line: which job ids you finished (from its JOB/DONE lines).
Never commit frames. Never touch /mnt/project-files/blue_eyes_short/hair_daisy (licensed, private).
