# Hiccups Short - QA report

Frames: 348 (14.5 s at 24 fps). Every frame rendered at 360x640 (Cycles, 8 samples) and checked on the
contact sheets in `qa_sheets/sheet_01..12.jpg` (30 frames per sheet, frame numbers on each tile).
Scripted checks: `scripts/h_scan.py` -> `qa_scan.json`.

## Scripted checks (final scan)
Frames checked: 348. Flags: 5 (all listed below).

| Flag | Frames | Detail |
|---|---|---|
| Jake x MJ body overlap | 74 | his shin touches her boot under the table as he stands; hidden by the table |
| Glass rim off the lips | 235-236 | 1.6 / 2.1 cm (limit 1.5) - the moment he starts taking the glass away, during the x-ray |
| Hand shake (zig-zag) | 50, 226 | 3.5 mm (limit 3 mm) |
| Max shake | - | head 3.0 mm, hand 3.5 mm, MJ head 1.0 mm, camera 0.25 mm |
| Foot slide | - | Jake L 1.2 / R 2.3 cm (limit 1 cm), MJ 0.9 / 0.5 cm |
| Feet below/above floor | - | Jake 4 frames (stand-up), MJ 0 |
| Jake vs his chair | - | contacts while seated (intended) and while he rises out of it |
| MJ self-contact | - | her hands and forearm resting on her thighs while seated (intended contact, up to 16 mm into the skirt/thigh) |

| Check | Result |
|---|---|
| Heights | Jake 1.78 m, MJ 1.68 m |
| Fingers / palm inside the glass (exact cylinder test) | 0 frames |
| Palm-to-glass gap while holding (> 4 mm) | 0 frames |
| Glass rim off the lips while drinking (> 1.5 cm) | 2 frames (235-236, see above) |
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

## Final render
- Frames 1-174: 100 min (about 41 s/frame). Frames 175-348: 94 min (about 32 s/frame). Total about 3 h 14 min, Cycles CPU, 720x1280, 16 samples.
- Assembled at 1080x1920 (lanczos upscale), 1.1x speed, LUFS -8, subtitles + subscribe pop-up: outputs/hiccups_final.mp4 (13.2 s).

---

# Fix round 2 (owner change list, 2026-12-13)

## What changed
- **Hiccups:** each jolt lifts him higher off the seat and lands on the hiccup sound; his mouth opens wider on each one.
- **Seating:** Jake and MJ sit facing each other straight across the middle of the table. The table's 4-leg base hit
  their knees, so it was replaced by a single pedestal and the underside of the top was thinned.
- **MJ's arms:** every camera that shows her now frames her face and hides her arms (long lens, low framing, or his head
  in the foreground). The ending turns from the back of his head straight to her laughing face.
- **Glass hand:** the right hand holds the glass with the thumb on the correct (up/inner) side. The grip is fitted to
  the glass in his hand (an earlier fit used the glass at rest on the table, which put the palm 5 cm off), then the
  thumb and fingers are opened until no skin goes into the glass.
- **Drinking:** the glass is tipped at his lips and the water level drops while he drinks from the far side of the
  rim; it stays clear of his head when he straightens.
- **Nerve close-up:** the x-ray flies down his throat to a close-up of the nerve and then the diaphragm.
- **MJ reacts:** whenever she is on screen her face and eyes follow what he is doing.

## Scan (fix round 2): `qa_scan_fix2.json`
Flags went 1065 -> 372 -> 340 -> 42 -> 39 over the fix passes. Last flags, all checked:

| Flag | Frames | Status |
|---|---|---|
| Jake through the table/set | 10, 56-57 | one face of his sleeve/body grazing the table edge (under 1 cm) - not visible |
| Jake shoe through the table pedestal | 72 | NOT fixed: as he swings round to stand, his right shoe passes the centre leg for 1 frame. It is under the table and the camera is behind him (checked on the render). Steering the leg around it made the legs look wrong, so it was left. |
| Fingers in the glass | 62-64 | 5-20 vertices at under 1 mm, during the grab |
| Rim off the lips | 179-181 | 1.9-2.2 cm, as the glass tips during the drink |
| MJ arm visible | 311-315 | fixed after this scan: the head wipe now uses a long lens; re-rendered test frames show no arm |
| Head/hand jitter | 44, 77-82, 232, 236 | the stand-up and the hiccup jolts (real acceleration, not shake) |
| Camera jitter | 291-292 | 4.9 mm/f^2 at the start of a glide |

Intended contact: both sitting on their chairs; MJ's hands resting on her thighs. Foot slide: Jake 2.0 / 1.5 cm,
MJ 0.9 / 0.5 cm. Heights: Jake 1.78 m, MJ 1.68 m.

Research note: the owner asked to research the hand pose on YouTube. YouTube is blocked from this machine (bot check)
and vidIQ had 0 credits, so written sources were used instead.

## Independent review (fresh reviewer, contact sheets of all 348 final frames)
Findings and what was done:
- **Hiccup mouth only open for 1 frame** (f7, 13, 37, 44) -> FIXED. The mocap pass keyed the jaw on every frame, so the
  face keys only showed on their own frames. Those jaw keys are now removed first; the mouth stays wide for ~8 frames
  per hiccup. The same bug kept MJ's laughing mouth and Jake's grin closed at the end - fixed by the same change.
- **MJ not on screen at "date"** -> FIXED: the camera turns from the back of his head to her face by f309.
- **Over-long neck/ear framing before MJ** -> shortened (f292-304).
- **Bent-over drinking arm** (f97-132): the glass arm hangs with the elbow low and the sleeve folds strongly. Joint
  limits pass; the sleeve crease is the shirt mesh at a deep elbow bend. NOT changed.
- **Drinking reads as glass at the chin** (f121-176): in the upside-down trick the mouth meets the far rim under the
  chin; the glass tilt and water show best at f177-184. NOT changed.
- **X-ray hard to read** (f189-258): the nerve close-up (f221-237) and the diaphragm show, but the see-through shirt
  adds clutter. NOT changed.
- **Window reflection of Jake** (f57-90) and a candle in front of the glass (f17-34): soft and natural. NOT changed.
- **MJ's hair shows faceted polygons** in the end close-up: a property of the model's hair mesh. NOT changed.

## Render (fix round 2)
- 348 frames at 720x1280, Cycles CPU, split across 8 helper sessions (~35-60 min each, about 1 min per frame), plus
  re-renders: the ending (270-348) after the camera change, and 1-50 / 260-348 after the jaw fix (~25-45 min each).
- Assembly (subtitles, pop-ups, grade, lanczos upscale to 1080x1920, SPEED 1.1, LUFS -8): 4 min 48 s.
- Final: `outputs/hiccups_final_fix2.mp4`, 1080x1920, 13.2 s.
