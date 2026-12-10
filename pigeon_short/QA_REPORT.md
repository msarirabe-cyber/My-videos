# Pigeon short - QA report (2026-12-10)

Finals: outputs/pigeon_final_clean.mp4 (owner 2026-12-10: a touch slower = 1.1x, 15.7 s, voice ends 0.8 s before the end; smooth SUBSCRIBE and LIKE pop-ups at 3.0 / 6.6 s, no bell (owner); louder: -9.3 LUFS (was -12.4), compressor + limiter, true peak -0.3 dB) and outputs/pigeon_final_ps1.mp4 (older 1.2x cut, no pop-ups; owner: not PS1 for now).
Rendering: full-quality EEVEE, clean at 540x960 with DOF and PS1 at 270x480. It was split over this session plus 8 helper sessions, about 25 min of wall time.

## Scripted every-frame scan (scripts/scan_p.py, outputs/scan_p.json)
Frames checked: 414. Flagged: 0.
- pigeon on the rug: no float/sink
- pigeon never inside any set mesh
- neck/head turns within limits
- camera never inside geometry
- ball and prints on the grass

## Contact sheets
outputs/contact_clean.jpg and contact_ps1.jpg (every 2nd frame) were looked through. No floating, no clipping, no random colours, and no text except subtitles (the TV's small brand-name text is removed).

## Reference comparison (style/compare_reference.py, clean final)
Out of range: 5 for the full video and 5 for the first 4 s.
- still frames: 9% (ref max 2.8%)
- "hard cuts": these are the 8-frame dissolves into and out of the TV, plus the slideshow blinks
- zoom p90: slightly high
- subject x: 0.48 / 0.47, at the edge

## NOT fixed (deadline)
- Rendered at 540x960 and upscaled, not 720x1280.
- Inside the TV (about 3.4-4.1 s) the bouncing ball is often out of frame, so it shows mostly grass and sky.
- The first prints pop up slightly out of view (about 4.1-4.3 s).
- Slideshow POV (about 11.5-12.8 s): the TV is small in frame, so the slideshow effect is subtle.
- The reference-table items above were not tuned.
