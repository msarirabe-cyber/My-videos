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
- Mocap library: **{OK} of {N} clips pass every scan EXCEPT the hovering-foot scan; only 10 of 80 also pass that one**
  (feet ~1-2 cm above the floor in most clips, up to 6 cm on some frames - see KNOWN ISSUE below and the table column).
- Idles: grounded, but the feet SLIDE (stand: ~16 cm over 10 s, sit: ~7-11 cm over 8 s) - BROKEN for long holds.
- Use her for: front / 3-4 shots waist-up (face close-ups: neutral, smile, big smile, sad, angry, disgusted, blink, look,
  mostly-closed-mouth talk), casual or work outfit, short holds, cup / handle grips.
- Do NOT use (yet): shots from behind or in profile at close range (hair reads as flat cards), open-mouth close-ups
  (teeth only visible at one corner), handshake / fist / wave close-ups, the jacket from behind (dark gaps at the
  armpits), long full-body holds showing the feet without per-shot grounding + slide check.

## Mocap library - {OK} of {N} clips pass every scan except foot hover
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
