# QA_REPORT - cast/friend_man

## 1. Automated scans (UPDATES 2026-11-29 "MANDATORY AUTOMATED SCANS"), every frame of every library action
Run by `scripts/qa_lib.py` on the **evaluated** rig (Limit Rotation constraints on) of `friend_man_mocap_library.blend`;
raw numbers in `qa/qa_*.json`, per-action table in README.md.

| scan | frames checked | failures in the 78 OK actions | notes |
|---|---|---|---|
| 1 Shaking / jitter (all 20 major bones: position 2 mm, rotation 2 deg, back-and-forth on 3 frames + visible displacement) | 19 195 | **0** | the root cause of shaking was a precision bug in mocap.py `mat_to_quat` (patched, see README) |
| 2 Heights | rest pose | - | 1.778 m barefoot, 1.80 m to the top of the hair, 1.82 / 1.85 / 1.82 m in casual / shirt / jacket shoes |
| 3 Seats (pelvis on the seat, nothing through the seat) | 9 seated actions (chair / stool) | **0** | mocap.check props test (2 cm) on every frame; the seat is lowered by the deepest contact + 3 mm |
| 4 Joint limits (elbow <= 150, knee <= 145, wrist <= 80 from rest, knee/elbow never backwards) + Limit Rotation constraints | 19 195 | **0** | constraints never had to move a bone (max 0.00 deg) - the motion itself stays in range |
| 5 Body intersections (body-to-body capsules: arms vs torso/thighs/head, legs vs legs) | 19 195 | **0** | skin-mesh capsules; clothes are skinned to the body; arm skin under the sleeves is masked so it can not poke through |
| 6 Hands holding things | hands.png stills | - | auto-grip (every finger joint stops at contact) for cup, handle, handshake; library actions have no held props |
| 7 Feet (floor penetration > 1.5 cm, foot slide while planted <= 1 cm, sole flat while planted) | 19 195 | **0** (sit_down_get_up: 1.5 cm = a deliberate slow foot shuffle while sitting, marked OK*) | heel and ball of foot checked separately |
| Head tilt (ear to shoulder vs chest <= 10 deg) | 19 195 | **0** | levelled to <= 5 deg on every action |

**BROKEN (4 of 82, listed with reasons in README):** climb_stairs (needs real steps - shins pass within the capsule
margin; use climb_stairs_2), get_up_from_floor, get_up_from_floor_2, lay_down (deep kneel / sitting on the heels needs
150-176 deg knee flexion, beyond the 140 deg limit of CLAUDE.md 10.2).

Face checks (UPDATES 2026-11-28): lip opening measured on the mesh: rest 0 (closed), talk / O / shock <= 1.0 cm
(limit 2 cm); teeth stay behind the lips; blink closes fully (MakeHuman UpperLidClosed bone units, 4-frame blinks);
expressions are 30-60 % of the raw shape-key range; face_test.mp4 shows every transition eased.

## 2. Independent review (fresh reviewer that did not build the character)
Reviewer: a separate Claude agent given only the stills, CLAUDE.md and UPDATES.md, asked "Does this look like a real,
normal human? Any creepy face, bad hand, anything through anything?"

### Round 1 - FAIL (stills of the first build)
MUST FIX found by the reviewer -> what was done:
1. Hair read as a fur beanie / helmet with hard edges -> soft feathered hairline (cap alpha + strand density ramp),
   shorter strands toward the hairline, tapered sides and nape, patchy height and per-strand colour variation.
2. Pointing hand looked pale / like another person's arm -> it was back-lighting on the camera side; re-shot from the
   key-light side (the palm side of a dark-skinned hand is naturally lighter).
3. Fist: pale spots on the knuckles -> those are the (lighter) fingernails of the curled fingers; thumb now wraps over
   the index / middle fingers.
4. Handshake was a wrist grab -> palms placed palm-to-palm with the thumb webs together, fingers auto-gripped around
   the other hand.
5. Resting mouth pouted -> the closed-lips baseline used ARKit mouthClose (pushes the lips forward); now a little
   mouthClose + lips press + lower-lip roll.
6. Posture: chin up, uneven shoulders, palms forward -> the idle is now CMU 111_28 "Standing still" (upright, arms
   relaxed by the thighs), neck/head motion damped to 30 %, head levelled.
7. Feet floating / toes up -> planted feet now keep the sole flat on the floor (rest-pose foot orientation turned
   only about the vertical) for every floor contact in all 82 actions.
8. Forced smile -> smile now lifts the cheeks, softens the brows, less eye squint, lips slightly parted.
MINOR: sleeve emblem -> the MakeHuman logo was embossed in the tee's normal map: flattened; a skin spot poking through
the sleeve at the shoulder -> arm skin under the sleeves masked; angry vs disgusted made more distinct; look left /
right stronger; brown irises were washed out by the cornea reflection -> clear cornea.

ROUND2_PLACEHOLDER
