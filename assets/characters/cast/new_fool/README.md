# New Fool (cast) - the RUSSIAN-video idiot ONLY

MakeHuman / MPFB2 look-alike of **The Fool** (`assets/characters/the_fool`, see UPDATES 2026-11-28 "MAKE A NEW FOOL"):
long face, big pointed nose, big ears that stick out, strong chin, brown quiff, brown eyes, natural skin, slim build,
**1.78 m** (sole to top of the quiff) - but smooth, realistic and with a working face rig.
Use him ONLY as the idiot in the Russian-accent idiot videos. The regular idiot videos use `cast/lead_man`.

`compare.png` = The Fool (top, the owner-approved smoothed Fool model with brown hair + natural skin) next to the New
Fool (bottom): head front / 3-4 / side + body front / 3-4 / side, same studio, same cameras.

## Files
| file | what |
|---|---|
| `new_fool.blend` | the character: `NewFool.rig` (armature) + `NewFool` (body) + eyes, brows, lashes, teeth, tongue, hair (`short02` shell + quiff as the dark base, ~118k Cycles strands `NewFool.hairstrands` on the Head bone), 3 outfits. Textures in `textures/` (relative paths). |
| `new_fool_mocap_library.blend` | 82 actions `new_fool__<clip>` (all 80 clips of `mocap/clips.csv` + `idle_stand`, `idle_sit`) + the props each clip was fitted to (`props__<clip>` collections, hidden) |
| `LIBRARY.md` | per clip: CMU take, section, frames, every check result, OK / BROKEN + reason |
| `LIBRARY_VERIFY.json` | the raw final scan numbers per clip |
| `turnaround.png`, `outfits.png`, `expressions.png`, `hands.png`, `compare.png` | stills (CAST_TASK) |
| `stills/` | every still at full size (face close-ups at 1080x1920) |
| `mocap_test.mp4` | 6 s: walk, sit down on a chair, seated wave, smile, blink |
| `mocap_library.mp4` | 0.8 s (the busiest part) of every library clip, 288x512; clip order + timecodes in `LIBRARY_ORDER.txt` (no text on screen). Rendered before the strand hair was added - it is for checking motion. |
| `QA_REPORT.md` | scans + the independent review |
| `ASSETS_ROWS.md` | licence rows for assets/ASSETS.md |
| `scripts/` | everything needed to rebuild (see "Rebuild") |
| `props/` | Poly Haven CC0 chair + jug used in the tests |

## Use in a video
```python
import bpy, sys
sys.path.insert(0, "<repo>/assets/characters/cast/new_fool/scripts"); sys.path.insert(0, "<repo>/mocap")
# 1. append the character
with bpy.data.libraries.load("<repo>/assets/characters/cast/new_fool/new_fool.blend") as (src, dst):
    dst.objects = [n for n in src.objects if n.startswith("NewFool")]
for o in dst.objects:
    if o.name != "NewFool.checkbody": bpy.context.scene.collection.objects.link(o)
rig = bpy.data.objects["NewFool.rig"]
import look_fool; look_fool.set_outfit(rig, "fool")        # "fool" | "tee" | "guard"
# 2a. a ready library clip (already cleaned + checked)
with bpy.data.libraries.load(".../new_fool_mocap_library.blend") as (src, dst):
    dst.actions = ["new_fool__walk", "new_fool__idle_stand"]
rig.animation_data_create(); rig.animation_data.action = bpy.data.actions["new_fool__walk"]   # NLA strips to chain
# 2b. or your own sequence through the SAME cleaning pipeline
import mocap, lib_tools
seq = mocap.Sequence(30); seq.add("walk", start=0.5, end=3.0); seq.add("wave_hello", blend=0.4)
res = lib_tools.apply_clean(rig, seq)          # smoothing, level head, planted feet, wrist/knee/elbow limits
# 3. face (smooth 0..1 controls, keyable)
import face_ctl
face_ctl.key_track(rig, [(0.0, "neutral"), (1.2, "neutral"), (1.5, "shock"), (2.6, "shock"), (3.0, "smile")])
face_ctl.blink(rig, 40)
```
Library actions start at frame 1 at the origin facing -Y (root motion in the Hips location). Move/turn the rig object
to place them. Clips that use a seat / steps / rung have the fitted helper blocks in `props__<clip>`: use their position
and height for the real set piece (a real chair model, never the blocks in a final render).

## Rig
- MPFB2 **"default"** rig (163 bones): body bones renamed to Mixamo names (Hips, Spine, Spine1, Spine2, Neck, Head,
  LeftArm, LeftForeArm, LeftHand, LeftUpLeg, LeftLeg, LeftFoot ...) so `mocap/mocap.py` maps it; MakeHuman twist bones
  (`upperarm02`, `lowerarm02`, `upperleg02`, `lowerleg02`) follow their limbs.
- **Fingers**: 3 joints per finger + thumb (`LeftHandIndex1..3`, `LeftHandThumb1..3` ...). Local +X rotation curls toward
  the palm. Auto-grip: `scripts/grip.py` (`grip.autogrip(rig, "Right", [obj])`) curls each joint until it touches.
- **Joint limits (CLAUDE 10.2)**: a `Limit Rotation` constraint ("Limit 10.2", local space) on every spine, neck, head,
  clavicle, elbow, forearm-twist, wrist, finger, knee and ankle bone (`scripts/joint_limits.py`). The axis and sign of each
  hinge are measured from the rest pose (MakeHuman rest elbows are bent 47 deg): elbows 0..145 deg, knees 0..140 deg,
  never more than 5 deg backward; wrists 80 down / 70 up / 20-30 sideways; fingers curl 0..105 deg toward the palm, max
  15 deg back. Non-hinge axes are widened only to what the clean CMU library uses (so they never cut real motion).
  **Shoulders and hips (ball joints) have no Euler box**: an Euler limit on a 3-axis joint flips the arm/leg where the
  Euler angle wraps (it made a 15 deg arm jerk in idle_standing). They are protected by the clean mocap + the anatomical
  scan instead.
- Retarget-time limits (`lib_tools.apply_clean`): elbows/knees clamped to 0..143/138 deg and never backward, wrists to
  the 10.2 flex/deviation limits, hand twist +-35 deg relative to the forearm.

## Face (`scripts/face_ctl.py`)
Custom properties `fc_<control>` on `NewFool.rig`, 0..1 (look_x / look_y -1..1), keyable, wired by drivers to the
MakeHuman face pose units (bones) + ARKit face-unit shape keys (body, brows, lashes, teeth, tongue). Drivers are simple
expressions (no Python), so they work with auto-run scripts off. Every control at 1.0 is already a SUBTLE human amount
(UPDATES 2026-11-28: mouth opens <= ~2 cm, lips stay closed at rest, nothing pokes through).

Controls: `blink_L, blink_R, squint, eye_wide, brow_up, brow_down, brow_inner_up, smile, frown, jaw_open, mouth_O,
cheek_up, cheek_puff, sneer, lips_press, vis_AA, vis_EE, vis_OO, vis_FV, vis_MBP (visemes), look_x, look_y`.
Presets (`face_ctl.PRESETS`): `neutral, smile, big_smile, grin, shock, sad, angry, disgusted, blink, talk_open,
talk_mid, talk_O, look_left, look_right, confused`.
```python
face_ctl.pose(rig, "smile")                 # pose now
face_ctl.pose(rig, smile=0.4, brow_up=0.3)  # or any mix
face_ctl.key(rig, frame, "shock")            # key (Bezier, eased)
face_ctl.blink(rig, frame, "smile")          # 4-frame blink on top of an expression
```
After `mocap.apply` (not `lib_tools.apply_clean`, which already does it) strip the face-bone keys:
`pose_cast.strip_fcurves(rig, face_ctl.face_bones())`.

## Outfits (`look_fool.set_outfit(rig, name)`)
| name | look | meshes |
|---|---|---|
| `fool` | The Fool's outfit look-alike: open light-denim-blue jacket with a light-grey wool collar/lapels, olive tee, dark grey jeans, tan sneakers | `NewFool.male_casualsuit05`, `NewFool.shoes02` |
| `tee` | plain olive tee (logo removed), mid-blue jeans, blue sneakers | `NewFool.male_casualsuit04`, `NewFool.shoes06` |
| `guard` | museum-guard style: grey-blue shirt, charcoal trousers, black belt, black shoes | `NewFool.male_casualsuit01`, `NewFool.shoes04` |
Only the chosen outfit is visible/renderable; the body under it is masked with MakeHuman's delete groups, so skin can't
poke through. No logos or text (MakeHuman logo, stripes and trims removed in `scripts/recolor_fool.py`).

## Height / proportions
1.78 m sole to top of hair (The Fool: 1.78 m); eyes at 1.63 m; normal adult proportions (~7.5 heads), slim.
Face shape = MakeHuman modifier targets in `scripts/fool_targets.json` (long oval face, longer nose with a slight hump,
bigger ears set out from the head, prominent longer chin, slightly bigger eyes, wider mouth, hollow cheeks) + the hair
quiff (`scripts/hair_quiff.py`: front hair swept up and forward) + strand hair combed over it (`scripts/hair_strands.py`; Cycles only - in EEVEE/solid only the shell shows).

## Mocap library
All 80 clips of `mocap/clips.csv` + `idle_stand` (CMU 113_21 standing still at 0.85x with blinks every 2-6 s) and
`idle_sit` (the calm seated start of CMU 111_09 at 0.55x, played forward then back so it loops, with blinks).
Pipeline (`scripts/lib_tools.py`, `scripts/lib_build.py`), per clip:
1. `mocap.retarget` (mocap.py is not modified), character's own proportions;
2. Gaussian smoothing of every bone (hands/forearms/neck a bit more), sideways spine/neck/head lean removed (owner rule:
   head level) except for falls/lying/drunk clips;
3. `mocap.fix_arms` (re-smoothed), `mocap.foot_plant`, then the legs re-solved with a stable knee pole (pelvis forward)
   and a soft leg limit, the sole of the shoe placed exactly ON the floor/step during every contact, swing feet never
   below the floor, legs kept apart, single-frame knee pops removed;
4. elbow/knee/wrist/hand-twist clamps, final arm push-out of the torso;
5. actions written with an exact matrix->quaternion conversion (`mocap.mat_to_quat` loses ~0.1-0.2 deg -> mm buzz);
6. props fitted to the motion: chair (`mocap.fit_chair`), ladder (`mocap.fit_ladder`), steps / stool rung (blocks under
   the raised contacts); swing feet lifted over steps; hands lifted out of props (`mocap.fix_hands`);
7. falls / lying clips: no foot planting (feet slide on the floor naturally), hips lifted so nothing is below the floor;
8. checks (below). Up to 3 attempts with more smoothing; the best attempt is kept.

**Final checks** (`scripts/lib_verify.py`, on the final rig with its constraints, every frame, evaluated pose):
`mocap.check` (floor, props, self-intersection capsules - re-checked on the real mesh, knees/elbows), jitter scan
(UPDATES 2026-11-29: rotation acceleration > 2 deg/frame^2 on head/spine/shoulders/arms/hands, and a +/-/+ buzz > 2 mm or
> 2 deg on every bone), CLAUDE 10.2 anatomical joint scan, feet (planted sole within +-1 cm of the floor, slide < 1 cm;
contacts re-detected from the played motion).

See `LIBRARY.md` for every clip. **BROKEN (minor)** clips are usable in most shots (the reason says what to avoid, e.g.
don't frame the feet in close-up during a pivot); **BROKEN** clips should not be used as-is.

## mocap.py notes (patches kept in this folder, mocap.py untouched)
- `mocap.mat_to_quat` (copysign formula) is imprecise near small quaternion components: `lib_tools.write_action_exact`
  temporarily swaps in an exact conversion. Worth fixing in mocap.py for everyone.
- `mocap.foot_plant` knee pole = knee - mid(hip, ankle) is noise for a straight leg (standing clips -> knee pops):
  `lib_tools.stable_legs` re-solves the legs.
- `mocap.fix_floor` / `fix_hands` rewrite the whole action with `write_action` (undoing any later cleaning):
  `lib_tools.fix_floor_keys` / `fix_hands_exact`.
- `mocap.check`/`fit_chair` read mesh vertex counts from mesh data: MakeHuman bodies are masked + subdivided, so
  `lib_tools.check_mode(rig)` makes a real (deleted-vertex) copy `NewFool.checkbody` for the checks.

## Rebuild
1. `python3.11 -m venv ~/bpyenv && ~/bpyenv/bin/pip install bpy==4.2.0 numpy scipy pillow`
2. MPFB2: zip `src/mpfb` of github.com/makehumancommunity/mpfb2, `bpy.ops.extensions.package_install_files(repo='user_default', filepath=...)`;
   unzip `makehuman_system_assets_cc0.zip` + `faceunits01.zip` (files.makehumancommunity.org) into
   `~/.config/blender/4.2/extensions/.user/user_default/mpfb/data`.
3. `scripts/recolor_fool.py <mpfb data> textures` -> `scripts/build_new_fool.py -- work/nf_base.blend` ->
   `scripts/lib_stats.py` (observed ranges, 3 workers) -> `scripts/finalize.py -- work/nf_base.blend work/nf_final.blend work/observed.json`
   -> save as `new_fool.blend` + `scripts/fix_paths.py` -> `scripts/lib_build.py` (3 workers) -> `scripts/lib_merge.py`
   -> `scripts/lib_verify.py` -> `scripts/make_library_table.py`.
4. Hair strands are made by `finalize.py` (`hair_strands.build`). Stills/videos: `scripts/stills.py` (turnaround, outfits, compare, faces), `scripts/ref_render.py` (The Fool),
   `scripts/hands.py`, `scripts/render_test.py`, `scripts/render_library.py`, `scripts/montage.py`.

## Licences / credits
| part | source | licence |
|---|---|---|
| base mesh, modifier targets, rig + weights, skin (young_caucasian_male), eyes, brows, lashes, teeth, tongue, hair short02, clothes male_casualsuit01/04/05, shoes02/04/06 | MakeHuman system assets / MPFB2 | CC0 |
| ARKit face units | MakeHuman faceunits01 pack | CC0 |
| face pose units (`face/`) | MakeHuman 1.x data | CC0 |
| leather_white (skin micro detail), studio_small_09 HDRI | Poly Haven | CC0 |
| dining_chair_02 (`props/`, used in mocap_test), jug_01 (`props/`, kept, not used in the final stills) | Poly Haven | CC0 |
| motion | CMU Graphics Lab Motion Capture Database | free for commercial use |

Credit line for every video that uses the library: `Motion capture: CMU Graphics Lab Motion Capture Database
(mocap.cs.cmu.edu), created with funding from NSF EIA-0196217.` The character itself needs no credit line (all CC0).
Modified: outfits recoloured (logos/stripes removed), face shaped to resemble The Fool (MakeHuman targets), hair quiff,
skin/eye materials, face drivers, joint limits.
