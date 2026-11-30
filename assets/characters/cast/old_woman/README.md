# Cast: OLD WOMAN (grandma) - `cast/old_woman`

Grandma for the stickshift video and any future one: a woman of about **75**, **1.58 m** (barefoot, rest pose;
~1.60 m in shoes; the stoop takes ~1-2 cm off when she stands), grey hair up in a **50s updo / bun**, thin dark-bronze
**reading glasses**, a **slight stoop** (rounded upper back, head a little forward - never a sideways lean),
softer older body. Built with **MPFB2 (MakeHuman for Blender, CC0)**; realistic, smooth skin with the CC0 old-skin
texture (wrinkles), normal proportions.

![turnaround](turnaround.png)

## Files
| file | what |
|---|---|
| `old_woman.blend` | the character: `OldWoman.rig` (armature) + `OldWoman` (body) + hair, brows, lashes, eyes, teeth, tongue, `OldWoman.glasses`, every garment of all 4 outfits (separate meshes, each tagged `obj["outfit"]` = outfit name(s), `obj["garment"]`) |
| `old_woman_mocap_library_1.blend`, `_2.blend` | **82 Actions** `old_woman__<clip>` (all 80 clips of `mocap/clips.csv` + `idle_stand` + `idle_sit`), split in 2 files (< 95 MB each) |
| `library_results.json` | per-clip scan numbers (mocap.check, jitter, joints, feet), props, smoothing used |
| `joint_limits.json` | the Limit Rotation constraints on the rig (CLAUDE.md 10.2), per bone |
| `turnaround.png`, `outfits.png`, `expressions.png`, `face_test.png`, `hands.png`, `hands_grips_3angles.png` | stills (grips from 3 angles each) |
| `mocap_test.mp4` | 6 s: walk in, turn and wave hello with a smile + blink, sit down on a real chair |
| `mocap_library.mp4` | 1.3 s of every library action at 10 fps (every 3rd frame), in the order of the table below (no on-screen text) |
| `QA_REPORT.md` | scans + independent review |
| `ASSETS_ROWS.md` | licence / credit rows for `assets/ASSETS.md` |
| `props/dining_chair_02/` | Poly Haven CC0 chair (used in the sit test) |
| `scripts/` | everything to rebuild (see "Rebuild") |

## Use in a video
```python
import bpy, sys
sys.path += ["<repo>/mocap", "<repo>/assets/characters/cast/old_woman/scripts"]
# append every object whose name starts with "OldWoman" from old_woman.blend, then:
with bpy.data.libraries.load(".../old_woman_mocap_library_1.blend") as (src, dst):
    dst.actions = ["old_woman__walk", "old_woman__idle_stand"]
rig = bpy.data.objects["OldWoman.rig"]
rig.animation_data_create(); rig.animation_data.action = bpy.data.actions["old_woman__walk"]   # frames 1..N, at (0,0), facing -Y
import outfits; outfits.set_outfit("sweater_skirt")      # or "knit_slacks", "suit", "holiday"
import face_ow as F; F.key_face(rig, 40, **F.EXPRESSIONS["smile"]); F.key_blink(rig, 60)
```
- Every library action starts at frame 1 at (0,0) facing -Y; move the rig object / use NLA strips to place it.
  Actions key the body bones (quaternions) + a relaxed hand pose; face bones are free for expressions.
- Pose bones are in QUATERNION mode (the actions key `rotation_quaternion`). Keep it that way.
- For NEW motion use `scripts/posefix.py`: `posefix.apply_clean(rig, mocap.Sequence...)` = mocap.apply + smoothing +
  her stoop + level head + knees always bending forward + legs/arms kept apart + joint limits baked + feet planted.
- Seated clips need a seat: each action stores the fitted prop in `action["props"]` (JSON: seat / chair / ladder
  boxes). Put a real chair there (see `scripts/mocap_test.py`: fits Poly Haven's chair to the seated frames).
- **Midi/pencil skirt + sitting:** the skirt is skinned to the thighs; for long seated shots `knit_slacks` reads best.

## Outfits (separate swappable meshes, `scripts/outfits.py`)
| name | pieces |
|---|---|
| `sweater_skirt` (default) | dusty-rose cable-knit pullover sweater (Mindfront), charcoal-blue below-knee pencil skirt (Elvaerwyn), dark flats (MRT) |
| `knit_slacks` | soft lavender high-neck knit (Mindfront), taupe slacks (Mindfront, embroidery removed), dark lace-up shoes with light hosiery (Mindfront) |
| `suit` | camel skirt suit: long jacket + matching skirt (MRT female suit recoloured), dark-brown suede ankle boots (MRT) |
| `holiday` | long open forest-green cardigan (Mindfront) over the dusty-rose pullover, plain deep-burgundy ankle-length full skirt (MRT long full skirt, floral print removed), dark flats - plus her glasses and grey bun as always |
`set_outfit()` hides the other outfits and points the body's `OutfitMask` at the skin each outfit covers (MakeHuman delete
groups + every body vertex under the cloth), so skin never pokes through. No logos or text on any garment.
Layering (`holiday`): the cardigan is pushed out to hang OVER the full skirt (`fitcloth.drape_over`), and the parts of
the pullover / skirt under the cardigan are hidden by `Under.holiday` Mask modifiers that `set_outfit` switches on only
for that outfit. Known limit: on very wide steps a few cm of the skirt can peek through the cardigan's back hem - frame
holiday walks from the front/side or keep steps small.

![outfits](outfits.png)

## Body rig
- MPFB `default` rig (163 bones, face bones, **full fingers** 3 joints each + thumb), body bones renamed to Mixamo names
  (Hips, Spine, Spine1, Spine2, Neck, Head, LeftArm ... LeftHandIndex1-3) for `mocap/mocap.py`.
- **Limit Rotation constraints** (LOCAL, `joint_limits.json`) from CLAUDE.md 10.2 on spine, neck, head, clavicles,
  elbows (hinge 0-145, max 5 past straight), wrists (80/70/20-30), knees (hinge 0-140, max 5 past straight), ankles,
  every finger joint (curl toward the palm only) and the thumb. Hinge ranges are shifted by this rig's rest bend
  (knee rests 8.6 deg bent, elbow 39 deg). Shoulders/hips get only a safety cage (Euler limits are unreliable for
  ball joints) - their 10.2 ranges are checked geometrically on every frame by `scripts/qa_scan.py`.
- Measured on this rig: fingers curl with +local X; the **thumb** opposes with +local Z on joint 1 and curls with +X on 2-3.
- mocap.py patches live in `scripts/posefix.py` (shared file untouched): knee IK pole always in front of the leg
  (no backward knees), evaluated-mesh vertex labels (the body has Mask modifiers), body-only capsule radii
  (mocap.py also counts every garment and flags false leg overlaps). **mocap.py patch suggested upstream:** the same three.

## Face (`scripts/face_ow.py`) - smooth 0-1 sliders
`blink`, `blink_L`, `blink_R`, `brow_up`, `brow_down`, `brow_inner_up`, `smile`, `smile_L/_R`, `frown`, `jaw_open`,
visemes `talk_A`, `talk_E`, `talk_O` (O-shape), `talk_M`, `talk_F`, `cheeks_up`, `cheek_puff`, `squint`,
`nose_wrinkle`, `eye_wide`, `look_x`, `look_y`. Each = MakeHuman face pose units (bones) + ARKit shape keys, already
scaled so 1.0 is a subtle human maximum (mouth opens < 2 cm). Presets in `F.EXPRESSIONS`: neutral (tiny lift - her
75-year-old mouth droops at rest), smile, big_smile, shock, sad, angry, disgusted, blink, talk, look_left/right,
worried, proud, disappointed (tight pressed lips pulled down, inner brows up, eyes lowered). `F.key_blink(rig, frame)` = 4-frame blink.

![expressions](expressions.png)

## Hands (`scripts/hands.py`)
`hands.pose(rig, "Right", "relaxed"|"fist"|"point")`, `hands.autogrip(rig, side, objects)` (each phalanx closes until
it touches the object, <= 2 mm, never inside; joints close together like a real hand), `hands.palm_frame()`.
`hands.png`: relaxed, fist, pointing, mug grip, grab-bar grip, handshake with the copcar MakeHuman officer (stand-in
for `cast/officer`); `hands_grips_3angles.png`: each grip from 3 angles. Built props (mug, grab bar, cane) in
`scripts/props.py`. **Open item:** the handshake still fails the independent review (reads as a wrist grab) - fit it
per video against the partner's real hand (see QA_REPORT.md).

![hands](hands.png)

## Idles
`old_woman__idle_stand` (CMU 113_21 "standing still", 0.8x speed, blinks every 2-5 s) and `old_woman__idle_sit`
(CMU 111_09 seated part, 0.5x speed, blinks; seat slab in `action["props"]`). Calm, never frozen.

## Mocap library - all 80 clips + 2 idles
Each clip: retargeted with `posefix.apply_clean` (her proportions kept), stoop, head level, Gaussian + median smoothing,
feet planted (mocap.foot_plant + forward-knee IK), legs kept apart, arms clear of body and clothes, joint limits baked
in, props fitted (chair / stool seat / ladder), floor fix; then **mocap.check** (floor, props, self, joints) and the
UPDATES 2026-11-29 scans (**jitter** > 2 mm or > 2 deg per frame^2 above 6 Hz on head/neck/spine/shoulders/arms/hands/
hips, **joints** geometric elbow/knee/wrist, **feet** sink > 1 cm) on every frame, re-scanned on the shipped files.
**80 / 82 OK, 2 BROKEN** (marked, with reasons). "Not suitable" = clean, but not something a frail 75-year-old does.

| # | clip | frames | mocap.check fails | jitter fails | joint fails | feet fails | status |
|---|---|---|---|---|---|---|---|
| 1 | `old_woman__walk` | 195 | 0 | 0 | 0 | 0 | OK |
| 2 | `old_woman__walk_casual` | 90 | 0 | 0 | 0 | 0 | OK |
| 3 | `old_woman__walk_basic` | 118 | 0 | 0 | 0 | 0 | OK |
| 4 | `old_woman__walk_happy` | 135 | 0 | 0 | 0 | 0 | OK - not suitable for her (bouncy young walk) |
| 5 | `old_woman__walk_excited` | 106 | 0 | 0 | 0 | 0 | OK - not suitable for her (bouncy young walk) |
| 6 | `old_woman__walk_sad` | 141 | 0 | 0 | 0 | 0 | OK |
| 7 | `old_woman__walk_drunk` | 1200 | 0 | 0 | 0 | 0 | OK |
| 8 | `old_woman__walk_drunk_2` | 383 | 0 | 0 | 0 | 0 | OK |
| 9 | `old_woman__walk_stumble` | 138 | 0 | 4 | 0 | 0 | BROKEN: jitter 4 (4 frames of hand shake (> 2 mm/frame^2 above 6 Hz) in the fast catch-reflex of the stumble survive even the strongest local smoothing; use the walk part (first ~2.5 s) or cover the hands) |
| 10 | `old_woman__walk_sneak` | 292 | 0 | 0 | 0 | 0 | OK |
| 11 | `old_woman__walk_sneaky_2` | 1200 | 0 | 0 | 0 | 0 | OK |
| 12 | `old_woman__run` | 135 | 0 | 0 | 0 | 0 | OK - not suitable for her (athletic run) |
| 13 | `old_woman__run_short` | 25 | 0 | 0 | 0 | 0 | OK - not suitable for her (athletic run) |
| 14 | `old_woman__walk_to_run` | 112 | 0 | 0 | 0 | 0 | OK - not suitable for her (athletic run) |
| 15 | `old_woman__run_jog` | 41 | 0 | 0 | 0 | 0 | OK - not suitable for her (athletic jog) |
| 16 | `old_woman__run_to_stop` | 52 | 0 | 0 | 0 | 0 | OK - not suitable for her (athletic run) |
| 17 | `old_woman__run_start` | 60 | 0 | 0 | 0 | 0 | OK - not suitable for her (athletic sprint start) |
| 18 | `old_woman__sit_down_get_up` | 188 | 0 | 0 | 0 | 0 | OK |
| 19 | `old_woman__get_up_from_chair` | 197 | 0 | 0 | 0 | 0 | OK |
| 20 | `old_woman__sit_stool_stand_up` | 579 | 0 | 0 | 0 | 0 | OK |
| 21 | `old_woman__sit_on_stool` | 141 | 0 | 0 | 0 | 0 | OK |
| 22 | `old_woman__climb_ladder` | 138 | 0 | 0 | 0 | 0 | OK - not suitable for her (ladder climbing) |
| 23 | `old_woman__climb_ladder_2` | 375 | 0 | 0 | 0 | 0 | OK - not suitable for her (ladder climbing) |
| 24 | `old_woman__climb_stairs` | 158 | 0 | 0 | 0 | 0 | OK |
| 25 | `old_woman__climb_stairs_2` | 363 | 0 | 0 | 0 | 0 | OK |
| 26 | `old_woman__jump_forward` | 85 | 0 | 0 | 0 | 0 | OK - not suitable for her (athletic jump) |
| 27 | `old_woman__jump_up` | 88 | 0 | 0 | 0 | 0 | OK - not suitable for her (athletic jump) |
| 28 | `old_woman__jump_vertical` | 81 | 0 | 0 | 0 | 0 | OK - not suitable for her (athletic jump) |
| 29 | `old_woman__fall_on_face` | 181 | 0 | 0 | 0 | 0 | OK |
| 30 | `old_woman__fall_banana_slip` | 152 | 0 | 0 | 0 | 0 | OK |
| 31 | `old_woman__fall_rug_pull` | 99 | 0 | 0 | 0 | 0 | OK |
| 32 | `old_woman__get_up_from_floor` | 381 | 0 | 0 | 0 | 0 | OK |
| 33 | `old_woman__get_up_from_floor_2` | 384 | 0 | 0 | 0 | 0 | OK |
| 34 | `old_woman__lay_down` | 405 | 3 | 0 | 0 | 0 | BROKEN: check 3 (mocap.check flags the left knee 'backwards' on 3 frames (113-115) while she sits on the floor turning to lie down; the hinge-axis knee scan says >= -3 deg there - treat as unverified, frame those 0.1 s away from the knee) |
| 35 | `old_woman__wave` | 165 | 0 | 0 | 0 | 0 | OK |
| 36 | `old_woman__wave_hello` | 75 | 0 | 0 | 0 | 0 | OK |
| 37 | `old_woman__shrug` | 68 | 0 | 0 | 0 | 0 | OK |
| 38 | `old_woman__shrug_2` | 73 | 0 | 0 | 0 | 0 | OK |
| 39 | `old_woman__point_direct_traffic` | 1043 | 0 | 0 | 0 | 0 | OK - not suitable for her (traffic-cop gestures) |
| 40 | `old_woman__handshake` | 64 | 0 | 0 | 0 | 0 | OK |
| 41 | `old_woman__high_five` | 50 | 0 | 0 | 0 | 0 | OK - not suitable for her (sporty gesture) |
| 42 | `old_woman__typing_laptop` | 263 | 0 | 0 | 0 | 0 | OK |
| 43 | `old_woman__write_whiteboard` | 145 | 0 | 0 | 0 | 0 | OK |
| 44 | `old_woman__phone_answer` | 130 | 0 | 0 | 0 | 0 | OK |
| 45 | `old_woman__drink_coffee` | 277 | 0 | 0 | 0 | 0 | OK |
| 46 | `old_woman__tv_channel_surf` | 323 | 0 | 0 | 0 | 0 | OK |
| 47 | `old_woman__drive` | 314 | 0 | 0 | 0 | 0 | OK |
| 48 | `old_woman__pick_up_box` | 165 | 0 | 0 | 0 | 0 | OK |
| 49 | `old_woman__stretch_yawn` | 93 | 0 | 0 | 0 | 0 | OK |
| 50 | `old_woman__idle` | 191 | 0 | 0 | 0 | 0 | OK |
| 51 | `old_woman__idle_pacing` | 270 | 0 | 0 | 0 | 0 | OK |
| 52 | `old_woman__idle_standing` | 477 | 0 | 0 | 0 | 0 | OK |
| 53 | `old_woman__look_around` | 273 | 0 | 0 | 0 | 0 | OK |
| 54 | `old_woman__laugh` | 191 | 0 | 0 | 0 | 0 | OK |
| 55 | `old_woman__cry` | 239 | 0 | 0 | 0 | 0 | OK |
| 56 | `old_woman__argue` | 288 | 0 | 0 | 0 | 0 | OK |
| 57 | `old_woman__sad` | 1200 | 0 | 0 | 0 | 0 | OK |
| 58 | `old_woman__joy` | 667 | 0 | 0 | 0 | 0 | OK |
| 59 | `old_woman__scared` | 1200 | 0 | 0 | 0 | 0 | OK |
| 60 | `old_woman__idle_still` | 342 | 0 | 0 | 0 | 0 | OK |
| 61 | `old_woman__cheer` | 205 | 0 | 0 | 0 | 0 | OK |
| 62 | `old_woman__walk_frustrated` | 1200 | 0 | 0 | 0 | 0 | OK |
| 63 | `old_woman__walk_frustrated_2` | 1200 | 0 | 0 | 0 | 0 | OK |
| 64 | `old_woman__buy_handover` | 180 | 0 | 0 | 0 | 0 | OK |
| 65 | `old_woman__pay_handover` | 241 | 0 | 0 | 0 | 0 | OK |
| 66 | `old_woman__pass_object` | 230 | 0 | 0 | 0 | 0 | OK |
| 67 | `old_woman__binoculars` | 318 | 0 | 0 | 0 | 0 | OK |
| 68 | `old_woman__look_at_device` | 247 | 0 | 0 | 0 | 0 | OK |
| 69 | `old_woman__two_hand_work` | 360 | 0 | 0 | 0 | 0 | OK |
| 70 | `old_woman__point` | 434 | 0 | 0 | 0 | 0 | OK |
| 71 | `old_woman__quarrel` | 452 | 0 | 0 | 0 | 0 | OK |
| 72 | `old_woman__jockey_ride` | 68 | 0 | 0 | 0 | 0 | OK - not suitable for her (crouched motorbike pose) |
| 73 | `old_woman__kneel` | 203 | 0 | 0 | 0 | 0 | OK |
| 74 | `old_woman__place_object` | 284 | 0 | 0 | 0 | 0 | OK |
| 75 | `old_woman__drag_heavy` | 303 | 0 | 0 | 0 | 0 | OK - not suitable for her (heavy pulling) |
| 76 | `old_woman__sit_ground` | 562 | 0 | 0 | 0 | 0 | OK |
| 77 | `old_woman__surprised` | 368 | 0 | 0 | 0 | 0 | OK |
| 78 | `old_woman__laugh_2` | 233 | 0 | 0 | 0 | 0 | OK |
| 79 | `old_woman__dig` | 228 | 0 | 0 | 0 | 0 | OK - not suitable for her (heavy shovel work) |
| 80 | `old_woman__dig_hole` | 290 | 0 | 0 | 0 | 0 | OK - not suitable for her (heavy shovel work) |
| 81 | `old_woman__idle_stand` | 427 | 0 | 0 | 0 | 0 | OK |
| 82 | `old_woman__idle_sit` | 139 | 0 | 0 | 0 | 0 | OK |

## Licences
See `ASSETS_ROWS.md` (credit lines for every CC BY asset - required in CREDITS.md of any video that uses her):
MakeHuman/MPFB2 base, rig, skins, eyes, brows, lashes, teeth, tongue, face units (CC0); hair `elvs_50s_updo` by
Elvaerwyn (CC BY); knitted sweaters 01/02, female trousers 1, oxford shoes by Mindfront (CC BY 4.0); pencil skirt by
Elvaerwyn (CC BY); female suit, flats, ankle boots by MRT (CC0); Poly Haven chair / textures / HDRI (CC0); CMU mocap.
Assets with an AGPL header in the MakeHuman packs (e.g. `rehmanpolanski_hair_bun_brown`) were NOT used.
Built in code: glasses (gold-bronze wire, clear lenses), mug and cane (stills only).

## Rebuild
1. `python3.11 -m venv ~/bpyenv && ~/bpyenv/bin/pip install bpy==4.2.0 numpy scipy pillow`; MPFB2 + system assets +
   faceunits01 as in `assets/characters/cast/CAST_COMMON.md`; packs hair02 (CC BY), shirts02, pants02, shoes01/02,
   skirts02, suits01 from files.makehumancommunity.org/asset_packs/ - copy the used asset folders into the MPFB data dir;
   re-save `elvs_50s_updo/patsytex1.png` with Blender as `patsytex1_fixed.png` (PIL cannot read the original).
2. `recolor_old_woman.py <mpfb data> ../textures`; `build_old_woman.py -- /tmp/ow_base.blend 0.453`;
   `make_character.py -- /tmp/ow_base.blend ../old_woman.blend`.
3. `build_library.py -- old_woman.blend out.blend results.json clip,clip,...` (4 parallel workers), `merge_library.py`,
   `rescan.py`, `make_readme_table.py`.
4. Stills: `stills.py`, `hands_still.py`; videos: `mocap_test.py`, `render_library.py` (+ ffmpeg).
