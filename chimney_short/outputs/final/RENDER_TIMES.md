# Render times - Criminal Santa (chimney_short)

| Stage | Settings | Time |
|---|---|---|
| Checkpoint 2 preview | 180 frames, 540x960, 16 spp | 3,455 s (58 min) |
| Frame-by-frame check renders | 1,327 frames x 2 passes, 360x640, 8 spp | ~2 h + ~1.5 h |
| **Final render** | 1,327 frames, 720x1280, Cycles 8 spp | **25,269 s (7 h 1 min), ~19 s/frame** |
| Upscale + captions + IDIOT pop-up + sound + encode | 1080x1920, x264 crf 16 | 898 s (15 min) |

Outputs:
- `chimney_short_1080x1920.mp4` - 44.2 s, 1080x1920, 30 fps, voice + sound effects (no music), -17.4 LUFS.
- `chimney_voice_only.mp4` - same picture with the voice only.
- `chimney_sfx.wav` - sound effects alone, same timeline.
- `chimney_short_1080x1920.wav` - the full mix.

## Fix: officer's foot going through Jesse (shots 18-20)
Officers moved so no body overlaps Jesse in any frame; a second officer beside him tosses the Santa hat on.
Re-render of frames 1122-1267 (146 frames, 720x1280): 3,182 s (53 min). Re-compose + encode: ~15 min.
