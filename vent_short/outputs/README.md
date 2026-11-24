# Stuck in the Vent - outputs
- `stuck_in_the_vent_final.mp4` - 1080x1920, 30 fps, 35.5 s, voice + SFX (no music), captions + opening "IDIOT" pop-up.
- `stuck_in_the_vent_voice_only.wav` - voice track alone (no-echo voice), 35.5 s.
- `stuck_in_the_vent_sfx_only.wav` - sound effects alone, at the level used in the mix (6 dB under the voice peaks).
- `stuck_in_the_vent_mix.wav` - voice + SFX.
- `preview_6s.mp4` - checkpoint 2 preview.

Render: Blender 4.2 Cycles (CPU, 4 cores), 720x1280, 10 samples + denoise, no motion blur, upscaled to 1080x1920 (Lanczos).
About 15-25 s per frame (1065 frames, about 6.5 h of rendering incl. scene builds); frame-by-frame check pass at 360x640 about 2 h.
