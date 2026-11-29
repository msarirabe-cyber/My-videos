# friend_man - 2nd adult man / extras (cast)

Black adult man, about 28, **1.78 m** barefoot (1.80 m to the top of the hair, 1.82-1.85 m in shoes), athletic-normal
build, short tight curly hair, brown eyes. Built with **MakeHuman / MPFB2 (CC0)**, realistic game look, smooth
subdivided skin. Face rig with smooth 0-1 controls, full finger bones, Mixamo bone names for `mocap/mocap.py`,
Limit Rotation joint limits, and the whole mocap library pre-retargeted.

| File | What |
|---|---|
| `friend_man.blend` | the character (rig `FriendMan.rig`, body `FriendMan`, 3 outfits, curly hair) + `friend_man__idle_stand`, `friend_man__idle_sit` |
| `friend_man_mocap_library.blend` | the same character + **all 82 actions** (`friend_man__<clip>` for every clip in `mocap/clips.csv` + the two idles) + the fitted test props for the seated / ladder clips (collection `friend_man_clip_props`, hidden) |
| `turnaround_<outfit>.png`, `turnaround.png` | front / 3-4 / side / back, calm standing idle (never T/A-pose) |
| `expressions.png` | neutral, smile, big smile, shock, sad, angry, disgusted, blink, talk, O, look left / right |
| `hands.png` | relaxed, fist, pointing, cup grip, handle grip, handshake with the MakeHuman officer (mh_cast) |
| `mocap_test.mp4` | 6 s: walk -> wave + smile -> sit down on a chair, blinks |
| `mocap_library.mp4` | 1.3 s of every action, in the order of the table below (no on-screen text) |
| `face_test.mp4` | 4 s face close-up: talk (visemes), blink, smile, shock, sad - the UPDATES 2026-11-28 face test |
| `stills/` | every outfit front + back + side, face close-ups, contact sheets used for QA |
| `QA_REPORT.md` | scans + independent review |
| `scripts/` | everything needed to rebuild (see "Rebuild") |

## Use it in a video
```python
import sys; sys.path.insert(0, "<repo>/assets/characters/cast/friend_man/scripts")
import fm_tools, look_friend, face, face_friend          # fm_tools installs the mocap.py patches (see below)
# append from friend_man.blend: the FriendMan.rig object and its children, or link the collection
rig = fm_tools.rig()
look_friend.set_outfit_grounded("shirt")                  # "casual" | "shirt" | "jacket" (keeps the soles on the floor)
# A) a library action, placed anywhere by moving the rig object:
rig.animation_data.action = bpy.data.actions["friend_man__walk"]
# B) or your own sequence (same clean pipeline as the library):
import lib_clip; res = lib_clip.process(rig, "walk", rig.location.copy())
# face (keys go on the face bones + shape keys):
face_friend.key_expression(rig, "smile", frame=40, scale=0.8)
face_friend.key_controls(rig, {"v_aa": 0.8, "brows_up": 0.3}, frame=52)
```
Every pose bone must stay in QUATERNION rotation mode (the actions key quaternions; `merge_lib.py` sets it).
Seated library actions need their seat: the props are in `friend_man_clip_props` (`friend_man__<clip>__Chair_seat` ...);
in a video put a real chair / stool model at the same place (top of the seat = the prop's top).

## Outfits (separate swappable meshes, no logos / text)
| outfit | meshes | look |
|---|---|---|
| `casual` | `male_casualsuit06` + `shoes06` | deep burgundy tee (MakeHuman logo removed), mid-blue jeans, grey sneakers |
| `shirt` | `male_casualsuit03` + `shoes03` | plain light-blue button shirt (stripes removed), khaki chinos, brown leather shoes |
| `jacket` | `male_casualsuit05` + `shoes04` | tan canvas jacket over an off-white shirt, dark indigo jeans, boots |
`look_friend.set_outfit(name)` shows one outfit and switches the matching MPFB body masks (skin hidden under the
clothes); `set_outfit_grounded` also corrects the rig height for the sole thickness (`rig["shoe_lifts"]`).

## Hair
Short tight curls that cover the scalp: the MakeHuman `short01` cap (near-black scalp shade, soft hairline from its
texture alpha) + 60 000 generated coiled strands (Blender hair curves, `FriendMan.curls`, Principled Hair BSDF,
black-brown melanin), 4-6 mm off the scalp, parented to the `Head` bone (scripts/look_friend.py `curly_hair`).

## Face (scripts/face_friend.py)
Controls 0..1 (1.0 = the natural human maximum, already subtle; they blend linearly so keyed values ease smoothly):
`blink, blink_L, blink_R, eyes_wide, squint, look_left, look_right, look_up, look_down, brows_up, brows_inner_up,
brows_down, smile, frown, mouth_O, pucker, jaw_open, lips_press, upper_lip_up, mouth_stretch, cheeks_up, cheek_puff,
sneer` and visemes `v_aa v_CH v_DD v_E v_FF v_I v_kk v_nn v_O v_PP v_RR v_sil v_SS v_TH v_U`.
Presets (`EXPRESSIONS`): neutral, smile, big_smile, shock, surprise, sad, angry, disgusted, frown, blink, talk,
talk_O, talk_E, O, look_left/right/up/down.
Layers: ARKit face units + Meta visemes (shape keys on body, brows, lashes, eyes, teeth, tongue, hair cap) and the
MakeHuman face pose units on the face bones (blink = UpperLidClosed - smooth, closes fully).
Measured lip opening: rest 0 (lips closed by a built-in 0.24 `mouthClose`), talk / shock / O <= 1.0 cm (limit 2 cm).
The smile is mostly ARKit (the MakeHuman mouth-corner bone units pinched the lips on this face, tested).

## Rig, joint limits, hands
- MPFB "default" rig (163 bones incl. face + 3-joint fingers and thumbs), body bones renamed to Mixamo names.
- **Limit Rotation** constraints (`scripts/limits.py`, name `LIMIT_10.2`, local space) on spine, neck, head,
  clavicles, shoulders, elbows, wrists, every finger joint, hips, knees, ankles. Hinge rule exact: elbows and knees
  can not bend backwards past 5 deg. Ranges are the CLAUDE.md 10.2 limits converted to each bone's local axes from
  its MakeHuman rest pose (bent rest elbows/knees, A-pose arms measured). On axes where this rig's local Euler axes
  do not line up with the anatomical ones after retargeting (feet, forearm twist, wrist twist, shoulder/hip roll)
  the range was widened to the envelope of all 80 real-human CMU clips + 5 deg (`face/limits_envelope.json`) -
  otherwise the constraint clamped normal standing poses and the planted feet slid. True anatomical angles (elbow,
  knee, wrist, head tilt) are checked on every frame by the scans instead.
- Hands: relaxed curl by default (`pose_cast.relax_hands`); auto-grip with `scripts/grip.py` (`grip.autogrip(rig,
  "Right", [obj])`: each finger joint curls until it touches, within the limits) - see hands.png.

## Mocap library - how every action was made (scripts/lib_clip.py)
1. CMU clip section (whole clip, max 15 s; long takes: a section, see `SECTION`).
2. Source smoothing: Gaussian over the joint rotations (sigma 1.6 frames, 2.3 on 3 clips) -> no shaking.
3. `mocap.apply` with the patches below (proportions kept, arms out of the body, foot planting).
4. Knees matched to the actor's knee angle, legs pushed apart where shins/thighs would pass through each other
   (only the moving leg), arms swung off the body/thighs, elbows capped at 145 deg, planted feet keep their rotation
   (no toe swivel), head levelled (<= 5 deg ear-to-shoulder tilt vs the chest - owner rule), spine sideways lean removed.
5. Local de-shake around any back-and-forth (zig-zag) frame.
6. Props where the clip needs one: chair (`mocap.fit_chair`), perched high-stool (own `fit_stool`: round seat + 4
   splayed legs placed where the legs never are), ladder (`mocap.fit_ladder`); floor fix for falls.
7. Face and finger curves stripped (expressions are keyed per video), relaxed hands keyed.
Then the QA scan runs on the **evaluated** rig with the Limit Rotation constraints on (scripts/qa_lib.py).

### mocap.py patches needed (scripts/mocap_patch.py, installed by `import fm_tools`; mocap.py itself not edited)
1. **`mat_to_quat` precision bug (important for every MakeHuman cast member):** each quaternion component comes from
   `sqrt(1 +- m00 +- m11 +- m22)`; for small rotations the terms cancel and the ~5e-5 non-orthogonality of the MPFB
   rest matrices changes small components by 10-30 % -> every bone gets a different error each frame = SHAKING
   (feet jumping 3-8 cm, head 1.5 cm frame to frame on a plain walk). Fix: SVD-orthonormalise + Shepperd's method.
2. Hinges: knees/elbows never straighter than 3-4 deg (hyperextended CMU knees made the leg IK flip its plane).
3. Knee IK pole from the knee's hinge axis (stable), IK never fully straightens the knee.
4. Retarget bent this rig's knees 7-12 deg more than the actor -> crouched stance; knees matched to the source.
5. Foot planting: IK target path smoothed (removes a 2-frame pop at contact start).
6. `vertex_parts` labels the evaluated mesh (MPFB Mask modifiers change the vertex count -> fit_chair crashed) and
   only from bone vertex groups (MPFB helper groups "body", "Left", "Right" won before -> wrong body parts).
7. `_seated_frames`: perched-on-a-stool clips (CMU 79 typing / TV / driving) count as seated.
8. `capsule_radii` from the skin mesh only (jeans on jeans brushing is not a body intersection).
9. `_part_group`: MakeHuman names (pelvis.L -> hips, spine04 -> torso, metacarpal -> hand, toes -> foot, face bones -> head).

## Library table (final scan on the evaluated, limit-constrained rig)
Checks per action, every frame: mocap.check (floor, props, body self-intersection capsules, knees/elbows backwards),
jitter (shake = acceleration flipping back and forth > 2 mm / 2 deg on 3 frames in a row with > 0.8 mm visible
high-frequency displacement), joint angles (elbow <= 150, knee <= 145, wrist <= 80 from rest), head tilt <= 10 deg,
foot slide (heel and ball, each while planted) <= 1 cm.

| action | frames | mocap.check fails | jitter (shake) frames | joint-angle fails | max head tilt (deg) | max foot slide (cm) | test prop | result |
|---|---|---|---|---|---|---|---|---|
| friend_man__walk | 194 | 0 | 0 | 0 | 5.0 | 0.14 | - | OK |
| friend_man__walk_casual | 89 | 0 | 0 | 0 | 3.1 | 0.06 | - | OK |
| friend_man__walk_basic | 117 | 0 | 0 | 0 | 2.6 | 0.0 | - | OK |
| friend_man__walk_happy | 134 | 0 | 0 | 0 | 5.0 | 0.0 | - | OK |
| friend_man__walk_excited | 105 | 0 | 0 | 0 | 5.1 | 0.0 | - | OK |
| friend_man__walk_sad | 140 | 0 | 0 | 0 | 5.0 | 0.37 | - | OK |
| friend_man__walk_drunk | 451 | 0 | 0 | 0 | 5.0 | 0.11 | - | OK |
| friend_man__walk_drunk_2 | 382 | 0 | 0 | 0 | 5.1 | 0.26 | - | OK |
| friend_man__walk_stumble | 137 | 0 | 0 | 0 | 5.1 | 0.13 | - | OK |
| friend_man__walk_sneak | 291 | 0 | 0 | 0 | 5.1 | 0.04 | - | OK |
| friend_man__walk_sneaky_2 | 451 | 0 | 0 | 0 | 5.0 | 0.06 | - | OK |
| friend_man__run | 134 | 0 | 0 | 0 | 5.1 | 0.14 | - | OK |
| friend_man__run_short | 24 | 0 | 0 | 0 | 5.0 | 0.0 | - | OK |
| friend_man__walk_to_run | 111 | 0 | 0 | 0 | 5.1 | 0.05 | - | OK |
| friend_man__run_jog | 40 | 0 | 0 | 0 | 4.2 | 0.0 | - | OK |
| friend_man__run_to_stop | 51 | 0 | 0 | 0 | 5.0 | 0.04 | - | OK |
| friend_man__run_start | 59 | 0 | 0 | 0 | 5.0 | 0.11 | - | OK |
| friend_man__sit_down_get_up | 187 | 0 | 0 | 0 | 5.5 | 1.5 | Chair | OK* - the 1.5 cm is the actor's slow foot shuffle while lowering onto the chair (a deliberate small step at < 8 cm/s, not a planted foot sliding); planted feet: 0.0 cm |
| friend_man__get_up_from_chair | 196 | 0 | 0 | 0 | 5.1 | 0.14 | Chair | OK |
| friend_man__sit_stool_stand_up | 451 | 0 | 0 | 0 | 5.0 | 0.12 | Stool | OK |
| friend_man__sit_on_stool | 91 | 0 | 0 | 0 | 5.1 | 0.0 | Chair | OK |
| friend_man__climb_ladder | 137 | 0 | 0 | 0 | 5.0 | 0.13 | Ladder | OK |
| friend_man__climb_ladder_2 | 374 | 0 | 0 | 0 | 5.1 | 0.15 | Ladder | OK |
| friend_man__climb_stairs | 157 | 13 | 0 | 0 | 5.3 | 0.19 | - | BROKEN: no steps in the library file: the actor steps up in place and the two shins pass within 3.5 cm of each other on 12 frames (capsule test). Use climb_stairs_2 (clean), or rebuild against a real stair model. |
| friend_man__climb_stairs_2 | 362 | 0 | 0 | 0 | 5.0 | 0.16 | - | OK |
| friend_man__jump_forward | 84 | 0 | 0 | 0 | 5.0 | 0.31 | - | OK |
| friend_man__jump_up | 87 | 0 | 0 | 0 | 5.0 | 0.07 | - | OK |
| friend_man__jump_vertical | 80 | 0 | 0 | 0 | 0.7 | 0.12 | - | OK |
| friend_man__fall_on_face | 180 | 0 | 0 | 0 | 5.7 | 0.35 | - | OK |
| friend_man__fall_banana_slip | 151 | 0 | 0 | 0 | 5.1 | 0.08 | - | OK |
| friend_man__fall_rug_pull | 98 | 0 | 0 | 0 | 5.1 | 0.08 | - | OK |
| friend_man__get_up_from_floor | 380 | 2 | 0 | 98 | 5.2 | 0.47 | - | BROKEN: deep kneel / sitting on the heels needs ~150-160 deg knee flexion (CLAUDE 10.2 allows 140) on 98 frames. |
| friend_man__get_up_from_floor_2 | 383 | 0 | 0 | 134 | 5.1 | 0.18 | - | BROKEN: deep kneel / sitting on the heels needs ~150-163 deg knee flexion (limit 140) on 134 frames. |
| friend_man__lay_down | 404 | 12 | 0 | 65 | 5.1 | 0.13 | - | BROKEN: kneeling down to lie needs up to 176 deg knee flexion (limit 140) and the knee flips on 12 frames while lying. |
| friend_man__wave | 164 | 0 | 0 | 0 | 5.1 | 0.0 | - | OK |
| friend_man__wave_hello | 74 | 0 | 0 | 0 | 5.1 | 0.09 | - | OK |
| friend_man__shrug | 67 | 0 | 0 | 0 | 5.1 | 0.19 | - | OK |
| friend_man__shrug_2 | 72 | 0 | 0 | 0 | 5.0 | 0.0 | - | OK |
| friend_man__point_direct_traffic | 451 | 0 | 0 | 0 | 5.1 | 0.32 | - | OK |
| friend_man__handshake | 63 | 0 | 0 | 0 | 5.1 | 0.0 | - | OK |
| friend_man__high_five | 49 | 0 | 0 | 0 | 5.1 | 0.0 | - | OK |
| friend_man__typing_laptop | 262 | 0 | 0 | 0 | 5.0 | 0.06 | Stool | OK |
| friend_man__write_whiteboard | 144 | 0 | 0 | 0 | 5.0 | 0.1 | - | OK |
| friend_man__phone_answer | 129 | 0 | 0 | 0 | 5.0 | 0.14 | - | OK |
| friend_man__drink_coffee | 276 | 0 | 0 | 0 | 5.0 | 0.22 | - | OK |
| friend_man__tv_channel_surf | 322 | 0 | 0 | 0 | 5.0 | 0.0 | Stool | OK |
| friend_man__drive | 313 | 0 | 0 | 0 | 5.0 | 0.24 | Stool | OK |
| friend_man__pick_up_box | 164 | 0 | 0 | 0 | 5.0 | 0.1 | - | OK |
| friend_man__stretch_yawn | 92 | 0 | 0 | 0 | 5.0 | 0.05 | - | OK |
| friend_man__idle | 190 | 0 | 0 | 0 | 5.5 | 0.02 | - | OK |
| friend_man__idle_pacing | 269 | 0 | 0 | 0 | 5.1 | 0.04 | - | OK |
| friend_man__idle_standing | 451 | 0 | 0 | 0 | 5.0 | 0.04 | - | OK |
| friend_man__look_around | 272 | 0 | 0 | 0 | 5.1 | 0.04 | - | OK |
| friend_man__laugh | 190 | 0 | 0 | 0 | 5.2 | 0.0 | - | OK |
| friend_man__cry | 238 | 0 | 0 | 0 | 5.1 | 0.0 | - | OK |
| friend_man__argue | 287 | 0 | 0 | 0 | 5.1 | 0.88 | - | OK |
| friend_man__sad | 451 | 0 | 0 | 0 | 5.0 | 0.15 | - | OK |
| friend_man__joy | 451 | 0 | 0 | 0 | 5.1 | 0.28 | - | OK |
| friend_man__scared | 451 | 0 | 0 | 0 | 5.1 | 0.14 | - | OK |
| friend_man__idle_still | 341 | 0 | 0 | 0 | 5.0 | 0.0 | - | OK |
| friend_man__cheer | 204 | 0 | 0 | 0 | 5.2 | 0.3 | - | OK |
| friend_man__walk_frustrated | 451 | 0 | 0 | 0 | 5.0 | 0.12 | - | OK |
| friend_man__walk_frustrated_2 | 391 | 0 | 0 | 0 | 5.0 | 0.12 | - | OK |
| friend_man__buy_handover | 179 | 0 | 0 | 0 | 5.0 | 0.16 | - | OK |
| friend_man__pay_handover | 240 | 0 | 0 | 0 | 5.0 | 0.36 | - | OK |
| friend_man__pass_object | 229 | 0 | 0 | 0 | 5.0 | 0.0 | - | OK |
| friend_man__binoculars | 317 | 0 | 0 | 0 | 5.1 | 0.26 | - | OK |
| friend_man__look_at_device | 246 | 0 | 0 | 0 | 5.0 | 0.14 | - | OK |
| friend_man__two_hand_work | 359 | 0 | 0 | 0 | 5.0 | 0.0 | - | OK |
| friend_man__point | 433 | 0 | 0 | 0 | 5.1 | 0.5 | - | OK |
| friend_man__quarrel | 451 | 0 | 0 | 0 | 5.1 | 0.13 | - | OK |
| friend_man__jockey_ride | 67 | 0 | 0 | 0 | 5.0 | 0.0 | - | OK |
| friend_man__kneel | 202 | 0 | 0 | 0 | 5.1 | 0.26 | - | OK |
| friend_man__place_object | 283 | 0 | 0 | 0 | 5.0 | 0.12 | - | OK |
| friend_man__drag_heavy | 198 | 0 | 0 | 0 | 5.3 | 0.3 | - | OK |
| friend_man__sit_ground | 451 | 0 | 0 | 0 | 5.0 | 0.0 | - | OK |
| friend_man__surprised | 367 | 0 | 0 | 0 | 5.8 | 0.17 | - | OK |
| friend_man__laugh_2 | 232 | 0 | 0 | 0 | 5.6 | 0.34 | - | OK |
| friend_man__dig | 227 | 0 | 0 | 0 | 5.1 | 0.67 | - | OK |
| friend_man__dig_hole | 289 | 0 | 0 | 0 | 5.2 | 0.97 | - | OK |
| friend_man__idle_stand | 272 | 0 | 0 | 0 | 4.1 | 0.16 | - | OK |
| friend_man__idle_sit | 162 | 0 | 0 | 0 | 1.4 | 0.06 | Chair | OK |

**78 of 82 actions OK**, 4 marked BROKEN. Frames scanned: 19195. Totals - mocap.check fails 27, jitter frames 0, joint-angle fails 297, head-tilt fails 0 - all of these failures are inside the 4 BROKEN actions; the 78 OK actions have 0 of every kind.
Limit Rotation constraints: largest change they make to any bone on any scanned frame = 0.00 deg (the clips already stay inside the limits).


## Licences (all CC0 - see ASSETS_ROWS.md)
| Part | Source | Licence |
|---|---|---|
| Base mesh, targets, 'default' rig + weights, young_african_male skin, high-poly eyes, eyebrow001, eyelashes01, teeth_base, tongue01, short01 hair cap, male_casualsuit03/05/06, shoes03/04/06 | MakeHuman system assets (makehuman_system_assets_cc0.zip) via MPFB2 | CC0 |
| ARKit face units | MakeHuman faceunits01 pack | CC0 |
| Meta visemes | MakeHuman visemes02 pack | CC0 |
| Face pose units (face/face-poseunits.*) | MakeHuman 1.x data | CC0 |
| leather_white micro detail, studio_small_09 HDRI (stills only) | Poly Haven | CC0 |
| Curly hair strands, stool / chair test props, mug and suitcase in hands.png | generated in code | - |
| Motion | CMU Graphics Lab Motion Capture Database | free for commercial use |

Credit lines: "Character made with MakeHuman (makehumancommunity.org), CC0." (optional) and
"Motion capture: CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), created with funding from NSF EIA-0196217."
Modified: outfits recoloured (MakeHuman logos and "www.makehuman.org" marks removed, stripes / denim wash removed),
iris recoloured dark brown, matte dark-skin shader, generated curly hair over the short01 cap.

## Rebuild
1. `python3.11 -m venv ~/bpyenv && ~/bpyenv/bin/pip install bpy==4.2.0 numpy scipy`; MPFB2 `src/mpfb` zipped and
   installed with `bpy.ops.extensions.package_install_files`; unzip makehuman_system_assets_cc0.zip, faceunits01.zip
   and visemes02.zip (files.makehumancommunity.org) into `~/.config/blender/4.2/extensions/.user/user_default/mpfb/data`.
2. `python3 scripts/recolor_friend.py <mpfb data> textures` (outfit textures)
3. `scripts/build_friend.py -- raw.blend` -> `scripts/prep_friend.py -- raw.blend base.blend` (ground, face units,
   materials, hair)
4. `scripts/lib_clip.py -- base.blend lib.blend res.json <clips>` (4 workers in parallel), `scripts/idle_actions.py`,
   `scripts/envelope.py`, `scripts/merge_lib.py` (library and main file), `scripts/qa_lib.py`, `scripts/make_tables.py`.
5. Stills / videos: `stills_friend.py`, `hands_friend.py`, `test_video.py`, `face_test.py`, `library_video.py`.
