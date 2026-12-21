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

## PREVIEW (Dec 21, Solo: low-quality full preview first; NO high-quality render until Solo OKs it)
Every segment renders its Zack D frame range (TAKES.md) at preview quality into frames_preview/<seg>/:
```
FR=/mnt/project-files/bokito_video/frames_preview
RES=960x540 SAMPLES=12 /root/bvenv/bin/python bokito_video/scripts/beats/seg_<X>.py -- frames <f0> <f1> $FR/<X>
```
Ranges: A 1-441, B 442-942, C 943-1872, D 1873-2532, E 2533-3166. E in chunks (each its own helper):
E 2533-2697 (bandages + X-ray), 2698-2852, 2853-3006, 3007-3166 (main thread).
Then (main thread): `FR=$FR python3 scripts/bk_gather.py`, `python3 scripts/bk_cuts.py`, and
`FR=$FR/main HOLD_MISSING=1 OUT=/mnt/project-files/bokito_video/wip/full_preview_v1.mp4 CRF=23 bash scripts/bk_assemble.sh`.
