# Crush video - QA report

Final: `outputs/crush_final.mp4`, 1080x1920, 479 story frames + 13 held end frames (24 fps source, played at 1.2x, 17.1 s). Voice ends 0.65 s before the end.

## Geometry scan (every frame)
`scripts/scan_c.py` ran on all 479 frames: **0 flagged**. It tests man vs woman, man/woman vs table, bench backrest, and floor (BVH face overlap). The table tree is rebuilt per frame (a first run reused a stale table and missed finger contact in the shaking shots; fixed, table pushed 6 cm further in shots 2-4, keyed on the hard cuts).

Scope, stated plainly: it does NOT test a hand against the same person's body, the puff/sparkles/hearts, or the thin overlays. Those were checked by eye only.

## Frame review
All 16 contact sheets (360x640, 30 per sheet) were looked at. Fixed from the review: green puff covering his face in shot 7 (frames 288-312).

## Known weaknesses (not fixed)
- Shots 5-6 (see-through man, frames ~193-262): heavy dither speckle on his body and face.
- Shot 3 and the start of 4: the SLIMEY FILMS logo covers most of his face (owner asked for a pop-in).
- Shot 4: the fart puff appears beside the bench corner rather than clearly from his seat.
- Shot 10: the thumbs-up reads as a raised open palm (the mitten hand has no finger bones).
- Nothing private is visible in any frame (long clothing, seated, no nude geometry).
- No independent reviewer was used; the review was done by the same session.
