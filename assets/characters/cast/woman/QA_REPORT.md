# QA REPORT - cast/woman

Character: adult woman ~30, 1.66 m, MakeHuman/MPFB2 (CC0). Scans per UPDATES 2026-11-29 (MANDATORY AUTOMATED SCANS) and CAST_TASK.md; independent reviews by a fresh agent that did not build her (below).

## 1. Automated scans - mocap library + idles (every frame of every saved action)

Actions: 82 (80 library clips + 2 idles), frames checked: 17674 (x2: once in the build pipeline, once more by `verify_library.py` on the SAVED files).

| scan | what | actions passing (pipeline) | actions passing (re-check of saved files) |
|---|---|---|---|
| 1 jitter / shaking | every watched bone, 2 mm / 2 deg (head, neck, spine, shoulders, hands), 4 deg limbs, zig-zag on >= 4 frames | 74 / 82 | 74 / 82 |
| 4 joint limits | every limited joint incl. wrists + fingers vs CLAUDE 10.2 (2 deg tol.) | 82 / 82 | 82 / 82 |
| 4b knees / elbows bending backwards | mocap.check on the final pose | 82 / 82 | 82 / 82 |
| 5 body self-intersection | capsules (mocap.check) | 81 / 82 | 81 / 82 |
| 5b props (chair / ladder) | skinned mesh vs fitted props, > 2 cm | 81 / 82 | (chairs rebuilt from stored boxes; ladders skipped) |
| 7 feet: floor | skinned mesh below the floor > 1 cm | 77 / 82 | 77 / 82 |
| 7 feet: sliding | shoe vertex on the floor >= 4 frames travels < 1 cm | 74 / 82 | 74 / 82 |
| 7 feet: hovering | still supporting foot 1-6 cm above the floor >= 4 frames (added after review 2) | 12 / 82 | KNOWN ISSUE - see README (library hover 1-2 cm; idles grounded) |

**All scans pass (hover excluded): 67 of 82 actions (pipeline), 67 of 82 (independent re-check).** The 15 clips that still fail are marked BROKEN in README.md with the reason:

- `woman__look_around`: right foot pivots on the spot while she turns round - a shoe point travels 4.4 cm on the floor (a pivot, but over the 1 cm slide rule); use a different turn or re-plant per shot
- `woman__pay_handover`: right foot shuffles 13 cm along the floor during the weight shift (the actor drags the foot); use frames before/after the shuffle
- `woman__phone_answer`: left foot creeps 1.02 cm (rule < 1 cm) - visually fine, marked for honesty
- `woman__run_short`: 0.9 s single stride: the left arm has a 4-frame vibration where the stride loops (too short to smooth without changing the swing); use 'run'
- `woman__drag_heavy`: left forearm vibrates for 4 frames (36 deg/frame^2) during the hard pull at ~3.9 s of the take
- `woman__get_up_from_chair`: feet slide 25-38 cm back under the knees while standing up, toes/shins dip into the fitted seat front and 9.8 cm into the floor on 15 frames - re-retarget a section and fit the chair per shot
- `woman__sit_down_get_up`: 4 frames of left-leg vibration at the moment she lands on the seat; the independent re-check also finds the thigh 2+ cm into the re-built seat on 8 frames (seat orientation re-derived) - mocap_test.mp4 uses this clip with its own fitted chair and passes
- `woman__shrug`: left foot has a tiny 4-frame zig-zag (5 mm) - invisible at normal size, marked for honesty
- `woman__high_five`: left foot slides 15 cm (fast step into the high five), shoe 2.4 cm into the floor on 3 frames
- `woman__get_up_from_floor_2`: shoe 1.2 cm below the floor on 2 frames while pushing up from the ground
- `woman__walk_frustrated_2`: both forearms/hands flip for 4 frames (source marker glitch inside the 12 s section; the last 10 frames were also cropped) - use 'walk_frustrated' or re-retarget another section
- `woman__sit_on_stool`: high-stool clip: right hand 5 cm into the thigh on 5 frames, right foot slides 7 cm, shoe 6 cm into the floor on 2 frames (no stool rung fitted)
- `woman__walk_excited`: left arm 4-frame vibration (5 deg/frame^2) and the shoe 1.1 cm below the floor on 1 frame
- `woman__idle_stand`: feet SLIDE on the floor: left shoe travels 15.73 cm over the 10 s (CMU 111_28 source drift; hidden by the old 1.5 cm hover). Grounded (0 hovering frames), 0 floor / jitter / joint / self failures. Use 2-3 s sections for holds, or lock the feet per shot
- `woman__idle_sit`: feet SLIDE on the floor: 10.97 cm (left) / 6.96 cm (right) over the 8 s (source drift of the seated CMU take). Grounded, on the seat, 0 other failures. Use 2-3 s sections

## 2. Heights (UPDATES scan 2)

Soles to the top of the hair, rest pose, per outfit (rig moved per outfit so every pair of shoes stands on the floor):

```
outfit casual 1.664 skin-top 1.656 sole 0.0  (m)
outfit work 1.651 skin-top 1.643 sole 0.0  (m)
outfit jacket 1.671 skin-top 1.663 sole -0.0  (m)
```

## 3. mocap_test.mp4 scans (wave -> sit down on the chair -> stand up -> walk away, smile + blinks)

```
{
 "jitter_bad": 0,
 "props": {},
 "floor": 0,
 "self": {},
 "joints": {},
 "limits": {},
 "slide_cm": {
  "Left": 0.0,
  "Right": 3.25
 },
 "prop_frames": {}
}
```

## 4. Independent reviews

### Review round 1 (fresh agent, stills only) - verdict: FAIL
The reviewer was given CLAUDE.md, UPDATES.md, CAST_TASK.md and the stills (turnaround, outfits, expressions, hands, single stills). Findings (abridged, all items kept):
1. **Hair** looked like a plastic helmet from back/side: smooth planks, one centre plank with a different wood-like texture, a dark lump at the nape, crown ridge, dark see-through card ends, a stray card behind the neck. (serious)
2. **Sneakers** had 3-4 diagonal side stripes = brand look-alike. (blocker)
3. **Mouth**: talk AA / O / shock barely opened, a lopsided slit with a dark corner; shock read as "confused". (serious)
4. **Handshake** was not palm-to-palm (one hand pinching from above). (serious)
5. **Relaxed hand** read as a claw; fist without a visible thumb; pointing with ring finger half open. (serious/medium)
6. **Work outfit** (men's shirt) made her broad and boxy; **jacket** bulky with dark gaps at the armpits and a streak on the left sleeve. (serious)
7. **Jeans**: flat grey diamond patches at the shins. (medium)
8. **Idle pose**: head rolled 8-10 deg and chin up; fingertips sinking into the jeans pockets. (medium)
9. **Skin** very pale with glossy neck/chest; orange-red lid rims; very heavy lashes. (medium)
10. Above / below views missing.

**Fixes made after round 1**
1. Hair: new shader - one even brown with fine vertical strands in rest-pose space (no texture planks, nothing swims), soft highlights; card alpha kept.
2. Sneakers: stripes and green accents removed from the texture (morphological fill, `recolor_woman.py`).
3. Mouth: talk AA / O / shock / big smile opened further (jaw 0.6 units, rounded funnel + pucker for O, wider eyes + higher brows for shock), still <= ~2 cm.
4. Handshake: re-staged from the CMU handshake at full reach, palm to palm, both hands auto-gripped, side view on a bright background.
5. Relaxed hand: gentle curl (pinky most, thumb beside the index); fist built with the auto-grip around a 1.5 cm core; pointing: ring + pinky fully curled, thumb on the middle finger.
6. Work shirt / trousers and jacket fitted to her body (`slim_clothes.py`: looseness pulled in toward the skin, 0.8 cm / 1.6 cm ease).
7. Jeans: the atlas background / text corner that showed as grey patches filled with denim.
8. Idle: new standing idle from CMU 111_28 (arms relaxed at the sides, no hands in pockets); head pitch AND roll levelled (`libtools.level_head`).
9. Skin: no clear-coat, lower specular, rougher; lashes lighter (60 % alpha, brown tint).
10. Turnaround now includes views from above and below.

### Review round 2 (same fresh reviewer, re-rendered stills) - verdict: FAIL
Fixed per the reviewer: sneaker stripes, nape lump, hands in pockets, head roll in the face stills, glossy skin / heavy lashes, missing above/below views; mostly fixed: work shirt fit; partly: mouth (AA and shock now open properly), relaxed hand, pointing, jacket (slimmer, sleeve streak gone).
Still open after round 2: **feet floating 1-3 cm above the floor in the new idle (blocker)**, backward lean in the side view, dark grey "molar" block at the mouth corner, talk-O a slit, lopsided big smile, plank/wood-grain hair, grey shin patches on the jeans, grey-blue patch on the work trousers, dark gaps at the jacket armpits, handshake still not palm-to-palm, fist without a visible thumb, stray set geometry in hand stills, chin up in the below view.

**Fixes made after round 2**
- Floating feet: new floating scan (`libtools.float_frames2`: a still, supporting foot 1-6 cm up for >= 4 frames). Both idles are grounded per frame (`libtools.ground`): 0 floating frames, 0 floor penetrations.
  The library clips keep a small hover (see QA section 1 - a grounding pass exposed toe-scuffs on walks/runs and was reverted; per-shot grounding helper documented).
- Backward lean: `libtools.lean_fix` pitches the lowest spine bone so the neck is over the feet (80 % of the lean removed); head pitch + roll levelled.
- Mouth: teeth brightened to a natural off-white (the dark block was the teeth in shade at the corner); talk-O is now a rounded, pursed O (lips-kiss unit + funnel + pucker); big smile is a broad closed-lip smile (no uneven teeth showing).
- Hair: strands now come from rest-pose noise only (no texture shading at all), softer sheen - no plank / wood-grain look.
- Jeans: the bleached wash compressed (soft contrast curve) so no light shin patches; work trousers: brown/grey hem + shoe-side atlas pieces now trouser colour.
- Hands: relaxed hand camera lower (no set edge), handshake filmed from the front against the backdrop.
- A "disappointed" face preset added (requested by the turkey_short session).

### Review round 3 (same fresh reviewer: sheets, all stills, mocap_test.mp4, README, QA report) - verdict: FAIL (usable for limited shots)
Fixed in round 3: big smile (symmetric), dark molar colour (now off-white), work-trousers patch.
Still open per the reviewer: feet hovering in the idle stills, backward lean, teeth only at one mouth corner, talk-O still wide, plank/wood hair from behind, grey shin patches, jacket armpit gaps, handshake = clasp, fist without thumb, relaxed hand too straight, set geometry in hand stills, chin up in the below view; mocap_test: the CMU "wave hello" reads as a hand to the forehead, arms swing wide when sitting/standing, hands on the thighs while walking away, she walks out of the light, right foot slides 3.25 cm. The reviewer also asked for an honest headline (hover counted) and for the idle drift to be called a slide with numbers.

**Fixes after round 3 (final round in this session)**
- Root cause of the "hovering" stills found: the shoes' subdivision surface lifted the soles 1-2 cm in renders (the scans measure the base mesh). Shoes now render without subdivision -> soles touch their shadows. Turnaround + outfit stills re-rendered.
- Root cause of the "shin holes": the MakeHuman sneakers/boots carry long white socks that poked through the slim trousers. Socks cut at 12 cm (`trim_hair.trim_above`).
- Stills use the most upright idle frame (neck over the feet).
- README now starts with a STATUS block: what she can / cannot be used for, the hover counted honestly, the idle slides with numbers.
- `hand_4_cup.jpg` name fixed.

**Not fixed (documented, need a future session):** card hair (needs a real strand/card hair asset or groom), teeth placement, a vertical palm-to-palm handshake, fist thumb, the wave in mocap_test (use CMU 'wave' 143_25 instead of 'wave_hello'), jacket armpits, library foot hover (per-shot grounding + swing-foot lift), idle foot slides.

