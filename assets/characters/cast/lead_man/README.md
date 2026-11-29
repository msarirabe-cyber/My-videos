# lead_man - regular-video idiot / main man

Reusable, face-rigged MakeHuman (MPFB2) character, a look-alike of **Cool Man** (`assets/characters/cool_man`):
young East-Asian man, short dark side-swept hair, black glasses, slim build, **1.75 m** (soles to top of hair, rest pose).
Use him for the idiot / main man in every regular (normal-narrator) video. (Russian videos use `cast/new_fool`.)

| File | What |
|---|---|
| `lead_man.blend` | the character: `LeadMan.rig` (armature) + meshes `LeadMan*`, textures packed, + the two tested idles (`lead_man__idle_stand`, `lead_man__idle_sit`) |
| `lead_man_mocap_library.blend` | every clip of `mocap/clips.csv` retargeted, cleaned and checked: actions `lead_man__<clip>` (+ `lead_man__<clip>__props` collections with the fitted chair / stool / ladder / steps) |
| `turnaround.png` | front / 3-4 / side / back, hoodie outfit, CMU idle pose |
| `outfits.png` | each outfit front / back / side (rows: hoodie, jacket, tee) |
| `expressions.png` | neutral, smile, big smile, shock / sad, angry, disgusted, blink / talk (open), mouth O, look left, look right |
| `face_test/` | the UPDATES 2026-11-28 face test: 1080x1920 close-ups (neutral, talk open, blink, smile, shock, sad) + `face_open_close_3s.mp4` |
| `hands.png` | relaxed, fist, pointing / cup grip, handle grip, handshake with the copcar Officer |
| `compare.png` | original Cool Man (left of each pair) vs lead_man: front, 3-4, side (full body + head) |
| `mocap_test.mp4` | 6 s: walk -> wave hello (smile, blink) -> sit down on a chair |
| `mocap_library.mp4` | ~1 s of every library action in clips.csv order, then idle_stand, idle_sit (no on-screen text; order = table below) |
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
   foot planting (`scripts/mocap_patch.py`, a wrapper - mocap.py is unchanged).
2. Props: chair / stool (`mocap.fit_chair`), ladder (`mocap.fit_ladder`), steps (`scripts/fit_steps.py`), then
   `mocap.fix_floor`, `mocap.fix_hands`.
3. Head level: sideways lean removed from spine/neck/head (`pose_util.upright`); face + finger curves stripped.
4. Joint-limit pre-clamp (see above).
5. Mesh-based grounding: the planted soles are measured on the real shoe mesh; the hips move vertically so the
   planted sole touches the floor (`ground_hips`), then two-bone leg IK moves each planted foot straight up/down onto
   the floor (`plant_soles`).
6. Smoothing: a light pass (sigma 1) on everything but the legs, then extra passes only on the limb chains that still
   fail the jitter scan; re-clamp; final mesh floor fix (`floor_fix`).
7. Checks: `mocap.check` (floor, props, self-intersection, joints) + `scripts/scans.py` on the EVALUATED pose (with the
   constraints): jitter, floor, planted-foot float, planted-foot slide, constraint clamp size.

Scan rules (UPDATES 2026-11-29 scan 1/7, as implemented):
- **Jitter** = deviation from the local smooth path (7-frame cubic Savitzky-Golay): position > 2 mm on hips / spine /
  neck / head; rotation 2nd difference > 2 deg/frame^2 on every watched bone (hips, spine, neck, head, shoulders, arms,
  forearms, hands, thighs, shins, feet). Fast hand swings legitimately leave a 7-frame cubic by a few mm, so arms/hands
  are judged by rotation.
- **Feet**: a planted sole (mocap contact, ground level) must be 0-1 cm above the floor - the first/last 4 frames of a
  contact are the planting ease-in/out (heel landing, toe-off) and are not counted; slide = movement of the stillest
  touching sole vertex (a rolling foot always has one), summed over the contact, must be <= 1 cm.
- **Floor**: no vertex of any visible mesh more than 1 cm under the floor.

CLIP_TABLE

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
