# Bokito video - LIGHTER final render option (720p, 16 samples) - only if Solo picks it

Same rules as RENDER_HQ.md (setup, one line of RENDER_LQ_CHUNKS.txt per helper, skip-existing,
report `done LQ <SEG> <f0>-<f1>`, D waits for the head fix), but these commands and output frames_lq/:
```
cd /home/user/My-videos; O=/mnt/project-files/bokito_video/frames_lq
A:       SAMPLES=16 /root/bvenv/bin/python bokito_video/scripts/beats/seg_A.py -- frames <f0> <f1> $O/A 67
A-xfade: SAMPLES=16 /root/bvenv/bin/python bokito_video/scripts/beats/seg_A.py -- xfade $O/A/xfade 67
B/C/D/E: RES=1280x720 SAMPLES=16 /root/bvenv/bin/python bokito_video/scripts/beats/seg_<SEG>.py -- frames <f0> <f1> $O/<SEG>
```
Main thread upscales to 1920x1080 in assembly (lanczos).
