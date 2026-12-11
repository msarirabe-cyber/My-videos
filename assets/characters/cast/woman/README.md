# cast/woman - adult woman / extras (reusable, face-rigged)

Woman, about 30, **1.66 m** (soles to top of the hair in her sneakers; 1.64 m barefoot), normal female proportions
(crotch at half height, ~7.5 heads), shoulder-length brown hair with a centre parting, brown eyes.
Built with **MPFB2 / MakeHuman (CC0)**, smooth realistic skin, rim-lit test renders.

## Files
| file | what |
|---|---|
| `woman.blend` | the character: `Woman` (body), `Woman.rig` (armature), hair, eyes, brows, lashes, teeth, tongue, 3 outfits, Limit Rotation joint limits, actions `woman__idle_stand` + `woman__idle_sit` |
| `woman_mocap_library.blend` | the whole mocap library as Actions `woman__<clip>` (fake users) - append the ones you need |
| `turnaround.png` | front / 3-4 / side / back in the calm standing idle (casual outfit) |
| `outfits.png` | every outfit, front + back |
| `expressions.png` | neutral, smile, big smile, shock, sad, angry, disgusted, blink, talk (AA), talk (O), look left, look right, side, back of the head |
| `hands.png` | relaxed hand, fist, pointing, cup grip, handle grip, handshake |
| `mocap_test.mp4` | wave hello with a smile -> sit down on a chair -> stand up -> walk away, blinks (540x960, 6.3 s); contact sheet `stills/mocap_test_contact.jpg`. Known: the CMU 'wave hello' reads as a hand to the forehead, right foot slides 3.25 cm while sitting down |
| `mocap_library.mp4` | ~1 s (the most active second) of every action, idles first then csv order, 288x512 fast review render - start times in `library_video_index.json`; contact sheet `stills/mocap_library_contact.jpg`. Rendered before the final shoe fix (soles may look slightly lifted, socks visible at the shins) |
| `library_report.json` | every scan number per action |
| `QA_REPORT.md` | scan tables + the independent review |
| `scripts/` | everything needed to rebuild (see Rebuild) |

## Use
```python
import bpy, sys
sys.path.insert(0, "assets/characters/cast/woman/scripts")
bpy.ops.wm.append(directory="assets/characters/cast/woman/woman.blend/Collection/", filename="Collection")  # or link/append the objects
import outfits, expressions as X
rig = bpy.data.objects["Woman.rig"]
outfits.set_outfit(rig, "work")                      # casual | work | jacket  (one visible at a time)
with bpy.data.libraries.load("assets/characters/cast/woman/woman_mocap_library.blend") as (src, dst):
    dst.actions = ["woman__walk", "woman__wave_hello"]
rig.animation_data_create(); rig.animation_data.action = bpy.data.actions["woman__walk"]   # starts at frame 1, faces -Y
X.key(rig, {"smile": 0.7}, frame=20); X.blink(rig, 40); X.talk(rig, 50, 90)
```
- Actions start at frame 1, character starts at the origin facing -Y. Move/turn the **rig object** to place her.
  For new combinations of clips use `mocap.Sequence` + `mocap.apply` and then `scripts/pipeline.py`
  (`pipeline.install(); pipeline.process(rig, res, name, r)`) - the same clean-up chain the library used.
- Face keys go into the same action (face bones) - the library actions contain no face or finger keys except the
  relaxed hand from mocap.py; use `grip.autogrip(rig, "Right", [obj])` for holding things.
- Seated / ladder actions store the box sizes they were checked against in `action["prop_boxes"]`
  (location xyz + size xyz, metres, character at the origin). Put a real chair there.

## Outfits (separate meshes, swap with `outfits.set_outfit`)
| name | pieces | look |
|---|---|---|
| casual | `Woman.female_casualsuit01` + `Woman.shoes05` | plain dusty-rose tee, blue jeans, white sneakers |
| work | `Woman.male_casualsuit01` + `Woman.shoes04` | pale-blue button blouse, charcoal trousers, black belt, black shoes |
| jacket | `Woman.male_casualsuit05` + `Woman.shoes03` | camel casual jacket, blue jeans, dark ankle boots |
No logos or text (the MakeHuman logo, stripes, labels and url were removed in `recolor_woman.py`). Each outfit has its
own body-mask modifier (hides the skin under the clothes) - `set_outfit` switches those too.

## Face (`scripts/expressions.py`) - every control is a smooth 0..1 slider
blink, blink_L, blink_R, brows_up, brows_down, brows_inner_up, smile, frown, mouth_open, jaw_open, viseme_AA,
viseme_EE, viseme_O, viseme_OO, viseme_FV, viseme_MBP, lips_press, cheeks_up, cheek_puff, sneer, eyes_wide, squint,
look_left, look_right, look_up, look_down.
Value 1.0 is already a subtle, human amount (about 40-60 % of the raw MakeHuman/ARKit range, UPDATES 2026-11-28);
controls add up and blend linearly (bone units by quaternion slerp, ARKit shape keys linearly). The lips close
gently whenever the jaw is not opened. Presets: neutral, smile, big_smile, shock, sad, angry, disgusted, blink, talk,
talk_O, talk_EE, look_left, look_right, warm_smile. Helpers: `X.key`, `X.blink` (4-frame eased blink), `X.talk`
(viseme chatter, mouth opens <= ~1.5 cm).
Layers: MakeHuman face pose units on the face bones (jaw, lids, brows, lips, cheeks, eyes) + 52 ARKit shape keys.

## Hands
Full MakeHuman finger bones: thumb + 4 fingers x 3 joints each (+ metacarpals), names `LeftHandIndex1..3` etc.
+local X curls a finger toward the palm. `scripts/grip.py` = the UPDATES auto-grip (each joint curls until its
phalanx touches the object, <= 2.5 mm). `pose_cast.relax_hands` = relaxed curl (pinky most).

## Body rig and joint limits
MPFB "default" rig (163 bones), body bones renamed to Mixamo names (Hips, Spine, LeftArm ...) so `mocap/mocap.py`
maps them. Every body joint carries a **Limit Rotation** constraint ("CLAUDE 10.2 limits", local space) built by
`scripts/limits.py` from CLAUDE.md 10.2: hips, knees (hinge, max 5 deg past straight), ankles, shoulders, elbows
(hinge), wrists (80 down / 70 up / 20 thumb-side / 30 pinky-side), clavicles, every finger joint (curl to the palm
only, max 15 deg back) and the spine / neck chains (per-bone shares of the whole-chain limits).
Deviation (documented): ankle toes-up limit is 26 deg instead of 20 deg - 20 deg is the active range, but with weight on the
foot (sitting with the feet under the knees, squatting, kneeling) the ankle needs ~25 deg or the toe of the shoe goes
into the floor. (All joint limits are axis angles relative to the rest pose, using the constraint's own Euler order.)

## STATUS (read first) - independent review round 3: FAIL for general reuse; usable for limited shots
- Mocap library: **67 of 80 clips pass every scan EXCEPT the hovering-foot scan; only 10 of 80 also pass that one**
  (feet ~1-2 cm above the floor in most clips, up to 6 cm on some frames - see KNOWN ISSUE below and the table column).
- Idles: grounded, but the feet SLIDE (stand: ~16 cm over 10 s, sit: ~7-11 cm over 8 s) - BROKEN for long holds.
- Use her for: front / 3-4 shots waist-up (face close-ups: neutral, smile, big smile, sad, angry, disgusted, blink, look,
  mostly-closed-mouth talk), casual or work outfit, short holds, cup / handle grips.
- Do NOT use (yet): shots from behind or in profile at close range (hair reads as flat cards), open-mouth close-ups
  (teeth only visible at one corner), handshake / fist / wave close-ups, the jacket from behind (dark gaps at the
  armpits), long full-body holds showing the feet without per-shot grounding + slide check.

## Mocap library - 67 of 80 clips pass every scan except foot hover
All 80 clips of `mocap/clips.csv` retargeted with `mocap/mocap.py` (CMU, free for any use), long takes cut to their
first 12 s (they say "use a section"; re-retarget other sections with mocap.apply + pipeline.py). Per clip
(`scripts/build_library.py`, the shared chain is `scripts/pipeline.py`):
1. mocap.apply - character's own proportions, foot planting, arms pushed out of the torso;
   **smoothing before foot planting** (Gaussian, 1 frame) so planted feet stay locked.
2. Chair (seated clips) / ladder fitted with mocap.fit_chair / fit_ladder, hands lifted out of props (fix_hands),
   lying/falling clips lifted out of the floor (fix_floor).
3. Sideways lean of spine/neck/head removed (head level; not on lying/falling clips).
4. Arms swung clear of her (wider) hips/thighs on the final pose (mocap.fix_arms, up to 45 deg).
5. Slow foot drags turned into small lifted shuffle steps (leg IK, 2-3 cm).
6. Toe/heel floor contact fixed at the ankle (shoe never below the floor).
7. Vibration loop: any bone that still shakes gets extra smoothing (upper body: whole chain; legs: only around the
   shaky frames so planted feet stay put).
8. Source glitches at the start/end of a take (a bone turning > 40 deg in one frame) trimmed; a few bad frames only at
   the very start/end are cropped.
9. Key reduction (linear keys, max error ~0.05 deg).
10. **Final scans on exactly what is saved** (Limit Rotation constraints active):
    mocap.check on the final pose (floor penetration > 1 cm, props > 2 cm, self-intersection capsules, knees/elbows
    bending backwards), joint-limit scan (every limited joint, every frame, 2 deg tolerance), jitter scan (UPDATES
    2026-11-29 numbers: 2 mm / 2 deg on head, neck, spine, shoulders, hands; 4 deg on the limbs - counted as shaking
    when the motion zig-zags around its smooth path on >= 4 consecutive frames; the raw acceleration numbers of the
    UPDATES metric are also stored per bone), foot slide (any shoe vertex that stays on the floor >= 4 frames may
    travel < 1 cm).
The `woman__idle_stand` / `woman__idle_sit` rows come first.

**KNOWN ISSUE - feet hover in the library clips.** The retargeted CMU feet sit ~1-2 cm above the floor while planted
(a "hovering still foot" scan was added after review round 2: 70 of 80 clips have such frames, see the table). Grounding
the whole library was tried and reverted: lowering the body exposes the swing foot skimming the floor (toe scuffs =
slides) on walks/runs. Per shot: call `libtools.ground(rig, action, f0, f1)` (whole body down so the planted shoe rests
on the floor; good for standing / talking / gesturing shots) and re-run `libtools.foot_slide`; for walks keep the hover
or lift the swing foot (`libtools.lift_drags`). The two idles ARE grounded (0 hovering frames).

| action | frames (30 fps) | mocap.check (final pose) + foot scans | jitter / joint-limit scan | notes | result (excl. hover) |
|---|---|---|---|---|---|
| woman__idle_stand | 295 | floor 0, props 0, self 0, knee/elbow 0, slide 15.73 cm, feet hovering 1-6 cm: 0 frames | 0 shaky frames, limits 0 |  | BROKEN: feet SLIDE on the floor: left shoe travels 15.73 cm over the 10 s (CMU 111_28 source drift; hidden by the old 1.5 cm hover). Grounded (0 hovering frames), 0 floor / jitter / joint / self failures. Use 2-3 s sections for holds, or lock the feet per shot |
| woman__idle_sit | 236 | floor 0, props 0, self 0, knee/elbow 0, slide 10.97 cm, feet hovering 1-6 cm: 0 frames | 0 shaky frames, limits 0 |  | BROKEN: feet SLIDE on the floor: 10.97 cm (left) / 6.96 cm (right) over the 8 s (source drift of the seated CMU take). Grounded, on the seat, 0 other failures. Use 2-3 s sections |
| woman__walk | 194 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 54 frames | 0 shaky frames, limits 0 |  | OK |
| woman__walk_casual | 89 | floor 0, props 0, self 0, knee/elbow 0, slide 0.94 cm, feet hovering 1-6 cm: 49 frames | 0 shaky frames, limits 0 |  | OK |
| woman__walk_basic | 117 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 82 frames | 0 shaky frames, limits 0 |  | OK |
| woman__walk_happy | 134 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 0 frames | 0 shaky frames, limits 0 |  | OK |
| woman__walk_excited | 105 | floor 1, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 0 frames | 4 shaky frames, limits 0 |  | BROKEN: left arm 4-frame vibration (5 deg/frame^2) and the shoe 1.1 cm below the floor on 1 frame |
| woman__walk_sad | 140 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 74 frames | 0 shaky frames, limits 0 |  | OK |
| woman__walk_drunk | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.96 cm, feet hovering 1-6 cm: 212 frames | 0 shaky frames, limits 0 |  | OK |
| woman__walk_drunk_2 | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.76 cm, feet hovering 1-6 cm: 193 frames | 0 shaky frames, limits 0 |  | OK |
| woman__walk_stumble | 137 | floor 0, props 0, self 0, knee/elbow 0, slide 0.47 cm, feet hovering 1-6 cm: 15 frames | 0 shaky frames, limits 0 |  | OK |
| woman__walk_sneak | 291 | floor 0, props 0, self 0, knee/elbow 0, slide 0.72 cm, feet hovering 1-6 cm: 108 frames | 0 shaky frames, limits 0 |  | OK |
| woman__walk_sneaky_2 | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.69 cm, feet hovering 1-6 cm: 252 frames | 0 shaky frames, limits 0 |  | OK |
| woman__run | 134 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 32 frames | 0 shaky frames, limits 0 |  | OK |
| woman__run_short | 24 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 0 frames | 4 shaky frames, limits 0 |  | BROKEN: 0.9 s single stride: the left arm has a 4-frame vibration where the stride loops (too short to smooth without changing the swing); use 'run' |
| woman__walk_to_run | 111 | floor 0, props 0, self 0, knee/elbow 0, slide 0.92 cm, feet hovering 1-6 cm: 43 frames | 0 shaky frames, limits 0 |  | OK |
| woman__run_jog | 40 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 0 frames | 0 shaky frames, limits 0 |  | OK |
| woman__run_to_stop | 51 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 21 frames | 0 shaky frames, limits 0 |  | OK |
| woman__run_start | 59 | floor 0, props 0, self 0, knee/elbow 0, slide 0.22 cm, feet hovering 1-6 cm: 20 frames | 0 shaky frames, limits 0 |  | OK |
| woman__sit_down_get_up | 187 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 94 frames | 4 shaky frames, limits 0 | checked on a fitted chair (box sizes in action['prop_boxes']) | BROKEN: 4 frames of left-leg vibration at the moment she lands on the seat; the independent re-check also finds the thigh 2+ cm into the re-built seat on 8 frames (seat orientation re-derived) - mocap_test.mp4 uses this clip with its own fitted chair and passes |
| woman__get_up_from_chair | 196 | floor 15, props 12, self 0, knee/elbow 0, slide 37.97 cm, feet hovering 1-6 cm: 94 frames | 7 shaky frames, limits 0 | checked on a fitted chair (box sizes in action['prop_boxes']) | BROKEN: feet slide 25-38 cm back under the knees while standing up, toes/shins dip into the fitted seat front and 9.8 cm into the floor on 15 frames - re-retarget a section and fit the chair per shot |
| woman__sit_stool_stand_up | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.96 cm, feet hovering 1-6 cm: 250 frames | 0 shaky frames, limits 0 |  | OK |
| woman__sit_on_stool | 60 | floor 2, props 0, self 5, knee/elbow 0, slide 7.11 cm, feet hovering 1-6 cm: 5 frames | 0 shaky frames, limits 0 | take trimmed to 1.6-3.57 s (source glitch); checked on a fitted chair (box sizes in action['prop_boxes']) | BROKEN: high-stool clip: right hand 5 cm into the thigh on 5 frames, right foot slides 7 cm, shoe 6 cm into the floor on 2 frames (no stool rung fitted) |
| woman__climb_ladder | 137 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 25 frames | 0 shaky frames, limits 0 | checked on a fitted ladder (box sizes in action['prop_boxes']) | OK |
| woman__climb_ladder_2 | 338 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 73 frames | 0 shaky frames, limits 0 | edge frames cropped; checked on a fitted ladder (box sizes in action['prop_boxes']) | OK |
| woman__climb_stairs | 157 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 13 frames | 0 shaky frames, limits 0 |  | OK |
| woman__climb_stairs_2 | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 70 frames | 0 shaky frames, limits 0 |  | OK |
| woman__jump_forward | 38 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 21 frames | 0 shaky frames, limits 0 | take trimmed to 0.0-1.23 s (source glitch) | OK |
| woman__jump_up | 87 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 39 frames | 0 shaky frames, limits 0 |  | OK |
| woman__jump_vertical | 80 | floor 0, props 0, self 0, knee/elbow 0, slide 0.96 cm, feet hovering 1-6 cm: 14 frames | 0 shaky frames, limits 0 |  | OK |
| woman__fall_on_face | 180 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 0 frames | 0 shaky frames, limits 0 |  | OK |
| woman__fall_banana_slip | 151 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 67 frames | 0 shaky frames, limits 0 |  | OK |
| woman__fall_rug_pull | 98 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 13 frames | 0 shaky frames, limits 0 |  | OK |
| woman__get_up_from_floor | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.85 cm, feet hovering 1-6 cm: 7 frames | 0 shaky frames, limits 0 |  | OK |
| woman__get_up_from_floor_2 | 361 | floor 2, props 0, self 0, knee/elbow 0, slide 0.73 cm, feet hovering 1-6 cm: 47 frames | 0 shaky frames, limits 0 |  | BROKEN: shoe 1.2 cm below the floor on 2 frames while pushing up from the ground |
| woman__lay_down | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.49 cm, feet hovering 1-6 cm: 25 frames | 0 shaky frames, limits 0 |  | OK |
| woman__wave | 164 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 162 frames | 0 shaky frames, limits 0 |  | OK |
| woman__wave_hello | 74 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 24 frames | 0 shaky frames, limits 0 |  | OK |
| woman__shrug | 67 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 64 frames | 4 shaky frames, limits 0 |  | BROKEN: left foot has a tiny 4-frame zig-zag (5 mm) - invisible at normal size, marked for honesty |
| woman__shrug_2 | 72 | floor 0, props 0, self 0, knee/elbow 0, slide 0.79 cm, feet hovering 1-6 cm: 0 frames | 0 shaky frames, limits 0 |  | OK |
| woman__point_direct_traffic | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 1.0 cm, feet hovering 1-6 cm: 238 frames | 0 shaky frames, limits 0 |  | OK |
| woman__handshake | 63 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 10 frames | 0 shaky frames, limits 0 |  | OK |
| woman__high_five | 49 | floor 3, props 0, self 0, knee/elbow 0, slide 15.01 cm, feet hovering 1-6 cm: 0 frames | 5 shaky frames, limits 0 |  | BROKEN: left foot slides 15 cm (fast step into the high five), shoe 2.4 cm into the floor on 3 frames |
| woman__typing_laptop | 262 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 141 frames | 0 shaky frames, limits 0 | CMU actor performs it standing (no seat) | OK |
| woman__write_whiteboard | 144 | floor 0, props 0, self 0, knee/elbow 0, slide 0.75 cm, feet hovering 1-6 cm: 36 frames | 0 shaky frames, limits 0 |  | OK |
| woman__phone_answer | 129 | floor 0, props 0, self 0, knee/elbow 0, slide 1.02 cm, feet hovering 1-6 cm: 20 frames | 0 shaky frames, limits 0 |  | BROKEN: left foot creeps 1.02 cm (rule < 1 cm) - visually fine, marked for honesty |
| woman__drink_coffee | 276 | floor 0, props 0, self 0, knee/elbow 0, slide 0.29 cm, feet hovering 1-6 cm: 264 frames | 0 shaky frames, limits 0 |  | OK |
| woman__tv_channel_surf | 322 | floor 0, props 0, self 0, knee/elbow 0, slide 0.41 cm, feet hovering 1-6 cm: 291 frames | 0 shaky frames, limits 0 | CMU actor performs it standing (no seat) | OK |
| woman__drive | 313 | floor 0, props 0, self 0, knee/elbow 0, slide 0.7 cm, feet hovering 1-6 cm: 195 frames | 0 shaky frames, limits 0 | CMU actor performs it standing (no seat) | OK |
| woman__pick_up_box | 164 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 44 frames | 0 shaky frames, limits 0 |  | OK |
| woman__stretch_yawn | 92 | floor 0, props 0, self 0, knee/elbow 0, slide 0.74 cm, feet hovering 1-6 cm: 64 frames | 0 shaky frames, limits 0 |  | OK |
| woman__idle | 120 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 0 frames | 0 shaky frames, limits 0 | take trimmed to 0.93-5.13 s (source glitch); edge frames cropped | OK |
| woman__idle_pacing | 269 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 78 frames | 0 shaky frames, limits 0 |  | OK |
| woman__idle_standing | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.49 cm, feet hovering 1-6 cm: 295 frames | 0 shaky frames, limits 0 |  | OK |
| woman__look_around | 272 | floor 0, props 0, self 0, knee/elbow 0, slide 4.38 cm, feet hovering 1-6 cm: 144 frames | 0 shaky frames, limits 0 |  | BROKEN: right foot pivots on the spot while she turns round - a shoe point travels 4.4 cm on the floor (a pivot, but over the 1 cm slide rule); use a different turn or re-plant per shot |
| woman__laugh | 190 | floor 0, props 0, self 0, knee/elbow 0, slide 0.69 cm, feet hovering 1-6 cm: 120 frames | 0 shaky frames, limits 0 |  | OK |
| woman__cry | 238 | floor 0, props 0, self 0, knee/elbow 0, slide 0.33 cm, feet hovering 1-6 cm: 196 frames | 0 shaky frames, limits 0 |  | OK |
| woman__argue | 287 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 80 frames | 0 shaky frames, limits 0 |  | OK |
| woman__sad | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.48 cm, feet hovering 1-6 cm: 232 frames | 0 shaky frames, limits 0 |  | OK |
| woman__joy | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.46 cm, feet hovering 1-6 cm: 93 frames | 0 shaky frames, limits 0 |  | OK |
| woman__scared | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.67 cm, feet hovering 1-6 cm: 263 frames | 0 shaky frames, limits 0 |  | OK |
| woman__idle_still | 341 | floor 0, props 0, self 0, knee/elbow 0, slide 0.5 cm, feet hovering 1-6 cm: 282 frames | 0 shaky frames, limits 0 |  | OK |
| woman__cheer | 204 | floor 0, props 0, self 0, knee/elbow 0, slide 0.62 cm, feet hovering 1-6 cm: 104 frames | 0 shaky frames, limits 0 |  | OK |
| woman__walk_frustrated | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.96 cm, feet hovering 1-6 cm: 139 frames | 0 shaky frames, limits 0 |  | OK |
| woman__walk_frustrated_2 | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.58 cm, feet hovering 1-6 cm: 176 frames | 4 shaky frames, limits 0 | edge frames cropped | BROKEN: both forearms/hands flip for 4 frames (source marker glitch inside the 12 s section; the last 10 frames were also cropped) - use 'walk_frustrated' or re-retarget another section |
| woman__buy_handover | 179 | floor 0, props 0, self 0, knee/elbow 0, slide 0.34 cm, feet hovering 1-6 cm: 165 frames | 0 shaky frames, limits 0 |  | OK |
| woman__pay_handover | 240 | floor 0, props 0, self 0, knee/elbow 0, slide 13.36 cm, feet hovering 1-6 cm: 55 frames | 0 shaky frames, limits 0 |  | BROKEN: right foot shuffles 13 cm along the floor during the weight shift (the actor drags the foot); use frames before/after the shuffle |
| woman__pass_object | 229 | floor 0, props 0, self 0, knee/elbow 0, slide 0.68 cm, feet hovering 1-6 cm: 0 frames | 0 shaky frames, limits 0 |  | OK |
| woman__binoculars | 317 | floor 0, props 0, self 0, knee/elbow 0, slide 0.77 cm, feet hovering 1-6 cm: 264 frames | 0 shaky frames, limits 0 |  | OK |
| woman__look_at_device | 246 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 174 frames | 0 shaky frames, limits 0 |  | OK |
| woman__two_hand_work | 359 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 232 frames | 0 shaky frames, limits 0 |  | OK |
| woman__point | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 141 frames | 0 shaky frames, limits 0 |  | OK |
| woman__quarrel | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.72 cm, feet hovering 1-6 cm: 205 frames | 0 shaky frames, limits 0 |  | OK |
| woman__jockey_ride | 67 | floor 0, props 0, self 0, knee/elbow 0, slide 0.35 cm, feet hovering 1-6 cm: 56 frames | 0 shaky frames, limits 0 |  | OK |
| woman__kneel | 202 | floor 0, props 0, self 0, knee/elbow 0, slide 0.56 cm, feet hovering 1-6 cm: 114 frames | 0 shaky frames, limits 0 |  | OK |
| woman__place_object | 283 | floor 0, props 0, self 0, knee/elbow 0, slide 0.21 cm, feet hovering 1-6 cm: 179 frames | 0 shaky frames, limits 0 |  | OK |
| woman__drag_heavy | 212 | floor 0, props 0, self 0, knee/elbow 0, slide 0.73 cm, feet hovering 1-6 cm: 33 frames | 4 shaky frames, limits 0 |  | BROKEN: left forearm vibrates for 4 frames (36 deg/frame^2) during the hard pull at ~3.9 s of the take |
| woman__sit_ground | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.69 cm, feet hovering 1-6 cm: 0 frames | 0 shaky frames, limits 0 |  | OK |
| woman__surprised | 361 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 205 frames | 0 shaky frames, limits 0 |  | OK |
| woman__laugh_2 | 108 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 76 frames | 0 shaky frames, limits 0 | take trimmed to 0.0-4.23 s (source glitch); edge frames cropped | OK |
| woman__dig | 227 | floor 0, props 0, self 0, knee/elbow 0, slide 0.68 cm, feet hovering 1-6 cm: 133 frames | 0 shaky frames, limits 0 |  | OK |
| woman__dig_hole | 168 | floor 0, props 0, self 0, knee/elbow 0, slide 0.0 cm, feet hovering 1-6 cm: 43 frames | 0 shaky frames, limits 0 | take trimmed to 0.0-5.57 s (source glitch) | OK |

## Idles
- `woman__idle_stand` (~10 s): CMU 111_28 "Standing still" 6.0-15.8 s - arms relaxed at the sides, breathing, small
  weight shifts; upper body smoothed extra-calm, lean removed (weight over the feet), head pitch + roll levelled
  (25 % of the original settles kept), grounded per frame (soles on the floor), blinks every 2-6 s (4-frame eased blink).
  Known: slow foot drift (see the table).
- `woman__idle_sit` (~8 s): the calm seated start (1.6 s) of CMU 111_09 played at 0.6x forward / backward / forward
  (real seated mocap, no frozen frame), same calm head, grounded, blinks; chair size in `action["prop_boxes"]`.
  Known: slow foot drift (see the table).

## Asset licences (all CC0)
| part | source | licence |
|---|---|---|
| base mesh, targets, 'default' rig + weights, skin young_caucasian_female, high-poly eyes + brown iris, eyebrow010, eyelashes02, teeth_base, tongue01, hair long01, clothes female_casualsuit01 / male_casualsuit01 / male_casualsuit05, shoes03 / shoes04 / shoes05 | MakeHuman system assets (files.makehumancommunity.org/asset_packs/makehuman_system_assets/), via MPFB2 | CC0 |
| ARKit face units | MakeHuman faceunits01 pack | CC0 |
| face pose units (`face/face-poseunits.bvh/json`) | MakeHuman 1.x | CC0 |
| leather_white normal/roughness (skin micro detail), studio_small_09 HDRI (stills only) | Poly Haven | CC0 |
| motion capture | CMU Graphics Lab Motion Capture Database | free for any use |
| test props (cup, handle, chair pieces) | built in code (`scripts/props.py`, `mocap.fit_chair`) | - |
Credit lines: "MakeHuman / MPFB2 assets, CC0 (makehumancommunity.org)". "Motion capture: CMU Graphics Lab Motion
Capture Database (mocap.cs.cmu.edu), created with funding from NSF EIA-0196217."
Modified: macro body shape (female, ~30 y, 1.66 m), outfits recoloured and logo/stripes/labels removed, hair long01 cut
to shoulder length (`trim_hair.py`), skin/hair/eye materials (iris warmed to hazel-brown), Limit Rotation constraints.

## mocap.py notes (no shared file was edited)
`scripts/pipeline.py` monkeypatches two things at run time: `mocap.vertex_parts` is made MASK-modifier aware (the
clothing masks remove body vertices; mocap.fit_chair otherwise crashes on mismatched label counts), and
`mocap.foot_plant` gets a 1-frame Gaussian smoothing of the motion before planting. Suggested upstream fixes.

## Rebuild
1. `python3.11 -m venv ~/bpyenv && ~/bpyenv/bin/pip install bpy==4.2.0 numpy scipy pillow`; MPFB2 from
   github.com/makehumancommunity/mpfb2 (`src/mpfb` zipped, `bpy.ops.extensions.package_install_files`), asset packs
   `makehuman_system_assets_cc0.zip` + `faceunits01.zip` unzipped into `~/.config/blender/4.2/extensions/.user/user_default/mpfb/data`.
2. `python scripts/recolor_woman.py <mpfb data dir> textures`
3. `~/bpyenv/bin/python scripts/build_woman.py built.blend` (height macro 0.54 -> 1.66 m; hair long01 trimmed)
4. `~/bpyenv/bin/python scripts/finalize_base.py -- built.blend base.blend` (materials, joint limits)
5. `~/bpyenv/bin/python scripts/idles.py -- base.blend woman.blend`
6. library: `scripts/build_library.py -- woman.blend part.blend part.json <clips...>` (4 workers; env WOMAN_STRONG=1/2/3
   for the stronger re-runs of clips that still failed), then `scripts/merge_library.py`.
7. stills / videos: `stills_woman.py`, `hands_still.py`, `mocap_test.py`, `library_video.py`.
