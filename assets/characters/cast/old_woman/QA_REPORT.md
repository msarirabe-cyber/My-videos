# QA REPORT - cast/old_woman

Status: **NOT FULLY PASSED** - body, outfits, faces, mocap library and the test scene pass; the **handshake still fails
the independent review** and two top-down grip angles are judged unconvincing. Details and what is left are below
(UPDATES 2026-11-29 rule 5: a skipped or failed item is stated, not hidden).

## 1. Automated scans (UPDATES 2026-11-29, every frame)
### Mocap library: 82 actions, 25176 frames, every frame scanned (re-scanned on the shipped files)

| scan | clips with failures | failing frames | clips clean |
|---|---|---|---|
| mocap.check (floor / props / self-intersection / knee-elbow) | 1 (lay_down) | 3 | 81 / 82 |
| jitter (> 2 mm or > 2 deg per frame^2 above 6 Hz; head, neck, spine, shoulders, arms, hands, hips) | 1 (walk_stumble) | 4 | 81 / 82 |
| joints (geometric elbow <=150, knee -5..145 about its own hinge axis, wrist 80/70, side 32) | 0 (-) | 0 | 82 / 82 |
| feet (any shoe point > 1 cm below the floor) | 0 (-) | 0 | 82 / 82 |

**80 / 82 actions pass every scan.** Foot slide after planting (mocap.check): max 0.4 cm.

### mocap_test.mp4 scene (walk -> wave + smile + blink -> sit on the Poly Haven chair)

frames 176; mocap.check: floor 0, props 0, self 0, joints 0; jitter fails 0; joint fails 0; feet: min sole 0.29 cm, sink frames 0

### Grips (hands.png / hands_grips_3angles.png)

- mug: {'hand_min_gap_mm': -2.0}
- handle: {'hand_min_gap_mm': -5.8}
- handshake: {'her_min_gap_mm': -20.7, 'his_min_gap_mm': -83.4}

### Heights (rest pose)
Body barefoot 1.582 m (spec 1.58 m); floor to top of the updo 1.63 m. The stoop lowers her standing height ~1-2 cm.

### Joint limits
`joint_limits.json`: Limit Rotation constraints (CLAUDE.md 10.2) on spine, neck, head, clavicles, elbows, wrists,
knees, ankles, every finger joint and the thumb; the same limits are baked into every library action
(`posefix.clamp_limits`) so the live constraints never pop a frame. Shoulders/hips: geometric per-frame scan only (see README).

### Known scan limits (honest)
- `lay_down`: mocap.check flags the left knee "backwards" on 3 frames (sitting on the floor while turning to lie
  down); the hinge-axis knee scan says >= -3 deg. Marked BROKEN in the README table.
- `walk_stumble`: 4 frames of hand shake in the catch reflex survive the strongest local smoothing. Marked BROKEN.
- The library actions were built with the arm-clearance for 2 cm of clothing; with the flared `suit` jacket use
  `posefix.apply_clean(..., cloth_clear=0.035)` for new motion (the stills do).
- Grip contact numbers (`hands_report.json`) come from a BVH inside-test against open, masked meshes; small negative
  values (mug -2 mm, bar -6 mm) were checked visually (no visible penetration in the front views); the handshake
  values are not meaningful (whole-body test) and the handshake failed visually.

## 2. Independent review (fresh sub-agents that did not build her; given only stills, CLAUDE.md, UPDATES.md)
Five rounds. Each round's findings were fixed and the next round was a NEW reviewer.

| round | turnaround | outfits | expressions | face test | hands | grips 3 angles |
|---|---|---|---|---|---|---|
| 1 | FAIL | FAIL | FAIL | FAIL | FAIL | - |
| 2 | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| 3 | PASS | FAIL | FAIL | PASS | FAIL | FAIL |
| 4 | PASS | PASS | PASS | PASS | FAIL | FAIL |
| 5 (hands only) | - | - | - | - | FAIL (handshake only; relaxed, fist, point, mug, bar pass) | FAIL (handshake row, mug + bar top views) |

### What the reviewers found and what was fixed
- Round 1: glasses hinge dots at the eye corners, temple arms in the air, orange patch behind the lenses, collar gap,
  hair helmet, bare-bust shading, crouched/looking-up idle pose, skin through the back of the slacks, camo-like slacks,
  weak disgust/worried/proud, smirk smile, hands (no thumb on the fist, finger into sleeve, floating grips, handshake 2 cm
  inside the other hand), only one angle per grip.
  Fixed: glasses rebuilt (narrower, hinges above the eye corners, arms along the skin to the ears, lenses as a separate
  shadowless clear object); the orange eye patch was in the CC0 skin texture - neutralised (`ow_skin_diffuse.png`);
  collar gap (mask keeps skin at the collar); bust softened (MakeHuman cupsize 0.2, firmness 0); plain wool slacks;
  every body vertex under a garment hidden per outfit; still pose chosen automatically (straight knees, feet planted,
  hands down, head forward); expressions reworked; thumb axis measured (opposes about +Z) - fist/point fixed; real palm
  frame from the finger curl axis; grips placed across the finger crease; 3 angles per grip.
- Round 2: overdone forward pitch in the still, skirt hem specks, suit bust, smile = smirk, talk = shock, look
  left/right too small, disgust unreadable, glasses arms short, hair strip in front of the ears, wrist notch at the cuff,
  outfit names wrong. Fixed: lean penalty in the still pose, hem/cuff mask edges, smile without pressed lips + big smile
  with teeth, separate talk, gaze 27 deg, disgust with upper lip, longer temple arms with ear hook, hair strip trimmed,
  outfits renamed (`sweater_skirt`, `knit_slacks`, `suit`).
- Round 3: pointing tile, teeth gaps / snarl, dark cloth under the suit hem, hands into the suit jacket, grips.
  Fixed: pointing from the CMU `point` clip with a side camera, softer big smile / disgust, whole suit recoloured
  (lining), 3.5 cm cloth clearance for the arms in the stills, grip objects moved into the palm.
- Round 4: mug upside down, handshake. Fixed the mug (axis always up); handshake re-staged (palms facing, 3 cm offset
  toward the pinky side, both thumbs relaxed - no thumb through the sleeve).
- Round 5 (open): **the handshake still reads as a wrist grab from most angles**, and the straight top-down views of the
  mug and bar grips look like a fist beside the object. Front / side views of mug and bar, relaxed, fist and pointing pass.

### Still open (to fix when a video needs it)
1. **Handshake**: fit per video against the partner's real hand (both palms touching, fingers around the outer palm
   edge). `hands.autogrip` works against a single object (mug, bar) but not reliably against a whole second character.
2. Mug / bar grips seen straight from above: the far-side finger contact is hidden - frame grips from the front/side.
3. Minor (reviewers): hair reads as a smooth updo/helmet, eyelashes slightly beaded in extreme close-ups, black sleeve
   lining ring at cuffs, small notch at the skirt hem, suit jacket flares stiffly at the hips.

## 3. Motion review
`mocap_test.mp4` (walk in, turn, wave + smile + blink, sit on a real chair): all scans 0 failures (above), seated pelvis
on the fitted chair, checked on rendered stills. `mocap_library.mp4`: 1.3 s of every action (order = README table).

## Addendum (after the review rounds)
- `mocap_library.mp4` added: 1.2 s of every one of the 82 library actions (114.8 s, 10 fps, README order).
- Holiday outfit (request from the turkey_short session): long open cardigan + ankle-length full skirt over the
  pullover. Checked in rest pose (front/back, `outfits.png`) and in motion (walk, wave_hello, sit_down_get_up):
  no pullover/skirt poke-through except a few cm of skirt at the cardigan's back hem on wide steps (documented in the
  README). This outfit was **not** seen by an independent reviewer.
- New expression `disappointed` (`expressions.png`, last tile) - not independently reviewed.
- Coordinator FYI about `mocap.mat_to_quat` precision on MPFB rigs: no action taken - this rig's actions are
  smoothed after retargeting and the jitter scan above already passes on 80/82 actions (the two failures have other causes).
