# Bokito video - FINAL high-quality render (Solo, Dec 21: "start full render right away")

Every helper renders ONE line of RENDER_HQ_CHUNKS.txt (`SEG f0 f1`), then reports `done HQ <SEG> <f0>-<f1>`.
Frames skip if they already exist, so a replacement helper just carries on where one stopped.

## Setup (once)
```
git clone --depth 1 -b claude/bokito-video https://github.com/msarirabe-cyber/my-videos /home/user/My-videos
python3.11 -m venv /root/bvenv && /root/bvenv/bin/pip install -q bpy==4.2.0 numpy pillow
apt-get install -y libegl1 libgles2 libgl1
```
Assets the scripts read are in /mnt/project-files/bokito_video (face capture, mixamo, dream pictures, photos).

## Render (1920x1080, 32 samples + denoise; out = /mnt/project-files/bokito_video/frames_hq/<SEG>)
```
cd /home/user/My-videos; O=/mnt/project-files/bokito_video/frames_hq
A:       SAMPLES=32 /root/bvenv/bin/python bokito_video/scripts/beats/seg_A.py -- frames <f0> <f1> $O/A 100
A-xfade: SAMPLES=32 /root/bvenv/bin/python bokito_video/scripts/beats/seg_A.py -- xfade $O/A/xfade 100   (chunk line "A-xfade 0 0")
B:       RES=1920x1080 SAMPLES=32 /root/bvenv/bin/python bokito_video/scripts/beats/seg_B.py -- frames <f0> <f1> $O/B
C:       RES=1920x1080 SAMPLES=32 /root/bvenv/bin/python bokito_video/scripts/beats/seg_C.py -- frames <f0> <f1> $O/C
D:       RES=1920x1080 SAMPLES=32 /root/bvenv/bin/python bokito_video/scripts/beats/seg_D.py -- frames <f0> <f1> $O/D
E:       RES=1920x1080 SAMPLES=32 /root/bvenv/bin/python bokito_video/scripts/beats/seg_E.py -- frames <f0> <f1> $O/E
```
(C also writes its dissolve frames into $O/C/xfade on the chunk that holds each cut.)
D: only start D chunks once D's round-6b (Bokito's head visible in the charge and bite) is on the branch.
Before the last frame of your chunk: check 2-3 of your frames look right (not black, characters in frame); if the
2-hour limit is near, stop and report the last finished frame.
Main thread assembles: bk_gather.py (FR=frames_hq), bk_cuts.py, bk_assemble.sh -> bokito_final.mp4 + QA_REPORT.md.
