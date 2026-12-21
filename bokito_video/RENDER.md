# Bokito video - render helpers (final frames)

You render ONE chunk of frames of Solo's Bokito video and hand them in. Nothing else.

## Setup (~10 min)
1. `git clone --depth 1 -b claude/bokito-video https://github.com/msarirabe-cyber/my-videos /home/user/My-videos`
2. `python3.11 -m venv /root/bvenv && /root/bvenv/bin/pip install -q bpy==4.2.0 numpy pillow`;
   `apt-get install -y libegl1 libgles2 libgl1`.

## Your chunk
The coordinator gives you a line like `seg=C f0=1240 f1=1369`. Render it with
`cd /home/user/My-videos && RES=1920x1080 SAMPLES=32 /root/bvenv/bin/python bokito_video/scripts/beats/seg_<seg>.py -- frames <f0> <f1> /mnt/project-files/bokito_video/frames/<seg>/`
For `seg=E2` (the ending) run `seg_E.py -- frames_end <f0> <f1> /mnt/project-files/bokito_video/frames/E2/`.
(frame numbers are video frames, 1 + round(t*30); the script skips frames that already exist, so a restart continues).
(Final quality, Solo's ask: native 1920x1080, 32 samples with adaptive sampling + denoise; about 3-5 min a frame.)
Check 3 of your frames by eye (first, middle, last): not black, nothing missing, the same look as the stills.

## Hand-in
Frames are written straight into the shared folder (`/mnt/project-files/bokito_video/frames/<seg>/NNNNN.png`).
Report to the coordinator: "done <seg> <f0>-<f1>", the seconds per frame, and anything that looked wrong.
If you run short of time, report how far you got: the next helper continues from the first missing frame.
