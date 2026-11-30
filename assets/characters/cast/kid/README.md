# cast/kid - 8-year-old boy (MakeHuman / MPFB2, face rig, 3 outfits, 80-clip mocap library)

A reusable child character for every video. Built with **MPFB2** (MakeHuman for Blender) from CC0 assets only.

| | |
|---|---|
| Files | `kid.blend` (character, outfits, materials, joint limits, idles), `kid_mocap_library_1.blend` + `kid_mocap_library_2.blend` (all `kid__<clip>` actions), `textures/`, `face/`, `scripts/` |
| Objects | `Kid` (body), `Kid.rig` (armature), `Kid.high-poly` (eyes), `Kid.eyebrow010`, `Kid.eyelashes01`, `Kid.teeth_base`, `Kid.tongue01`, `Kid.short02` (hair), outfits in collections `Outfit_*` |
| Height | **1.28 m** barefoot (soles to top of skull), ~1.30 m with shoes, ~1.31 m to the top of the hair |
| Proportions | MakeHuman AGE macro 0.131 (= 8 years): big head (about 6 head-heights), short limbs, child face. Not a scaled adult (only a 0.3 % uniform scale on top of the macros). |
| Look | light skin (MakeHuman young caucasian skin, warmed, no make-up), brown eyes, medium-brown short side-swept hair, natural brows, short lashes |

## Outfits (separate, swappable meshes - no logos, no text)
| key | collection | what | shoes |
|---|---|---|---|
| `tee_jeans` (default) | `Outfit_tee_jeans` | plain red tee + jeans (replaced the first tee + denim-shorts version: the only CC0 shorts were hot-pants length - not right for an 8-year-old, reviewer 1) | blue sneakers + white socks |
| `hoodie_jeans` | `Outfit_hoodie_jeans` | plain green long-sleeve sweatshirt + jeans (no hood mesh exists in the CC0 packs - a sweatshirt is the closest) | grey sneakers |
| `school` | `Outfit_school` | light-blue collared school shirt + navy school trousers (no CC0 polo mesh exists - a collared shirt is the closest) | black school shoes |

Switch with `look_kid.set_outfit(rig, "school")` (hides the other outfits AND switches the body's MakeHuman delete-masks so no skin pokes through).
All soles were levelled to one height so every outfit stands exactly on the floor. Clothes were pushed 4 mm off the skin in the
rest pose (`build_kid.py`) - no body through the clothes.

## Rig
- MPFB **default** rig (163 bones) with face bones; body bones renamed to Mixamo names (Hips, Spine, LeftArm, LeftHandIndex1 ...)
  so `mocap/mocap.py` maps them. MakeHuman twist bones (upperarm02, lowerarm02, upperleg02, lowerleg02) follow their limbs.
- **Fingers**: full 3-joint fingers + thumb on both hands (`LeftHandIndex1..3` ... `RightHandThumb1..3`) + metacarpals.
  +local X curls toward the palm; palm = -X (right hand) / +X (left hand). Ready for the auto-grip (`scripts/grip.py`, finger
  radii scaled 0.72 for a child - see `hands.png`).
- **Joint limits**: a `JointLimit` Limit Rotation constraint (LOCAL, euler YZX) on every body joint, from CLAUDE.md 10.2
  (`scripts/rig_kid.py`). Axes/signs found by forward-kinematics tests; hinge ranges shifted by the MakeHuman rest bend
  (rest knee ~10 deg, rest elbow ~49 deg already bent) so "max 5 deg past straight" is exact. Spine/neck limits are per bone
  (CMU drives Spine/Spine1/Spine2 and Neck/Head). The same limits are baked into every stored action, so the constraints
  only act as a safety net for later edits. Table stored on the rig: `rig["joint_limits"]`.

## Face (smooth 0-1 controls)  - `scripts/face_kid.py`
MakeHuman face pose units on the face bones + 52 ARKit shape keys (body, brows, lashes, hair follow). Every control at 1.0 is
already a natural human maximum (about 30-60 % of the raw rig, mouth opens <= ~1.5 cm on the child).
```python
import face_kid as F
F.set_controls(rig, {"smile": 0.8, "look_x": -0.5})      # any mix, 0..1 each
F.key_controls(rig, frame, {"brow_up": 1, "mouth_open": 0.6})
F.set_expression(rig, "shock")                            # presets
F.key_blink(rig, frame);  F.key_talk(rig, f0, f1);  F.ease_all(rig)
```
Controls: `blink` `blink_L` `blink_R` `squint` `eyes_wide` `brow_up` `brow_down` `brow_inner_up` `smile` `smile_open` `frown`
`press` `mouth_open` `O` `cheeks_up` `sneer` visemes `AA` `EE` `OO` `FV` `MBP`, eye direction `look_x` (-1 right..+1 left)
`look_y` (-1 down..+1 up) / `look_left` `look_right` `look_up` `look_down`.
Presets: neutral, smile, big_smile, shock, sad, angry, disgusted, blink, talk_open, look_left, look_right.
Blink = eyelid bone units only (closes fully, eased over ~5 frames). Lips rest gently closed (mouthClose 0.15 when the jaw is shut).
After `mocap.apply`, delete the face-bone curves before keying expressions (the library actions already have none).

## Mocap library
Every clip in `mocap/clips.csv` (80) + `kid__idle_stand` + `kid__idle_sit`, saved as actions `kid__<clip>` (fake user) in
`kid_mocap_library_1.blend` / `_2.blend` (`kid.blend` holds the two idles). Pipeline per clip (`scripts/library.py`):
1. `mocap.apply` with the kid patches (`scripts/mocap_patch.py`, see below) - hips translation scaled by the kid's leg length.
2. Before foot planting: quaternion smoothing (sigma 1.2 fr), hand twist moved into the forearm (anatomy: the wrist can't
   twist), joint limits baked, arms kept out of the body (fix_arms up to 60 deg), narrow child legs kept apart (fix_legs).
3. Foot planting (mocap.py) + kid sole passes: planted soles lowered onto the floor, heel/toe pitched (inside ankle limits) so
   no sole goes under the floor, touching sole points pinned (yaw + shift), all inside the ankle limits.
4. Upright spine/neck/head (no sideways lean), local-space smoothing of pelvis/spine/arms/head (sigma 1.6; automatic retries
   with 2.4 / 3.2 if the shake scan finds anything), legs re-solved onto the planted ankles.
5. Props fitted to the motion and stored on the action (`act["props"]` JSON: name, centre, size, yaw): chair (sit clips,
   seat height for the kid ~0.27 m), stool, ladder, steps. Rebuild them from that list when you use the clip.
6. Fingers: one relaxed pose (mocap has no finger data). No face keys (idles: eyelid blinks only).
7. Joint limits baked again (`rig_kid.clamp_action`), `mocap.check` (obstacles = the fitted props), and the kid scans on
   EVERY frame (`scripts/scan_kid.py`): shake (zig-zag acceleration > 2 deg or 2 mm /frame^2 on head, neck, spine,
   shoulders, arms, hands, hips), joint limits incl. wrists/fingers (0.5 deg tolerance), knees bend forward only, elbows
   <= 150 deg, sideways head lean <= 10 deg, shoe soles never > 1 cm under the floor, planted feet hovering > 1 cm, foot slide
   (horizontal move of a sole point that stays on the floor).

Using a clip on the kid in a video:
```python
act = bpy.data.actions["kid__walk"]        # append from kid_mocap_library_*.blend
rig.animation_data_create(); rig.animation_data.action = act   # in place, facing -Y, starting at (0, 0)
# or re-run the pipeline at any position/heading with scripts/library.py's run_clip(...)
```

### mocap.py patch needed (kid; in `scripts/mocap_patch.py`, shared file NOT edited)
1. `leg_ik` takes its knee pole from the current knee offset; on a nearly straight leg that flips the knee BACKWARDS (30+ deg on
   wave_hello/handshake on the narrow-hipped child). Patch: pole = the thigh's own kneecap direction.
2. `vertex_parts` labels the original vertices, but MakeHuman bodies have MASK modifiers (helpers, clothes delete groups) ->
   label and point arrays of different length (fit_chair crash) - and it picked the MPFB 'Left'/'Right'/'Mid' side groups as
   body parts. Patch: label only kept vertices, by deform (bone) groups only.

### Clip table
CLIP_TABLE

## Stills / videos
- `turnaround.png` - each outfit: front, 3/4, side, back (idle pose, never T-pose). `outfits/` - the single views.
- `expressions.png` - neutral, smile, big smile, shock, sad, angry, disgusted, blink, talk (mouth open), look left, look right.
- `hands.png` - relaxed, fist, pointing, cup grip, handle grip, handshake with an adult stand-in (mh_cast Officer).
- `mocap_test.mp4` - walk -> sit down on a fitted chair -> stand up -> wave, smile and blinks.
- `mocap_library.mp4` - ~1.2 s of every action (busiest part of each clip), order and start times in the table above. No text.

## Rebuild
1. `python3.11 -m venv ~/bpyenv && ~/bpyenv/bin/pip install bpy==4.2.0 numpy scipy pillow`
2. MPFB2: `git clone github.com/makehumancommunity/mpfb2`, zip `src/mpfb`, install with
   `bpy.ops.extensions.package_install_files(repo='user_default', filepath=...)`; unzip `makehuman_system_assets_cc0.zip` and
   `faceunits01.zip` into `~/.config/blender/4.2/extensions/.user/user_default/mpfb/data`.
3. `build_kid.py kid0.blend` -> `garment_masks.py -- kid0.blend textures` -> `recolor_kid.py <mpfb data> textures` ->
   `library.py -- kid0.blend shard.blend shard.json <clips>` (4 shards in parallel) -> `assemble_kid.py` ->
   `stills_kid.py`, `hands_kid.py`, `video_kid.py`.

## Licences
See `ASSETS_ROWS.md`. Everything is CC0 (MakeHuman system assets, faceunits01, MakeHuman face pose units, Poly Haven
leather_white + studio_small_09 HDRI) plus CMU motion capture
("Motion capture: CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), created with funding from NSF EIA-0196217.").
Modified: child age/height, clothes recoloured (MakeHuman logos, trims and stripes removed), skin warmed, eye/lash shaders,
face controls, joint limits, shoe soles levelled, clothes pushed off the skin.
