# Render times — final

| Stage | Settings | Time |
|---|---|---|
| Checkpoint 2 preview | 180 frames, 540x960 | 2,006 s (33 min) |
| Final render, part 1 | frames 1–466, 720x1280, Cycles 8 spp | 7,830 s |
| Final render, part 2 | frames 467–828 | 7,481 s |
| Final render, part 3 | frames 829–1015 | 3,797 s |
| **Final render total** | 1,015 frames | **19,108 s (5 h 18 min), ~18.8 s/frame** |
| Upscale + captions + audio + encode | 1080x1920, x264 crf 16 | ~31 min (≈1.7 s/frame compositing) |

The render was interrupted twice by container restarts and resumed from the last saved frame each time (no frames re-rendered).
Output: `million_short_1080x1920.mp4` — 33.83 s, 1080x1920, 30 fps, H.264 + AAC.

## Audio revision
Voice-over compressed (4:1) and raised about 8 dB relative to the music and ambience. A small-room reverb was added (early reflections plus a 0.45 s darkened tail, about 22% wet), and a clean limiter replaced the old soft-clip. Loudness went from −17.0 to −12.0 LUFS, with a true peak of −0.6 dBFS. Only the audio was remixed; the picture is unchanged.
