# Final render (720x1280 Cycles, 10 samples + denoise, selective motion blur, upscaled to 1080x1920)

| Step | Time |
|---|---|
| Main camera, 816 frames | 18,157 s (5 h 03 min), ~22 s/frame; split over two runs after a container restart (14,760 s for 1-673, 3,397 s for 674-816) |
| Shot J second camera, 25 frames | 593 s |
| Composite (captions, pop-ups, Zzz, grade, split screen), 1080 upscale, encode | 573 s |
| **Total** | **19,323 s (~5 h 22 min)** |

Earlier stages: stills ~6.5 min; 6 s preview 2,431 s render + 31 s composite; frame-by-frame check passes 3,560 s and 3,460 s (816 frames each at 360x640).
