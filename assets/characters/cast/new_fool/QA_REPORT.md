# QA REPORT - cast/new_fool

## 1. Scripted scans (final rig `new_fool.blend` + `new_fool_mocap_library.blend`, every frame, evaluated pose)
Run by `scripts/lib_verify.py`; raw numbers in `LIBRARY_VERIFY.json`; per-clip table in `LIBRARY.md`.

| scan | clips checked | frames checked | clips with failures | failing frames |
|---|---|---|---|---|
| floor (skinned mesh below the floor > 1.5 cm) | 82 | 18,207 | 2 (lay_down, place_object) | 10 |
| props (body inside the fitted seat / steps / ladder > 2 cm) | 82 | 18,207 | 0 | 0 |
| self-intersection (capsules, then confirmed on the real mesh > 1 cm) | 82 | 18,207 | 8 | 144 |
| knees backward / elbows over-folded (mocap.check) | 82 | 18,207 | 1 (lay_down) | 8 |
| jitter (UPDATES 2026-11-29 scan 1) | 82 | 18,207 | 5 | 60 |
| CLAUDE 10.2 joint scan (elbow, knee, wrist flex + deviation) | 82 | 18,207 | 1 (lay_down) | 19 |
| feet: planted sole within +-1 cm, slide < 1 cm | 82 (76 with planted feet) | 18,207 | 18 | 147 |
| **total** | **82** | **18,207** | **25 clips not clean: 17 BROKEN (minor) + 8 BROKEN** | |

**57 of 82 actions pass every scan with 0 failures.** None of the failing clips is hidden: each is marked in `LIBRARY.md`
with the reason. Most "minor" failures are 1-3 cm of foot slide or hover on 1-5 frames while the foot pivots
(contacts re-detected from the played motion), or one jitter frame on a foot.
The 8 clips marked **BROKEN** (don't use as-is): `lay_down`, `idle` (CMU 141_20: the take flips the left foot),
`sit_on_stool`, `sit_stool_stand_up` and `climb_stairs` (hand on the thigh/leg inside the body mesh),
`get_up_from_floor_2` (thighs pressed together), `shrug` (hand presses into the thigh), `place_object` (body touches
below the floor while bending). Use `idle_stand` / `idle_still` / `idle_standing` for standing idles.

Character checks:
- Height 1.78 m sole to top of hair (The Fool 1.78 m); eyes 1.63 m; ~7.5 heads; left/right symmetric (MakeHuman).
- Rest: elbows bend 46 deg, knees 6 deg in the MakeHuman rest pose: measured hinge signs positive on both sides.
- Joint limits: `Limit Rotation` on 70+ bones (see README). Verified that they don't change the clean library motion
  (non-hinge axes widened to the observed library range; shoulder/hip Euler boxes removed after they caused a 15 deg arm jerk).
- Face controls: every control 0..1, driven by simple expressions; mouth opening at `jaw_open` = 1 is about 1.5 cm.

## 2. Independent review (fresh sub-agent sessions that did not build the character)
Given only CLAUDE.md, UPDATES.md, CAST_TASK.md, the stills, the video contact sheets and LIBRARY.md.

### Round 1 - FAIL
Must-fix found: hair read as a solid sculpted shell; irises reddish and the two eyes looked different (glare);
teeth/gum visible at the mouth corner on talk/shock, a tooth poking at the lip corner on talk_O; nail bumps on the fist
and pointing hand; handshake skin flap; jug grip wrong (index finger flat, not wrapped). Minor: smiles looked lopsided
(only 3/4 close-ups existed), "big smile" not bigger, disgust read as anger, mascara-like lashes, claw-like relaxed
hands, no front close-ups, "guard" outfit doesn't read as a uniform; likeness could be closer (nose, chin, quiff).

Fixed:
- ~118k combed strand hairs over the shell (quiff up/back at the front, back over the crown, down on the sides);
- iris tinted to a dark brown, cornea glare reduced (both eyes now read brown);
- teeth 5-7 % smaller and 1.5 mm further back; jaw/viseme openings reduced; talk_O no longer pushes the lips over the teeth;
- front close-ups of every expression (smile is symmetric from the front) + 3/4 close-ups; big_smile now shows teeth
  slightly (wider than smile); disgust has a nose wrinkle + raised upper lip; lighter lashes;
- relaxed fingers curl more (pinky most), fist curl reduced (no nail bumps);
- handle test changed to a steel door-pull on a door (bar across the palm, fingers wrapped, thumb over), handshake
  re-posed (palms 4.5 cm apart before the auto-grip).

### Round 2
(see below)
