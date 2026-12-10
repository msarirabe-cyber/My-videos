# jump_short - QA report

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
