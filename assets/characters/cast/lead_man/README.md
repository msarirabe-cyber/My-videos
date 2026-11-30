# lead_man - regular-video idiot / main man

Reusable, face-rigged MakeHuman (MPFB2) character, a look-alike of **Cool Man** (`assets/characters/cool_man`):
young East-Asian man, short dark side-swept hair, black glasses, slim build, **1.75 m** (soles to top of hair, rest pose).
Use him for the idiot / main man in every regular (normal-narrator) video. (Russian videos use `cast/new_fool`.)

| File | What |
|---|---|
| `lead_man.blend` | the character: `LeadMan.rig` (armature) + meshes `LeadMan*`, textures packed, + the two tested idles (`lead_man__idle_stand`, `lead_man__idle_sit`, blinks keyed on the face controls) |
| `lead_man_mocap_library.blend` | every clip of `mocap/clips.csv` retargeted, cleaned and checked: actions `lead_man__<clip>` (+ `lead_man__<clip>__props` collections with the fitted chair / stool / ladder / steps) |
| `turnaround.png` | front / 3-4 / side / back, hoodie outfit, CMU idle pose |
| `outfits.png` | each outfit front / back / side (rows: hoodie, jacket, tee) |
| `expressions.png` | neutral, smile, big smile, shock / sad, angry, disgusted, blink / talk (open), mouth O, look left, look right |
| `face_test/` | the UPDATES 2026-11-28 face test: 1080x1920 close-ups (neutral, talk open, blink, smile, shock, sad) + `face_open_close_3s.mp4` |
| `hands.png` | relaxed, fist, pointing / cup grip, handle grip, handshake with the copcar Officer |
| `compare.png` | original Cool Man (left of each pair) vs lead_man: front, 3-4, side (full body + head) |
| `mocap_test.mp4` | 6 s: walk -> wave hello (smile, blink) -> sit down on a chair |
| `mocap_library.mp4` | 0.8 s (24 frames) of every library action in clips.csv order, then idle_stand, idle_sit (no on-screen text; order = table below). Fast Workbench preview render (motion review), not the final look |
| `qa/library_sheet_*.png` | reviewer contact sheets: 4 frames of every library clip, clip name + frame (QA only) |
| `QA_REPORT.md` | scans + independent review |
| `ASSETS_ROWS.md` | rows for assets/ASSETS.md (licences + credit lines) |
| `scripts/` | everything needed to rebuild (see Rebuild) |

## Use it
```python
import sys; sys.path += ["<repo>/assets/characters/cast/lead_man/scripts", "<repo>/mocap"]
# append every object whose name starts with "LeadMan" from lead_man.blend (Collection or Object append)
import lead, mocap
rig = lead.rig()                              # LeadMan.rig
lead.set_outfit(rig, "jacket")                # "hoodie" (default) | "jacket" | "tee"
# a library action:
with bpy.data.libraries.load(".../lead_man_mocap_library.blend") as (src, dst):
    dst.actions = ["lead_man__walk"]
rig.animation_data_create(); rig.animation_data.action = dst.actions[0]
# or retarget yourself (then run the same cleanup as scripts/lib_clip.py):
res = mocap.apply(rig, seq, at=(x, y), heading=h)
lead.strip_bones(rig, lead.FACE_BONES | lead.FINGER_BONES)   # mocap keys every bone - free face + fingers
lead.relax_hands(rig)
lead.key_expression(rig, "smile", frame)      # face (eased Bezier keys on the controls)
lead.key_blink(rig, frame)                    # 4-frame blink
```
Library actions start at frame 1 with the hips at x=y=0 facing -Y (heading 0). To place one elsewhere, move/rotate the
armature object (or re-run `mocap.apply` with `at`/`heading`). Actions key only the body bones (no face/finger curves),
so face controls and finger poses/grips layer on top.

## Outfits (separate swappable meshes, `lead.set_outfit`)
| outfit | meshes | look |
|---|---|---|
| `hoodie` (default) | `LeadMan.elvs_hooded_sweat_jacket1` + `LeadMan.jeans` | charcoal zip hoodie (hood down), blue jeans, dark shoes |
| `jacket` | `LeadMan.male_casualsuit05` | beige padded jacket (Cool Man's parka colour) over a dark shirt, charcoal trousers |
| `tee` | `LeadMan.male_casualsuit04` | plain heather-grey tee, blue jeans |
Shoes (`shoes03`, brown-black) and glasses (`LeadMan.glasses`, rigid on the `Head` bone) are always on.
`set_outfit` also switches the body Mask modifiers that hide the skin under the visible outfit. No logos or text
(MakeHuman logos and the tee emblem were removed from the textures).

## Face controls (custom properties on `LeadMan.rig`, 0..1, smooth)
Each control drives MakeHuman face pose units on the face bones + ARKit shape keys (body, brows, lashes, hair) with
simple driver sums (work with auto-run scripts off).

| group | controls |
|---|---|
| eyelids | `blink_L`, `blink_R`, `lids_wide` |
| brows | `brow_up_L`, `brow_up_R`, `brow_inner_up`, `brow_down_L`, `brow_down_R` |
| mouth | `smile_L`, `smile_R`, `frown`, `mouth_O`, `mouth_press`, `mouth_close`, `jaw_open`, `sneer` |
| cheeks | `cheeks_up`, `cheek_puff` |
| visemes | `vis_AA`, `vis_EE`, `vis_OO`, `vis_FV`, `vis_MBP`, `vis_CH` |
| eyes | `look_left`, `look_right`, `look_up`, `look_down` (both eyes together, 1.0 = ~19 deg) |

Presets (`lead.EXPRESSIONS`, already at the 30-60 % "subtle, human" level): neutral, smile, big_smile, shock, sad,
angry, disgusted, blink, talk, look_left, look_right, sneaky, proud. Lips rest together (a constant `mouthClose` 0.15
that the mouth openers release). Jaw at `jaw_open` 1.0 = 20 deg (presets use <= 0.4 -> mouth opening < 2 cm).

## Rig, joint limits, hands
- MPFB "default" rig, 163 bones, body bones renamed to Mixamo names (Hips, Spine, Spine1, Spine2, Neck, Head,
  Left/RightShoulder, Arm, ForeArm, Hand, UpLeg, Leg, Foot) so `mocap/mocap.py` maps it; MakeHuman twist bones
  (upperarm02, lowerarm02, upperleg02, lowerleg02) are carried by mocap.py's twin-bone fix. All bones use quaternions.
- **Limit Rotation** constraints (local space, XZY) on 65 bones from CLAUDE.md 10.2 (table in `scripts/lead.py`,
  `lead.limits_table(rig)` prints it). The MakeHuman rest pose is not neutral everywhere, so the ranges are offset by
  the measured rest angles: elbows rest 46 deg bent (local X -51..+99 = 0..145 deg flexion, max 5 deg hyper-extension),
  knees rest 3.5 deg (local X -8..+136), wrist +X = toward the palm (80 down / 70 up). Fingers curl only toward the palm
  (-12..110). The ankle allows -45 deg toes-up because the MakeHuman foot bone (ankle -> ball) also absorbs the CMU toe
  roll (there are no toe bones in the mocap) - with the 10.2 value (20) planted soles tilt off the floor.
  Every library action is pre-clamped to these ranges (`pose_util.clamp_action`, picking the right Euler branch), so
  the constraints never have to correct (measured: 0.0 deg on every clip).
- Hands: full finger bones (thumb + 4 fingers x 3 joints, plus metacarpals). Finger +X = curl toward the palm; palm =
  -X (right hand) / +X (left hand) of the hand bone. `lead.relax_hands`, `lead.hand_pose(rig, side, lead.FIST|POINT)`,
  auto-grip: `grip.autogrip(rig, "Right", [obj])` (curls each joint until it touches, <= 2.5 mm).

## Mocap library (all 80 clips + 2 idles)
Pipeline per clip (`scripts/lib_clip.py`, batch `scripts/run_lib.sh`):
1. `mocap.apply` with a Gaussian smoothing pass (sigma 1.5 frames) on the retargeted rotations BEFORE the arm fix and
   foot planting (`scripts/mocap_patch.py`, a wrapper - mocap.py is unchanged). Every mocap.py re-write of the action
   goes through `pose_util.write_action_precise` (robust matrix->quaternion; mocap.py's branchless conversion turns
   ~1e-3 non-orthogonality into ~1 deg pops on a round trip - **mocap.py patch suggested**).
2. `mocap.fix_floor`; head level (`pose_util.upright`: sideways lean removed from spine/neck/head); face, finger and
   **wrist** curves stripped. Wrists stay neutral (= MakeHuman rest, 13 deg relaxed): the CMU wrist channels are
   unreliable (they asked for 50-150 deg past the 10.2 limits in most clips) and the owner's wave rule wants a nearly
   straight wrist anyway. Hand poses / grips go on top per shot.
3. Joint-limit pre-clamp (`pose_util.clamp_action`, see above), then smoothing: a light pass (sigma 1) on everything but
   the legs, then extra passes only on the limb chains that still fail the jitter scan; re-clamp.
4. Feet: mesh-based grounding - the planted soles are measured on the real shoe mesh; the hips move vertically
   (`ground_hips`), then two-bone leg IK puts every planted sole on the floor, keeps the planted ankle in place
   (eased in/out) and lifts any sole that would dip under the floor (`plant_soles`); 2 rounds with re-clamping.
   Idles plant both feet for the whole clip.
5. Props are fitted to the FINAL motion: chair / stool (`mocap.fit_chair`, seated = hips 16 % (stool 6 %) of the
   height below the standing rest height), ladder (`mocap.fit_ladder`), steps (`scripts/fit_steps.py`); then
   `mocap.fix_hands` (hands ON the prop) and a mesh floor fix (only real penetration > 4 mm lifts the body).
6. Two variants were run for the clips that failed: A (hips to the higher planted sole + ankle lock) and B (hips to the
   lower sole, vertical-only plant); `scripts/pick_best.py` keeps the better one per clip (column "variant" in the JSON).
7. Checks: `mocap.check` (floor, props, self-intersection capsules, knees/elbows) on the final motion. Capsule
   self-intersection flags are re-tested on the real skinned skin mesh (`scripts/verify_self.py`, triangle overlap on
   every frame of the clip): all flagged clips had **0** mesh intersections, so those are shown as
   "capsule N fr, mesh 0" and not counted as failures. Plus `scripts/scans.py` on the EVALUATED pose (with the
   constraints): jitter, floor, planted-foot float, planted-foot slide, constraint clamp size.
8. Helper geometry: MakeHuman's hidden helper meshes (joint cubes at floor level) were deleted from the body and the
   hidden foot skin pulled inside the shoes (`scripts/fix_feet.py`) - otherwise every floor check lifts the body.

Scan rules (UPDATES 2026-11-29 scan 1/7, as implemented):
- **Jitter** = deviation from the local smooth path (7-frame cubic Savitzky-Golay): position > 2 mm on hips / spine /
  neck / head; rotation 2nd difference > 2 deg/frame^2 on every watched bone (hips, spine, neck, head, shoulders, arms,
  forearms, hands, thighs, shins, feet). Fast hand swings legitimately leave a 7-frame cubic by a few mm, so arms/hands
  are judged by rotation.
- **Feet**: a planted sole (mocap contact, ground level) must be 0-1 cm above the floor - the first/last 4 frames of a
  contact are the planting ease-in/out (heel landing, toe-off) and are not counted; slide = how far the planted ankle
  moves away from its planted spot during the contact (max displacement from the median position) must be <= 1 cm.
- **Floor**: no vertex of any visible mesh more than 1 cm under the floor.

**BROKEN** = the clip failed at least one strict scan. The action is still in the library (so it can be inspected or
fixed per shot) but must NOT be used as-is in a video without fixing/re-checking that problem in the shot. The common
reasons: (a) leg jitter / foot slide in clips where the CMU actor shuffles or pivots on the spot while the foot
counts as planted (argue, laugh, point, pay_handover, two_hand_work, idle_standing ...), (b) CMU leg data that needs
large joint-limit corrections (knee/foot beyond 10.2), whose re-planting leaves residual float or jitter,
(c) ladder/stair/stool clips where the fitted prop still touches the body. Scan JSONs per clip: `qa/clip_scans/`.

### Library table (30 OK, 52 BROKEN of 82)
Columns: action | source clip + section | frames | fitted prop | mocap.check failures | jitter bad frames (worst position mm / rotation deg per frame^2) | planted foot max float / slide (cm) | lowest vertex vs floor (cm) | result

| action | source | frames | prop | check | jitter | feet float / slide | floor | result |
|---|---|---|---|---|---|---|---|---|
| `lead_man__walk` | walk 0-6.5 s | 195 | - | 0 | 0 (0.0 mm / 1.98 deg) | 0.09 / 0.45 | -0.17 | OK |
| `lead_man__walk_casual` | walk_casual 0-3 s | 90 | - | 0 | 0 (0.0 mm / 1.9 deg) | 0.01 / 0.0 | -0.0 | OK |
| `lead_man__walk_basic` | walk_basic 0-3.93 s | 118 | - | 0 | 0 (0.0 mm / 1.67 deg) | 0.01 / 0.0 | -0.0 | OK |
| `lead_man__walk_happy` | walk_happy 0-4.5 s | 135 | - | 0 | 0 (1.77 mm / 0.23 deg) | 0 / 0.0 | 0.96 | OK |
| `lead_man__walk_excited` | walk_excited 0-3.53 s | 106 | - | 0 | 0 (1.93 mm / 0.3 deg) | 0 / 0.0 | -0.16 | **BROKEN**: independent review: reads as being thrown (airborne, ~45 deg tilt) - not a normal excited walk |
| `lead_man__walk_sad` | walk_sad 0-4.7 s | 141 | - | 0 (capsule 3 fr, mesh 0) | 16 (0.0 mm / 7.55 deg) | 0.07 / 0.04 | -0.18 | **BROKEN**: jitter 16 fr (RightFoot) |
| `lead_man__walk_drunk` | walk_drunk 2-14 s | 361 | - | 0 | 5 (0.0 mm / 2.54 deg) | 0.94 / 7.7 | -0.08 | **BROKEN**: jitter 5 fr (LeftFoot); foot slide 7.7 cm |
| `lead_man__walk_drunk_2` | walk_drunk_2 0-12.77 s | 383 | - | 0 | 44 (0.0 mm / 11.59 deg) | 0.68 / 0.39 | -0.05 | **BROKEN**: jitter 44 fr (LeftFoot) |
| `lead_man__walk_stumble` | walk_stumble 0-4.6 s | 138 | - | 0 | 0 (1.73 mm / 0.24 deg) | 0.11 / 0.61 | -0.06 | OK |
| `lead_man__walk_sneak` | walk_sneak 0-9.73 s | 292 | - | 0 | 0 (1.71 mm / 0.19 deg) | 0.14 / 0.03 | -0.12 | OK |
| `lead_man__walk_sneaky_2` | walk_sneaky_2 1-13 s | 361 | - | 0 | 0 (1.29 mm / 0.09 deg) | 0.23 / 0.57 | -0.15 | OK |
| `lead_man__run` | run 0-4.5 s | 135 | - | 0 (capsule 1 fr, mesh 0) | 0 (1.96 mm / 0.15 deg) | 0.08 / 1.19 | -0.2 | **BROKEN**: foot slide 1.19 cm |
| `lead_man__run_short` | run_short 0-0.83 s | 25 | - | 0 | 0 (0.0 mm / 1.87 deg) | 0 / 0.0 | 1.21 | OK |
| `lead_man__walk_to_run` | walk_to_run 0-3.73 s | 112 | - | 0 | 0 (0.0 mm / 1.95 deg) | 0.02 / 0.03 | -0.11 | OK |
| `lead_man__run_jog` | run_jog 0-1.37 s | 41 | - | 0 | 0 (0.0 mm / 1.92 deg) | 0 / 0.0 | 0.58 | OK |
| `lead_man__run_to_stop` | run_to_stop 0-1.73 s | 52 | - | 0 | 0 (1.95 mm / 0.21 deg) | 0.1 / 1.16 | -0.22 | **BROKEN**: foot slide 1.16 cm |
| `lead_man__run_start` | run_start 0-2 s | 60 | - | 0 | 0 (0.0 mm / 1.78 deg) | 0.0 / 0.46 | -0.13 | OK |
| `lead_man__sit_down_get_up` | sit_down_get_up 0-6.27 s | 188 | chair | 0 | 0 (1.62 mm / 0.25 deg) | 0.24 / 0.55 | -0.13 | OK |
| `lead_man__get_up_from_chair` | get_up_from_chair 0-6.57 s | 197 | chair | 0 (capsule 14 fr, mesh 0) | 75 (0.0 mm / 75.44 deg) | 8.19 / 18.23 | -0.05 | **BROKEN**: jitter 75 fr (LeftFoot); foot float 8.19 cm; foot slide 18.23 cm |
| `lead_man__sit_stool_stand_up` | sit_stool_stand_up 0.2-19.3 s | 573 | stool | 18 | 0 (0.0 mm / 0.99 deg) | 0.17 / 2.71 | -0.03 | **BROKEN**: mocap.check; foot slide 2.71 cm |
| `lead_man__sit_on_stool` | sit_on_stool 0-4.7 s | 141 | stool | 15 (capsule 43 fr, mesh 0) | 21 (0.0 mm / 7.67 deg) | 0.35 / 0.02 | -0.19 | **BROKEN**: mocap.check; jitter 21 fr (RightUpLeg) |
| `lead_man__climb_ladder` | climb_ladder 0-4.6 s | 138 | ladder | 0 | 11 (0.0 mm / 4.33 deg) | 1.03 / 0.3 | -0.02 | **BROKEN**: jitter 11 fr (RightLeg); foot float 1.03 cm |
| `lead_man__climb_ladder_2` | climb_ladder_2 0.2-12.5 s | 369 | ladder | 29 | 0 (0.0 mm / 1.99 deg) | 0.14 / 1.98 | -0.25 | **BROKEN**: mocap.check; foot slide 1.98 cm |
| `lead_man__climb_stairs` | climb_stairs 0-5.27 s | 158 | steps | 135 (capsule 28 fr, mesh 0) | 2 (0.0 mm / 2.37 deg) | 0.02 / 0.23 | -0.0 | **BROKEN**: mocap.check; jitter 2 fr (LeftLeg) |
| `lead_man__climb_stairs_2` | climb_stairs_2 0-12.1 s | 363 | steps | 219 (capsule 10 fr, mesh 0) | 0 (0.0 mm / 1.83 deg) | 0.29 / 0.97 | -0.18 | **BROKEN**: mocap.check |
| `lead_man__jump_forward` | jump_forward 0-2.83 s | 85 | - | 0 (capsule 4 fr, mesh 0) | 21 (2.83 mm / 0.07 deg) | 0.08 / 0.09 | -0.13 | **BROKEN**: jitter 21 fr (Head) |
| `lead_man__jump_up` | jump_up 0-2.93 s | 88 | - | 0 | 0 (1.65 mm / 0.13 deg) | 0.09 / 0.1 | -0.15 | OK |
| `lead_man__jump_vertical` | jump_vertical 0-2.7 s | 81 | - | 0 | 0 (1.29 mm / 0.07 deg) | 0.05 / 0.01 | -0.12 | OK |
| `lead_man__fall_on_face` | fall_on_face 0-6.03 s | 181 | - | 0 | 0 (1.92 mm / 0.08 deg) | 0.04 / 0.12 | -0.11 | OK |
| `lead_man__fall_banana_slip` | fall_banana_slip 0-5.07 s | 152 | - | 0 | 5 (0.0 mm / 2.89 deg) | 0.13 / 0.05 | -0.15 | **BROKEN**: jitter 5 fr (LeftFoot) |
| `lead_man__fall_rug_pull` | fall_rug_pull 0-3.3 s | 99 | - | 0 | 4 (0.0 mm / 3.34 deg) | 1.72 / 3.48 | -0.0 | **BROKEN**: jitter 4 fr (RightLeg); foot float 1.72 cm; foot slide 3.48 cm |
| `lead_man__get_up_from_floor` | get_up_from_floor 0.2-12.7 s | 375 | - | 0 (capsule 11 fr, mesh 0) | 23 (0.0 mm / 3.57 deg) | 1.03 / 0.31 | -0.36 | **BROKEN**: jitter 23 fr (LeftLeg); foot float 1.03 cm |
| `lead_man__get_up_from_floor_2` | get_up_from_floor_2 0.2-12.8 s | 378 | - | 0 (capsule 64 fr, mesh 0) | 10 (0.0 mm / 6.39 deg) | 3.17 / 1.47 | -0.31 | **BROKEN**: jitter 10 fr (LeftUpLeg); foot float 3.17 cm; foot slide 1.47 cm |
| `lead_man__lay_down` | lay_down 0.2-13.5 s | 399 | - | 0 | 135 (0.0 mm / 83.24 deg) | 2.55 / 2.59 | -0.3 | **BROKEN**: jitter 135 fr (LeftFoot); foot float 2.55 cm; foot slide 2.59 cm |
| `lead_man__wave` | wave 0-5.5 s | 165 | - | 0 | 0 (0.0 mm / 1.58 deg) | 0.14 / 0.29 | -0.09 | OK |
| `lead_man__wave_hello` | wave_hello 0-2.5 s | 75 | - | 0 | 31 (0.0 mm / 8.63 deg) | 0.93 / 16.96 | -0.19 | **BROKEN**: jitter 31 fr (LeftUpLeg); foot slide 16.96 cm |
| `lead_man__shrug` | shrug 0-2.27 s | 68 | - | 0 | 40 (0.0 mm / 10.0 deg) | 0.92 / 15.23 | -0.22 | **BROKEN**: jitter 40 fr (RightLeg); foot slide 15.23 cm |
| `lead_man__shrug_2` | shrug_2 0-2.43 s | 73 | - | 0 | 102 (0.0 mm / 53.41 deg) | 4.75 / 31.6 | -0.12 | **BROKEN**: jitter 102 fr (LeftFoot); foot float 4.75 cm; foot slide 31.6 cm |
| `lead_man__point_direct_traffic` | point_direct_traffic 1-13 s | 361 | - | 0 | 0 (0.0 mm / 1.37 deg) | 0.23 / 2.18 | -0.19 | **BROKEN**: foot slide 2.18 cm |
| `lead_man__handshake` | handshake 0-2.13 s | 64 | - | 0 (capsule 3 fr, mesh 0) | 36 (0.0 mm / 28.46 deg) | 0.01 / 0.21 | -0.13 | **BROKEN**: jitter 36 fr (RightUpLeg) |
| `lead_man__high_five` | high_five 0-1.67 s | 50 | - | 0 (capsule 4 fr, mesh 0) | 14 (0.0 mm / 7.97 deg) | 0 / 0.0 | -0.0 | **BROKEN**: jitter 14 fr (LeftUpLeg) |
| `lead_man__typing_laptop` | typing_laptop 0-8.77 s | 263 | none (no seated/raised frames) | 0 | 61 (0.0 mm / 9.8 deg) | 0.91 / 12.34 | -0.3 | **BROKEN**: jitter 61 fr (LeftFoot); foot slide 12.34 cm |
| `lead_man__write_whiteboard` | write_whiteboard 0-4.83 s | 145 | - | 0 | 0 (0.0 mm / 0.91 deg) | 0.08 / 0.0 | -0.06 | OK |
| `lead_man__phone_answer` | phone_answer 0-4.33 s | 130 | - | 0 (capsule 6 fr, mesh 0) | 15 (0.0 mm / 4.45 deg) | 0.86 / 0.08 | -0.33 | **BROKEN**: jitter 15 fr (RightLeg) |
| `lead_man__drink_coffee` | drink_coffee 0-9.23 s | 277 | - | 0 (capsule 16 fr, mesh 0) | 8 (0.0 mm / 3.07 deg) | 0.64 / 0.23 | -0.29 | **BROKEN**: jitter 8 fr (RightLeg) |
| `lead_man__tv_channel_surf` | tv_channel_surf 0-10.77 s | 323 | none (no seated/raised frames) | 0 | 0 (0.0 mm / 1.16 deg) | 0.18 / 2.76 | -0.19 | **BROKEN**: foot slide 2.76 cm |
| `lead_man__drive` | drive 0-10.47 s | 314 | none (no seated/raised frames) | 0 | 4 (0.0 mm / 2.66 deg) | 0.37 / 3.27 | -0.15 | **BROKEN**: jitter 4 fr (RightLeg); foot slide 3.27 cm |
| `lead_man__pick_up_box` | pick_up_box 0-5.5 s | 165 | - | 0 | 4 (0.0 mm / 2.76 deg) | 0.07 / 0.96 | -0.17 | **BROKEN**: jitter 4 fr (LeftFoot) |
| `lead_man__stretch_yawn` | stretch_yawn 0-3.1 s | 93 | - | 0 | 0 (0.0 mm / 1.42 deg) | 0.04 / 0.5 | -0.09 | OK |
| `lead_man__idle` | idle 0-6.37 s | 191 | - | 0 (capsule 11 fr, mesh 0) | 301 (0.0 mm / 86.98 deg) | 0.62 / 0.78 | -0.13 | **BROKEN**: jitter 301 fr (RightFoot) |
| `lead_man__idle_pacing` | idle_pacing 0-9 s | 270 | - | 0 (capsule 8 fr, mesh 0) | 14 (0.0 mm / 3.84 deg) | 0.05 / 0.27 | -0.12 | **BROKEN**: jitter 14 fr (LeftLeg) |
| `lead_man__idle_standing` | idle_standing 0-13 s | 391 | - | 0 (capsule 2 fr, mesh 0) | 65 (0.0 mm / 28.55 deg) | 7.9 / 8.25 | -0.2 | **BROKEN**: jitter 65 fr (LeftFoot); foot float 7.9 cm; foot slide 8.25 cm |
| `lead_man__look_around` | look_around 0-9.1 s | 273 | - | 0 | 0 (1.62 mm / 0.5 deg) | 0.26 / 0.25 | -0.18 | OK |
| `lead_man__laugh` | laugh 0-6.37 s | 191 | - | 0 (capsule 70 fr, mesh 0) | 15 (0.0 mm / 6.28 deg) | 0.39 / 6.97 | -0.11 | **BROKEN**: jitter 15 fr (RightFoot); foot slide 6.97 cm |
| `lead_man__cry` | cry 0-7.97 s | 239 | - | 0 (capsule 799 fr, mesh 0) | 0 (0.0 mm / 1.98 deg) | 0.6 / 3.06 | -0.09 | **BROKEN**: foot slide 3.06 cm |
| `lead_man__argue` | argue 0-9.6 s | 288 | - | 0 | 174 (0.0 mm / 26.14 deg) | 2.78 / 18.75 | -0.07 | **BROKEN**: jitter 174 fr (LeftFoot); foot float 2.78 cm; foot slide 18.75 cm |
| `lead_man__sad` | sad 1-13 s | 361 | - | 0 | 67 (0.0 mm / 9.3 deg) | 0.29 / 1.4 | -0.16 | **BROKEN**: jitter 67 fr (LeftFoot); foot slide 1.4 cm |
| `lead_man__joy` | joy 1-13 s | 361 | - | 0 | 49 (0.0 mm / 7.5 deg) | 0.17 / 0.01 | -0.03 | **BROKEN**: jitter 49 fr (LeftFoot) |
| `lead_man__scared` | scared 1-13 s | 361 | - | 0 | 0 (1.75 mm / 0.23 deg) | 0.24 / 0.02 | -0.11 | OK |
| `lead_man__idle_still` | idle_still 0-11.4 s | 342 | - | 0 | 0 (0.0 mm / 1.23 deg) | 0.14 / 0.68 | -0.11 | OK |
| `lead_man__cheer` | cheer 0-6.83 s | 205 | - | 0 | 44 (0.0 mm / 8.45 deg) | 2.21 / 7.66 | -0.31 | **BROKEN**: jitter 44 fr (RightFoot); foot float 2.21 cm; foot slide 7.66 cm |
| `lead_man__walk_frustrated` | walk_frustrated 1-13 s | 361 | - | 0 (capsule 12 fr, mesh 0) | 0 (0.0 mm / 1.37 deg) | 0.26 / 0.01 | -0.19 | OK |
| `lead_man__walk_frustrated_2` | walk_frustrated_2 1-13 s | 361 | - | 0 | 0 (0.0 mm / 1.95 deg) | 0.39 / 0.2 | -0.02 | OK |
| `lead_man__buy_handover` | buy_handover 0-6 s | 180 | - | 0 | 4 (0.0 mm / 2.45 deg) | 0.87 / 0.2 | -0.37 | **BROKEN**: jitter 4 fr (RightLeg) |
| `lead_man__pay_handover` | pay_handover 0-8.03 s | 241 | - | 0 (capsule 5 fr, mesh 0) | 53 (0.0 mm / 8.81 deg) | 1.77 / 25.33 | -0.39 | **BROKEN**: jitter 53 fr (RightLeg); foot float 1.77 cm; foot slide 25.33 cm |
| `lead_man__pass_object` | pass_object 0-7.67 s | 230 | - | 0 | 0 (0.57 mm / 0.25 deg) | 0.04 / 0.01 | -0.06 | OK |
| `lead_man__binoculars` | binoculars 0-10.6 s | 318 | - | 0 | 32 (0.0 mm / 4.9 deg) | 0.83 / 0.27 | -0.39 | **BROKEN**: jitter 32 fr (RightLeg) |
| `lead_man__look_at_device` | look_at_device 0-8.23 s | 247 | - | 0 | 31 (0.0 mm / 9.83 deg) | 1.87 / 14.91 | -0.23 | **BROKEN**: jitter 31 fr (LeftFoot); foot float 1.87 cm; foot slide 14.91 cm |
| `lead_man__two_hand_work` | two_hand_work 0-12 s | 360 | - | 0 | 0 (0.89 mm / 0.12 deg) | 2.2 / 2.34 | -0.33 | **BROKEN**: foot float 2.2 cm; foot slide 2.34 cm |
| `lead_man__point` | point 0-13 s | 391 | - | 0 | 152 (0.0 mm / 17.26 deg) | 6.65 / 22.57 | -0.31 | **BROKEN**: jitter 152 fr (LeftFoot); foot float 6.65 cm; foot slide 22.57 cm |
| `lead_man__quarrel` | quarrel 0-13 s | 391 | - | 0 | 7 (0.0 mm / 2.68 deg) | 0.37 / 0.12 | -0.19 | **BROKEN**: jitter 7 fr (RightLeg) |
| `lead_man__jockey_ride` | jockey_ride 0-2.27 s | 68 | - | 0 | 0 (0.0 mm / 0.25 deg) | 0.02 / 0.0 | -0.04 | OK |
| `lead_man__kneel` | kneel 0-6.77 s | 203 | - | 0 (capsule 13 fr, mesh 0) | 0 (0.0 mm / 0.98 deg) | 0.1 / 0.08 | -0.24 | OK |
| `lead_man__place_object` | place_object 0-9.47 s | 284 | - | 0 | 0 (1.13 mm / 0.12 deg) | 0.14 / 0.08 | -0.19 | OK |
| `lead_man__drag_heavy` | drag_heavy 0-10.1 s | 303 | - | 0 (capsule 1 fr, mesh 0) | 78 (0.0 mm / 34.96 deg) | 2.37 / 3.83 | -0.2 | **BROKEN**: jitter 78 fr (LeftArm); foot float 2.37 cm; foot slide 3.83 cm |
| `lead_man__sit_ground` | sit_ground 0-13 s | 391 | - | 0 (capsule 4 fr, mesh 0) | 0 (0.66 mm / 0.1 deg) | 0.23 / 0.01 | -0.2 | OK |
| `lead_man__surprised` | surprised 0-12.27 s | 368 | - | 0 | 1 (0.0 mm / 2.23 deg) | 0.25 / 0.18 | -0.0 | **BROKEN**: jitter 1 fr (LeftLeg) |
| `lead_man__laugh_2` | laugh_2 0-7.77 s | 233 | - | 0 | 107 (0.0 mm / 25.02 deg) | 3.36 / 14.58 | -0.26 | **BROKEN**: jitter 107 fr (LeftFoot); foot float 3.36 cm; foot slide 14.58 cm |
| `lead_man__dig` | dig 0-7.6 s | 228 | - | 0 | 5 (0.0 mm / 2.91 deg) | 0.22 / 0.1 | -0.19 | **BROKEN**: jitter 5 fr (RightUpLeg) |
| `lead_man__dig_hole` | dig_hole 0-9.67 s | 290 | - | 0 | 306 (0.0 mm / 12.24 deg) | 2.21 / 24.39 | -0.26 | **BROKEN**: jitter 306 fr (LeftFoot); foot float 2.21 cm; foot slide 24.39 cm |
| `lead_man__idle_stand` | idle_still 0.5-10.5 s | 301 | - | 0 | 0 (0.0 mm / 1.5 deg) | 0.14 / 0.65 | -0.17 | OK |
| `lead_man__idle_sit` | get_up_from_chair 0-2.7 s | 136 | chair | 0 (capsule 28 fr, mesh 0) | 0 (1.04 mm / 0.25 deg) | 0.18 / 0.56 | -0.13 | OK |

## Rebuild
1. `python3.11 -m venv ~/bpyenv && ~/bpyenv/bin/pip install bpy==4.2.0 numpy scipy pillow`; MPFB2 from
   github.com/makehumancommunity/mpfb2 (`src/mpfb` zipped, `bpy.ops.extensions.package_install_files`); unzip
   `makehuman_system_assets_cc0.zip`, `faceunits01.zip`, and from the asset packs `shirts02_ccby.zip`
   (elvs_hooded_sweat_jacket1) and `glasses01_cc0.zip` (spamrakuen_tbm_glasses_frames_01) into the MPFB data dir
   (`~/.config/blender/4.2/extensions/.user/user_default/mpfb/data`, clothes under `clothes/`).
2. `python scripts/recolor_lead.py <mpfb data> textures` (outfit colours, logos removed).
3. `build_lead.py b.blend 0.562` -> `finish_lead.py b.blend f.blend` -> `fix_hoodie.py -- f.blend lead_man_base.blend`.
4. `run_lib.sh lead_man_base.blend <libdir> 3` -> `merge_lib.py -- lead_man_base.blend <libdir> .`
5. Stills: `stills_lead.py`, `hands_lead.py`, `render_coolman.py` + `make_compare.py`; videos: `mocap_test.py`,
   `montage_lead.py`.

## Licences
See `ASSETS_ROWS.md`. Base body, rig, skin, eyes, brows, lashes, teeth, tongue, hair, tee/jeans suit, jacket suit,
shoes, face units: CC0 (MakeHuman / MPFB2). Glasses: CC0 (spamrakuen, MakeHuman community). **Hoodie: CC BY - credit
required in every video's CREDITS.md:**
`"Hooded sweat jacket" (elvs_hooded_sweat_jacket1) by Elvaerwyn, MakeHuman Community asset repository, licensed under CC BY (http://creativecommons.org/licenses/by/4.0/). Modified: recoloured, bust flattened for a male fit.`
`Motion capture: CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), created with funding from NSF EIA-0196217.`
Modified (all): outfits recoloured (MakeHuman logos / tee emblem removed), hoodie refitted, smoother skin shader,
hair tinted, glasses made rigid on the head.
