# iq30 scenes 3-4 - QA REPORT (status: NOT DONE)

**Independent review (fresh session, review34/REVIEW.md): NOT READY - 2 of 15 beats pass, 5 partly, 8 fail.**
The draft `outputs/scene34_final_1080p.mp4` is NOT a final. Fix rounds continue (list at the end).

## Automated every-frame scans (pass 7, 1199 frames) - details in QA_REPORT_34_scans.md
| Scan | Failures | Note |
|---|---|---|
| Jitter | 2952 frames flagged | mostly hand/arm rotation during runs, crab walk and the run_jog clip; needs a smoothing pass on arms/hands |
| Heights | 4 | false: seated characters (driver 1.24 m, attacker on the stretcher 1.04 m) and the crouching car thief - all standing adults are 1.69-1.84 m |
| Joint limits | 0 | |
| Intersections | 6 frames, max 1.5 cm | the independent review also saw cars passing into each other in 4b and a medic inside the attacker in 10b, which the scanner (character-only) misses |
| Hand contact | 15 frames > 3 mm | the review found that NO hand truly wraps its object (flat PSX mitten hands) |
| Feet | 28 frames | |

## Reference comparison (style/compare_reference.py, full video)
OUT OF RANGE 4: sideways speed too low, fast moves too rare/short (owner asked for gentle cameras + hard cuts for this video).

## Fix list (from the independent review, priority order)
1. Hands really holding: wheel, knife, sack, stretcher rails; no rim/rail through hands; medic 2 empty straight arms (f997-1044).
2. Missing story actions: shrug (f200), bumper flying off (f347+), fuel flap + hazard blink + flinch (f720-770), lunge (f899-927), medics running, close-up of the attacker's face (f961), knife visible in the scarecrow, straw drifting.
3. Shot 7a poses: head thrown back / lolled on the shoulder, split stance; readable watch checks; evening light.
4. Intersections: car into car (4b), medic 2 inside the attacker (10b), wheels shown as balls outside the body (4a, 4b, 5).
5. Artifacts: grey slab + z-fighting in 10b, multicoloured planter by the bank, red mark on the navy man's shirt (texture seam next to the face), translucent windshield shards in shot 2.
6. Faces: confused (not shocked) in shot 2, with blinks.
7. Shot 12 bird: dropped - no bird model in assets/ (needs an upload).
