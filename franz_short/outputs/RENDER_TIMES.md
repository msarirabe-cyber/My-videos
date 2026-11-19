# Step 5: final render times
720x1280, Cycles CPU (4 cores), 12 samples + denoise, motion blur. Upscaled to 1080x1920 (Lanczos) in post.

| Scene | Frames | Wall time | Avg per frame |
|---|---|---|---|
| A | | 34 min | A 14.1 s, B1 7.8 s |
| B | | 24 min | B2 11.1 s, B3 11.1 s |
| C-D | | 32 min | C 10.4 s, D 9.4 s |
| E-F | | ~46 min (interrupted once, resumed) | E2 14.7 s, F 14.2 s |
| G-H | | 32 min | G1 12.9 s, G2 11.3 s, H 14.6 s |
| I | | 34 min | I1 13.5 s, I2 13.2 s, I3 14.2 s |
| J-K | | 51 min | J1 12.1 s, J2 15.1 s, K 11.2 s |
| Post (overlays, audio, upscale, encode) | 1221 | 11 min | |

Total: about 4 h 25 min (17:02-21:31 UTC).
Output: franz_reichelt_short.mp4, 1080x1920, 30 fps, 1221 frames, 40.7 s, H.264 + AAC, 47.9 MB, -15 LUFS integrated.
