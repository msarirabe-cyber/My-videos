# jump_short - QA report

## Pass 2026-12-11 (owner requests: atoms, weight labels, seesaw zooms)
- Atoms: now the owner's uploaded "atom" model (rosaliarenda, CC BY 4.0) - nucleus, 3 rings, electrons orbiting; grid thinned 7x7x2 -> 5x5x2. Credit in CREDITS.md.
- Weight labels (owner-approved exception to the no-text rule): "500 BILLION KG" pops on "500", "6 TRILLION TRILLION KG" pops as the Earth lands
  ("weighs"). Drawn by scripts/labels.py from the projected plank ends (outputs/label_anchors.json), so they follow the tilting plank; a label hides
  when its end is off screen and fades out in the dissolve. Never over the subtitles.
- Seesaw camera: wide -> push into the people end as the pile builds -> slide-hold on "500 billion kilos" -> pull out to the whole seesaw (Earth falls
  into view on "Earth") -> push into the Earth end as it lands -> slide-hold -> pull out to the whole seesaw until the dissolve. Eased glides, no cuts.
- Frame check: every re-rendered frame (110-339) on contact sheets (outputs/contact_new, with labels). Found + fixed: the small Earth was visible
  parked above the plank in frames 156-179 -> now parked out of view until it drops; those frames re-rendered.
- Scan re-run (scripts/scan_j.py): 406 frames, 0 flagged; mocap.check self-intersection 0, joint limits 0 (same known jump-air / 3-4 cm push-off slide as above).
- Not done: no new independent-review session for this pass (only the seesaw/atoms section changed).
- Render times: atoms 110-163 = 25 min here (54 frames); seesaw 164-339 = ~40 min on 4 helper sessions in parallel (~1.1 min/frame);
  fix 156-179 = 21 min; final encode + labels + subtitles + upscale = 3.5 min.

## Scripted every-frame scan (scripts/scan_j.py -> outputs/scan_j.json)
- 406 frames scanned with the final script: **0 frames flagged**.
- Covered: man vs man overlap (evaluated bodies, every street frame), camera never inside a mesh (street + space),
  pile people resting on the plank before the fling, small Earth resting on the plank after it lands.
- mocap.check, every man: self-intersection 0, joint limits 0.

## Not fixed / known (plainly)
- **Feet off the floor during the jump** (hero 32 frames, crowd 25 frames each): intended - they are in the air.
- **Foot slide 3-4 cm** on the push-off / landing of the CMU jump clip. The landing happens after the cut to space,
  and the push-off is seen from 10 m up (overhead shot), so it is not readable on screen.
- **The jump is higher than a real jump**: +0.75 m added on top of the mocap jump (owner asked for "a clearer, higher jump").
  It plays in slow motion, so it reads as a big jump, not a float.

## Changes in this pass (owner requests)
- Face rig built for Cool Man (jaw, lips, smile, frown, brows, squint) - gritted face before the jump, mouth open in the air, smile on "So yeah".
- Opening redone in the Zack D style: wide lens tight on the face -> crane up to an overhead view of the crowd (yellow glow on "everyone")
  -> dive to the ground as they jump -> slow-motion rise with the hero -> camera rises over everyone into space -> Earth.
- Glow outline now drawn from filled body silhouettes (no holes / spots on the body).
- Zack D look: punchier contrast (+7%) and colour (+13% saturation) applied to every frame in the final encode.
- Sound: whooshes for the crane and the dive, many soft push-off thumps, a deep slow-motion rumble; no landing thud.

## Contact sheets
- Every frame checked at 360x640 on contact sheets (30 per sheet). Found and fixed: a cut-like jump from the face to the
  overhead shot (frames 6-7) and the camera passing through the hero at frames 50-53 - both re-rendered.

## Final
- outputs/jump_final_clean.mp4: 1080x1920, 15.4 s (1.1x speed), loudness -9.4 LUFS, subtitles + SUBSCRIBE/LIKE pop-ups, Zack D grade.
- Render times: frames rendered at 540x960 in parallel on helper sessions (about 15-25 min per batch; seesaw frames ~2.3 min each);
  final encode + subtitles + upscale 3 min.
