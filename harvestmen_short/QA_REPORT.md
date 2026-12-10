# Harvestmen short - QA report (v2: owner's Bunny Harvestman model)

Final: `outputs/harvestmen_final.mp4`, 1080x1920, 336 frames (24 fps source played at 1.2x = 11.67 s). Voice ends at 10.93 s, 0.74 s before the end.
Preview: `outputs/harvestmen_preview_6s.mp4` (540x960, first 6 s, with sound).
Look: PS1 pass (270x480 EEVEE, 15-bit colour + dither, nearest-neighbour upscale), heavy PS1 voice at 1.2x, style C subtitles, Slimey Films logo pop-in, subscribe 3.0 s / like 6.2 s / bell 9.4 s.
Characters: both built from the owner's "Bunny Harvestman Spider" (MamickaBeeGames, CC BY 4.0) - she is the bigger orange/purple one (tinted, 1.25x), he is the green one.

## Plan v2 (clearer holding-down and pull-off)
1. Hook: her annoyed face, fast pull-back to both. 2. His grin, front legs raised. 3. SLAM: his front legs pin her two legs to the ground (macro, dust). 4. She tugs 4 times, can't get free. 5. "which is bigger": she rises tall. 6. "grab": her two front legs pinch his leg (top-down macro) and lift it. 7. Top-down: tug, tug, POP - the leg comes off, he falls back, the leg lands and twitches, she walks off free.

## Geometry scan (every frame) - `scripts/scan_h.py`, `outputs/scan_h.json`
| scan | frames | failures |
|---|---|---|
| leg through a body (either animal) | 336 | 0 |
| anything below the floor (> 2 mm) | 336 | 0 |
| any part through the set props (ferns, branch, pebble) - new | 336 | 0 |
| leg-on-leg overlap outside the pin/grab windows | 336 | 0 |
Found and fixed in this round: she walked through the dry branch at the end and legs went through fern leaves -> branch and ferns moved back.

## Frame review
All 12 contact sheets (`outputs/contact/`) of the final frames were looked at.

## Not fixed / plainly
- The upload was damaged: three left leg pieces were rebuilt by mirroring the right ones, and the eyes are googly eyes (the originals were lost). Re-upload for an exact copy.
- Frames 4-6: her leg sweeps across the lens in the fast pull-back; 37-44 and 201-202: the camera glides through legs. Left as foreground wipes.
- Frames 113-130: a fairly dull hold on the pinned legs.
- The top-down pull (241-280) reads, but is small on a phone; the ground texture is busy.
- No independent review session; reviewed by the same session.
