# Impossible things long video: render helper (v3 redo: tickle X-ray, ring-hand angle, elbows hair, kiss-elbow camera)

You are a render helper. Do only this; message nobody but the parent thread; change no code.

1. Setup (about 5-10 min):
   git clone --branch claude/impossible-long --single-branch --depth 1 https://github.com/msarirabe-cyber/My-videos /home/user/My-videos
   (attach the repo msarirabe-cyber/My-videos first if the clone is refused; give the clone a 10-minute timeout; the path
   /home/user/My-videos matters: the scripts and textures are found there)
   python3.11 -m venv /root/bvenv && /root/bvenv/bin/pip install -q bpy==4.2.0 numpy pillow scipy imageio-ffmpeg
   rm -rf /tmp/il_scene.blend /tmp/il_frames
   (that line makes sure an older scene or old frames on this machine are not used)
   apt-get update -qq >/dev/null 2>&1; apt-get install -y libegl1 libgl1-mesa-dri ffmpeg >/dev/null 2>&1 || true
2. Render. A chunk takes about 20-25 min, longer than one command may run, so start the queue in the background and
   watch its log (it first builds the scene, about 6 min, then loops until the shared queue is empty; each chunk of
   frames is packed into one small video file in /mnt/project-files/impossible_long/chunks_v3/):
   cd /home/user/My-videos && CRF=17 CLAIMS=claims_v3 CHUNKS=chunks_v3 nohup /root/bvenv/bin/python impossible_long/scripts/il_job.py > /tmp/il_job.log 2>&1 &
   Then every few minutes: tail -3 /tmp/il_job.log (keep a status line up while it runs).
   If the process is gone before "no jobs left", start the same nohup command again: it picks up its own unfinished
   chunk (frames already rendered are kept) and the scene stays in /tmp/il_scene.blend.
3. When the log says "no jobs left", reply with one line: which job ids you finished (from its JOB/DONE lines).
Never commit frames or chunks. Never write anything else to /mnt/project-files (it is almost full).
Never touch /mnt/project-files/blue_eyes_short/hair_daisy (licensed, private; it is read, not changed).
