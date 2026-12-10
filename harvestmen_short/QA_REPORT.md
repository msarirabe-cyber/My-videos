# Harvestmen short - QA report

Final: `outputs/harvestmen_final.mp4`, 1080x1920, 336 frames (24 fps source played at 1.2x = 11.7 s). Voice ends at 10.9 s, 0.73 s before the end.
Look: PS1 pass (270x480 EEVEE render, 15-bit colour + 4x4 Bayer dither, nearest-neighbour upscale), heavy PS1 voice at 1.2x, style C subtitles, Slimey Films logo pop-in (half size, top), subscribe 3.0 s / like 6.2 s / bell 9.4 s.

## Geometry scan (every frame) - `scripts/scan_h.py`, results `outputs/scan_h.json`
| scan | frames checked | failures |
|---|---|---|
| leg through a body (other animal's body; own body for shin/knee/tip) | 336 | 0 |
| anything below the floor (> 2 mm) | 336 | 0 (lowest point +0.2 mm) |
| leg-on-leg overlap outside the grip/grab windows | 336 | 0 |
Self-test: the scan does detect overlaps (it finds all 8 thigh roots inside their own body, which is the intended joint). Leg-on-leg contact inside the grip/grab windows is intended (his legs on hers, her legs clamping his).
Not scanned: the thigh root inside its own body (that is the joint), the pop star-burst, overlays.

## Frame review
All 12 contact sheets (`outputs/contact/`, 360x640, 30 per sheet) were looked at. Fixed after the review: camera framings stuck inside the leg cages (wider lenses, cameras outside the leg span), the logo covering both characters (now half size at the top), the grab shot (now a low macro against the sky), the ending (now low, leg in front, him behind).

## Reference comparison (`outputs/compare_reference_final.txt`)
Full video: 2 out of range (fast-move sharpness low, subject slightly high in frame). First 4 s: 4 out of range - sideways speed too high and the fast move too long: that is the owner's requested fast first second.

## Not fixed / plainly
- The harvestmen are code-built, not the owner's Sketchfab model (it could not be downloaded here).
- Frames 3-4: one of her legs sweeps right across the lens during the fast pull-back (reads as a foreground wipe).
- With 8 long legs each, wide shots are busy; the grab reads best in the macro (frames ~205-265) and is still small on a phone.
- The dropped leg is small in the ending.
- No independent review session was run (deadline); this review was done by the same session.
- Owner's voice does not include the hook question or the "Consent, but make it brutal" line, so neither is in the video.
