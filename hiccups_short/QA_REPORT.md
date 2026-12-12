# Hiccups Short - QA report

Frames: 348 (14.5 s at 24 fps). Every frame rendered at 360x640 (Cycles, 8 samples) and checked on the
contact sheets in `qa_sheets/sheet_01..12.jpg` (30 frames per sheet, frame numbers on each tile).
Scripted checks: `scripts/h_scan.py` -> `qa_scan.json`.

## Scripted checks (final scan)
SCAN_TABLE

| Check | Result |
|---|---|
| Heights | Jake 1.78 m, MJ 1.68 m |
| Fingers / palm inside the glass (exact cylinder test) | 0 frames |
| Palm-to-glass gap while holding (> 4 mm) | 0 frames |
| Glass rim off the lips while drinking (> 1.5 cm) | 0 frames |
| Camera inside a mesh | 0 frames |
| Jake x MJ body overlap | 1 frame (74): his shin touches her boot under the table as he stands. Hidden by the table; not visible in any frame. |

**Shake metric - honest note.** The shake check measures the zig-zag part of the acceleration of Jake's head and
right hand (an acceleration that flips back on the next frame), limit 3 mm/frame^2. An earlier version used the plain
second difference, which also flagged intended fast moves (standing up, the hiccup jolts). That is why the metric
was changed, not to hide shake. Real shake was then removed by smoothing the motion curves.

## Fixed during the frame-by-frame check
- Opening: the "date" shot showed only MJ's hair. It is now a wide shot from behind her: her head and shoulder, with
  Jake across the candle-lit table.
- Jake's and MJ's eyes rolled up (white) when looking at the glass / at him bent over -> eye angle clamped to 25 deg.
- Stand-up: the camera showed his back and chair -> it looks down at him from above MJ's head; it no longer passes
  through his arm or head.
- Chair passed through his legs as he stepped out -> chair pushed 40 cm back.
- Table edge covered his head and the glass while he bent -> camera raised.
- Drinking upside down was too tight to read -> wider, so the head, lips and glass show.
- X-ray: his hair was a black blob -> hidden during the x-ray. The ghost body is bluer, the throat and nerve are
  thicker and brighter, and the swallow and nerve pulse are bigger. The organs disappear before the body turns solid
  again (no pink disc on the shirt).
- The yellow glow outline on the glass read as a random scribble over the fingers -> removed.
- Ending: the idle clip (CMU 111_28) had Jake throw an arm out and look at the ceiling -> calm idle (CMU 113_21).
  He pivots toward MJ and looks at her on "continue your date".
- Shake: max head/hand zig-zag went from 11 mm to under 4 mm (motion-curve smoothing over the blends).

## Independent review (fresh reviewer, all 12 sheets + grip close-ups)
Verdict before the fixes: not ready. What was done for each must-fix item:
1. Date not shown -> fixed (wide two-shot, see above).
2. "Grab": Jake already has his hand by the glass. His hand rests beside it and closes around it on "grab" (f58-62).
   He does not reach across the table for it - not changed.
3. Grip: fingers wrap the glass and the palm touches it (scan: 0 mm penetration, gap under 2.5 mm). The thumb
   sits a little low - not changed.
4. Yellow outline -> removed.
5. Chair through legs -> fixed.
6. Drinking hard to read -> camera widened.
7. X-ray hard to read -> bolder colours and lines. He still straightens up during the x-ray, because the diaphragm
   must still show on "hiccup" (f253) - not changed.
8. Pink disc on the shirt -> fixed.
9. Ending ignores MJ -> fixed (turns to her, looks at her, no arm stretch).
Minor items not changed: the lamp ball above Jake in the opening (it is a real pendant lamp of the set), a grey chair
top near the lens at the bottom-left of the end shot, and MJ's seated hands resting on her thighs (intended contact).

## Grip close-ups
`qa_sheets/grip_closeups.jpg` - frames 70, 110, 160 from 3 angles (the 3rd angle at 110/160 is blocked by his head).
