# mocap/ — real motion capture for every character

All character movement in these videos comes from **real motion capture** (CMU
Graphics Lab Motion Capture Database, BVH conversion by Bruce Hahne / cgspeed),
retargeted onto the characters with `mocap.py`. No hand-animated limbs.

## License (checked)

* CMU: *"This data is free for use in research and commercial projects
  worldwide."* (mocap.cs.cmu.edu, quoted in the cgspeed `READMEFIRST.txt`)
* cgspeed BVH conversion: *"I (Bruce) place no additional restrictions on the
  use of this particular BVH conversion."*
* Source copy used: github.com/una-dinosauria/cmu-mocap (a mirror of the cgspeed
  2010 release).
* Credit line to add to a video's CREDITS.md (requested, not required):
  `Motion capture: CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), created with funding from NSF EIA-0196217.`
* Do **not** use LAFAN1, the Bandai Namco set or any other CC BY-NC / ND mocap.

## Files

| path | what |
|---|---|
| `clips/*.bvh` | the clips, downsampled 120 → 30 fps (frame 0 is the cgspeed T-pose) |
| `clips.csv` | index: name, CMU id, category, CMU description, notes |
| `mocap.py` | library: BVH reader, retarget, blending, foot planting, collision fixes and checks, prop fitting |
| `LICENSE-CMU-cgspeed.txt` | the original cgspeed READMEFIRST with the CMU usage-rights text |
| `tools_downsample.py` | how the clips were made from the 120 fps originals (to add more clips) |
| `examples/scene_utils.py` | import + scale a glTF character, simple stage/camera |
| `examples/test_six_clips.py` | the 6-clip test on both characters; `make_sheets.py` makes the contact sheets |
| `test_renders/` | contact sheets + `report.json` from that test |

## Use it (Blender / bpy)

```python
import sys; sys.path.insert(0, "<repo>/mocap")
import mocap

# 1. import, scale and place the character first (any position / facing)
arm = mocap.find_armature(character_root)

# 2. chain clips; blend = cross-fade seconds with the previous clip
seq = mocap.Sequence(fps=30)
seq.add("walk", start=0.2, end=2.5)
seq.add("wave", start=0.6, end=3.2, blend=0.5)

# 3. retarget (removes the rig's own animation). at/heading optional:
#    heading 0 = facing -Y (Blender front view), 90 = facing +X
res = mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=0)

# 4. props that match the motion, fixes, checks
chair = mocap.fit_chair(arm, res, material)     # for sit clips
ladder = mocap.fit_ladder(arm, res, material)   # for climb_ladder clips
mocap.fix_floor(arm, res)                       # nothing below the floor (falls)
mocap.fix_hands(arm, res, chair)                # hands resting on, not inside, props
report = mocap.check(arm, res, obstacles=chair) # prints + returns problems
```

`Sequence.add(clip, start, end, blend, speed, hold, turn)` — `speed` changes
playback rate, `hold` freezes the last pose for N seconds, `turn` adds a heading
change (degrees) at that clip.

### What `apply` does
1. Bone mapping by name: `mixamorig:LeftArm`, Sketchfab suffixes
   (`mixamorig:LeftArm_011`, `mixamorig:Hips_94`), and common Rigify / UE /
   Unity names. Mr Man Walking (Mixamo, T-pose rest) and Cool Man (Mixamo names
   with numeric suffixes + extra `Ctrl_` finger bones, A-pose rest) both map.
2. World-space rotation transfer relative to the mocap's T-pose. Each target
   limb's rest pose is first swung onto the T-pose direction, so A-pose and
   T-pose rigs come out the same. Fingers (not captured by CMU) get a relaxed curl.
3. Hips translation scaled by leg length; the character's own stance width is
   kept, and knees can't fall inward (no knock-knees from narrow-hipped rigs).
4. Clips are joined in mocap space: heading and position aligned, then a
   slerp cross-fade.
5. Arms pushed out of the torso / thighs where they would go through the body.
6. **Foot planting**: contacts detected from foot speed, contact points locked
   (floor contacts snapped onto the floor, raised contacts like ladder rungs
   kept), analytic two-bone leg IK with eased in/out, hips lowered when a leg
   can't reach. Measured slide after planting: 0.0 cm on every test clip.

### What `check` reports
* `floor` — frames where any vertex of the skinned mesh is below the floor
* `props` — penetration depth into each obstacle, **with the body part**
* `self` — limb-vs-body capsule overlaps deeper than 3.5 cm (smaller ones are
  just skin/cloth touching, e.g. trouser legs side by side)
* `joints` — knees bending backwards (while upright) or elbows folded > 160°
* `slide_cm` — worst foot slide during a contact, before → after planting

## Test results (test_renders/)

| clip | Mr Man Walking | Cool Man |
|---|---|---|
| walk | ✅ clean | ✅ clean |
| run (walk → run blend) | ✅ works; the CMU run reads as a light jog | ✅ same |
| sit down (+ fitted chair) | ✅ hand lifted 5 cm onto the seat | ✅ |
| climb ladder (+ fitted ladder) | ✅ | ✅ |
| wave (walk → wave blend) | ✅ | ✅ |
| fall (walk → rug-pull fall) | ✅ (checker flags 3 frames of backwards knee mid-fall, not visible in the stills) | ✅ |

## Phone mocap: your own moves (`phone_mocap.py`)

When no CMU clip fits, film the move on a phone and turn it into a clip:

```bash
python3 mocap/phone_mocap.py my_dance.mp4 --name my_dance --category dance --notes "owner dancing"
# -> mocap/clips/my_dance.bvh + a row in clips.csv (cmu_id "phone")
```

Then use `"my_dance"` in a `Sequence` like any other clip; it chains and
cross-fades with CMU clips. Body tracking is vid2anim + MediaPipe on CPU (setup
at the top of `phone_mocap.py`); the converter solves every bone's rotation from
the tracked joints and writes it on the CMU skeleton (same joints, units and
T-pose frame 0), so foot planting, the arm fix and `check` all work on it.

* Filming: whole body in frame, phone still at hip height 3-4 m away, plain
  background, fitted clothes, face the phone or 3/4, stand still 1 s at start/end.
* Limits: no toe or ear data (feet kept flat, head follows the neck), the body
  stays on the floor (use a CMU clip for jumps), fingers get the usual relaxed curl.
* Name your clips `my_<action>` (`phone_answer` is a CMU clip).
* Test: `examples/test_phone_clip.py <clip.bvh> <out>` renders it on the teen boy
  (Mixamo rig) and the Rocketbox mom (Biped rig), which have ARKit face shape keys,
  and on the PSX stubble man (`psx/psx_male_02`, Mixamo rig, faces are swapped
  textures from his approved expression sheet), alone and after a CMU walk, and
  runs `check`. Result on an 11 s dance (test_renders/phone/): poses match the video
  on all three, foot slide 0.0 cm after planting, floor clean; flagged: in the
  crossing step (about 0.3-1 s) the feet/shins touch - 0.1 s on the teen boy, about
  1 s and up to 12 cm deep on the stubble man because of his bigger shoes - and the
  mom's right knee turns in for 0.2 s (knee check). A video that uses a crossing
  step on the stubble man needs the usual fix from `check` (wider stance or another
  clip).

`mocap.py` also maps 3ds Max Biped bone names (`Bip01 L UpperArm` ...), so
Microsoft Rocketbox characters such as the mom take any clip directly.

## Clip index

Not in the CMU set: **nod** (use `mocap.nod(arm, res, frame)` - a head layer on top of any clip), **tear paper** and **binoculars** (closest real clips: `two_hand_work`, `binoculars` = "taking a movie"), **cheer** (`cheer` = "very happy", arms up).

**walk**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `walk` | 143_32 | 6.5s | Walk | clean straight walk - default walk |
| `walk_casual` | 35_01 | 3.0s | walk | short straight walk |
| `walk_basic` | 16_15 | 3.9s | walk |  |
| `walk_happy` | 104_11 | 4.5s | HappyGoLuckWalk | bouncy cheerful walk |
| `walk_excited` | 104_12 | 3.5s | ExcitedWalk |  |
| `walk_sad` | 82_10 | 4.7s | sad walk forward |  |
| `walk_drunk` | 91_09 | 40.0s | DrunkWalk | long take - use a section |
| `walk_drunk_2` | 137_16 | 12.8s | Drunk Walk |  |
| `walk_stumble` | 104_13 | 4.6s | StumbleWalk | trips mid-walk |
| `walk_sneak` | 143_41 | 9.7s | Sneak | tiptoe sneak |
| `walk_sneaky_2` | 142_22 | 40.0s | Sneaky | long take - use a section |
| `walk_frustrated` | 17_01 | 40.0s | walk with anger; frustration | long take - pick a section |
| `walk_frustrated_2` | 17_02 | 40.0s | walk with anger; frustration | long take - pick a section |

**run**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `run` | 143_42 | 4.5s | Run | 4.5 s run - default run |
| `run_short` | 143_01 | 0.8s | Run | 0.8 s - one stride cycle; loop it |
| `walk_to_run` | 127_04 | 3.7s | Walk to Run |  |
| `run_jog` | 16_35 | 1.4s | run/jog |  |
| `run_to_stop` | 143_02 | 1.7s | Run to Stop |  |
| `run_start` | 143_03 | 2.0s | Start to Run |  |

**sit**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `sit_down_get_up` | 143_18 | 6.3s | Sit Down And Get Up | needs a chair (auto-fitted by retarget.py) |
| `get_up_from_chair` | 111_09 | 6.6s | Get up from chair | starts seated |
| `sit_stool_stand_up` | 13_01 | 19.3s | sit on high stool; stand up | high stool |
| `sit_on_stool` | 141_17 | 4.7s | Sit on Stool |  |

**climb**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `climb_ladder` | 143_37 | 4.6s | Climb Up And Down Ladder | needs a ladder (auto-fitted by retarget.py) |
| `climb_ladder_2` | 13_33 | 12.5s | climb ladder |  |
| `climb_stairs` | 143_17 | 5.3s | Walk Up Stairs And Over | needs steps |
| `climb_stairs_2` | 111_27 | 12.1s | Walking up stairs | needs steps |

**jump**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `jump_forward` | 143_05 | 2.8s | Jumping Distances |  |
| `jump_up` | 13_39 | 2.9s | jump |  |
| `jump_vertical` | 16_01 | 2.7s | jump |  |

**fall**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `fall_on_face` | 90_16 | 6.0s | fall on face |  |
| `fall_banana_slip` | 90_17 | 5.1s | BannanaPeelSlip | slip backwards |
| `fall_rug_pull` | 90_18 | 3.3s | RugPullFall |  |
| `get_up_from_floor` | 111_06 | 12.7s | Get up from floor |  |
| `get_up_from_floor_2` | 111_08 | 12.8s | Get up from floor |  |
| `lay_down` | 111_12 | 13.5s | Lay down |  |

**gesture**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `wave` | 143_25 | 5.5s | Waving |  |
| `wave_hello` | 141_16 | 2.5s | Wave Hello |  |
| `shrug` | 141_21 | 2.3s | Shrug |  |
| `shrug_2` | 111_25 | 2.4s | Shrug |  |
| `point_direct_traffic` | 13_27 | 34.8s | direct traffic; wave; point | long take |
| `handshake` | 141_23 | 2.1s | Shake Hands |  |
| `high_five` | 141_22 | 1.7s | High Five |  |
| `point` | 80_14 | 14.5s | teaching | arm extended pointing/presenting |

**action**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `typing_laptop` | 79_85 | 8.8s | typing on a laptop | seated at a desk |
| `write_whiteboard` | 79_31 | 4.8s | writing on a chalkboard |  |
| `phone_answer` | 79_36 | 4.3s | answering the phone |  |
| `drink_coffee` | 79_41 | 9.2s | sipping coffee |  |
| `tv_channel_surf` | 79_75 | 10.8s | channel surfing | seated with remote |
| `drive` | 79_76 | 10.5s | driving | seated with wheel |
| `pick_up_box` | 143_11 | 5.5s | Walk And Pick up Box |  |
| `stretch_yawn` | 143_30 | 3.1s | Stretch And Yawn |  |
| `buy_handover` | 79_16 | 6.0s | buying something | hands an item/money across a counter |
| `pay_handover` | 80_06 | 8.0s | paying for something | takes out and hands over money |
| `pass_object` | 22_13 | 7.7s | A passes soda to B | reach out and hand an object to someone |
| `binoculars` | 79_78 | 10.6s | taking a movie | both hands raised to the eyes - use for binoculars |
| `look_at_device` | 79_80 | 8.2s | using a palm pilot | holds a small item at chest and looks at it (ticket/phone) |
| `two_hand_work` | 80_17 | 12.0s | hand mixing dough | two hands working together at waist height (tearing paper) |
| `jockey_ride` | 111_15 | 2.3s | Motorcycle | crouched forward with hands out front - jockey riding pose |

**idle**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `idle` | 141_20 | 6.4s | Waiting | standing idle - default idle |
| `idle_pacing` | 143_29 | 9.0s | Pacing |  |
| `idle_standing` | 111_28 | 15.9s | Standing still |  |
| `look_around` | 139_01 | 9.1s | Looking Around |  |
| `idle_still` | 113_21 | 11.4s | Standing Still | calm standing with small head moves |

**emotion**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `laugh` | 79_70 | 6.4s | laughing |  |
| `cry` | 79_72 | 8.0s | crying |  |
| `argue` | 80_48 | 9.6s | arguing |  |
| `sad` | 142_15 | 40.0s | Sad | long take - use a section |
| `joy` | 142_09 | 22.2s | Joy |  |
| `scared` | 142_16 | 40.0s | Scared | long take - use a section |
| `cheer` | 79_69 | 6.8s | very happy | arms thrown up around 3.9 s - use as cheer |
| `quarrel` | 18_10 | 15.1s | quarrel - angry hand gestures | arms out / thrown up while arguing |

## Added clips (chess video)
`kneel` (23_03), `place_object` (69_72), `drag_heavy` (81_07), `sit_ground` (82_05),
`surprised` (120_15), `laugh_2` (80_44). Retarget tested on Cool Man and Mr Man Walking:
no self-intersection, no floor problems, no joint-limit hits, 0.0 cm foot slide after planting
(except `kneel` on Mr Man: the left hand touches the thigh - fine as a hand-on-knee, check per shot).
No CMU clip exists for **clapping**, **sitting cross-legged** or **raising one finger**; those
are posed by hand following CLAUDE.md section 10 (allowed by section 3 when no clip fits).

`mocap.py` now also runs on Blender 4.4+ / 5.x (layered actions: `fcurve_ensure_for_datablock`).
