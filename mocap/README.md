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
  (Mixamo rig) and the Rocketbox mom (Biped rig), the two characters here with ARKit
  face shape keys, alone and after a CMU walk, and runs `check`.
  Result on an 11 s dance (test_renders/phone/): poses match the video on both
  characters, foot slide 0.0 cm after planting, floor clean; flagged: the teen boy's
  shin touching the other foot for 0.1 s during a crossing step and the mom's right
  knee turning in for 0.2 s (knee check).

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

## Added clips (Dec 13, 2026 - moves our Shorts use most)
65 more CMU clips, same license and credit line as the rest. Each was retargeted onto the **Rocketbox woman**
(`assets/characters/rocketbox_woman`, the character with the full ARKit face shape keys), run through `mocap.check`,
and rendered: contact sheets in `test_renders/new_clips/` (4 stills per clip), full check results in
`test_renders/new_clips/report.json`. Foot slide after planting was 0.0 cm on every clip; no floor problems.
Her rig uses 3ds Max Biped bone names (`Bip01 ...`): `mocap.py` maps those once the Biped-name addition from the
"Phone-video body mocap" PR is in main (the tests here used exactly that mapping).
These are plain body clips: use them on whichever character the video calls for; the face shapes are untouched.
All 65 were also tested on **Jake** (the man with stubble from the panther and seagull Shorts, Canino3d cartoon man,
Character Creator rig with 69 face shape keys, `assets/characters/cc_cast/jake`): foot slide 0.0 cm, no floor problems,
arm/body overlap over 5 cm only in `roll_over` and `walk_hurt_stomach` (hand on stomach, meant). Jake and the `CC_Base` bone
names in `mocap.py` are on the panther-short branch, not in main yet; the test used that branch's `mocap.py` as is.
Sheets and check results: `test_renders/new_clips/jake/`. The notes below come from the Rocketbox woman's check.
Notes list what the checker flagged - read them before using a clip.

**No free door or hug mocap exists in CMU.** For a door: `reach_forward` to the handle, then `push_high`/`push_heavy` (push it open)
or `pull_person` (pull it open), with the hand parented to the handle. For a hug: `comfort_shoulders` is the closest (both hands on
the other person's shoulders). Real door/hug mocap is only in paid packs (see the PR).

**push / pull (doors, carts, heavy things, people)**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `push_heavy` | 81_05 | 11.4s | push heavy object | push a big object / stuck door with both hands - lean in |
| `push_heavy_box` | 81_06 | 10.6s | push heavy box | two-hand push low (box / cart / car) |
| `push_heavy_2` | 82_06 | 9.1s | Pushing on heavy object | second push - good for shoving a door open |
| `push_high` | 81_10 | 14.9s | push object that is high in air | two-hand push at chest/head height (door / wall) |
| `drag_heavy_2` | 81_08 | 11.5s | drag heavy object | walk backwards dragging something heavy |
| `pull_person` | 18_03 | 4.9s | A pulls B; B resists (2 subjects - subject A) | pulls something/someone toward himself - use for pulling a door open |
| `pull_by_elbow` | 18_05 | 3.7s | A pulls B by the elbow; B resists (2 subjects - subject A) | one-hand pull at elbow height |
| `resist_pull` | 19_03 | 4.9s | A pulls B; B resists (2 subjects - subject B) | leans back being pulled (partner of pull_person) |
| `pull_up_person` | 22_01 | 6.5s | B sits; A pulls up B (2 subjects - subject A) | reaches down and pulls someone up from a seat |

**reach / grab**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `reach_forward` | 15_06 | 30.0s | lean forward; reach for | lean in and reach for something (door handle / shelf) |
| `reach_tiptoe` | 15_07 | 40.0s | lean forward; tiptoe; reach for | reach up high on tiptoes (top shelf) |
| `reach_left` | 144_22 | 27.8s | Reach_Left001 | reach out to the left; checker flags knee past straight on 52 frames - check legs per shot (or mask legs with an idle) |
| `reach_right` | 144_24 | 39.2s | Reach_Right | reach out to the right; checker flags knee past straight on 48 frames - check legs per shot (or mask legs with an idle) |

**pick up / carry**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `pick_up_floor` | 115_06 | 3.0s | Picking box up; bending knees | squat with bent knees and lift a box from the floor |
| `pick_up_bend` | 115_01 | 3.9s | Pick up box; bend from waist | bend from the waist to lift a box |
| `pick_up_small` | 111_17 | 4.7s | Pick up | bend and pick up a small object; checker flags knee past straight on 2 frames - check legs per shot (or mask legs with an idle) |
| `pick_up_laundry` | 143_13 | 4.9s | Walk and Pick up Laundry Basket | walk up and lift a basket with both hands |
| `pick_up_toolbox` | 143_10 | 4.8s | Walk And Pick up Tool Box | walk up and pick up a box by its handle |
| `pick_up_carry_back` | 69_69 | 6.7s | walk forward and pick up object; carry back object | walk over pick up and carry it back; arm/body overlap up to 6 cm (r_hand x torso) - hand close to the body while carrying |
| `carry_suitcase` | 70_03 | 15.5s | carry 19.5lb suitcase | walk carrying a heavy suitcase in one hand |
| `carry_suitcase_light` | 70_01 | 6.0s | carry 5.5lb suitcase | walk carrying a light bag in one hand |
| `walk_carry` | 111_36 | 12.2s | Walk and carry | walk carrying something in front with both arms |

**throw / catch**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `throw` | 111_33 | 17.3s | Throwing | overhand throw |
| `throw_2` | 113_24 | 9.2s | Throw | throw |
| `catch_throw` | 143_20 | 5.4s | Catch And Throw | catch then throw back |
| `catch_keys` | 23_22 | 1.5s | walk; B catches keys thrown by A (2 subjects - subject B) | walk and catch small object |

**fight**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `punch` | 143_23 | 6.8s | Punching | punches |
| `kick` | 143_24 | 8.4s | Kicking | kicks |
| `punch_kick` | 141_14 | 4.8s | Punch and Kick | punch then kick; checker flags knee past straight on 37 frames - check legs per shot (or mask legs with an idle); arm/body overlap up to 7 cm (l_thigh x r_thigh) - run fix/check and frame around it |
| `threaten_stool` | 22_20 | 3.1s | violence - A picks up high stool; threatens to strike B (2 subjects - subject A) | grabs a stool and raises it (no hitting) |

**duck**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `duck` | 139_09 | 8.2s | Ducking | ducks down fast; arm/body overlap up to 6 cm (l_hand x torso) - run fix/check and frame around it |

**floor (crawl, lie, get up)**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `crawl` | 111_03 | 12.7s | Crawling | crawl on hands and knees (vents / under things); checker flags knee past straight on 36 frames - check legs per shot (or mask legs with an idle) |
| `roll_over` | 111_21 | 19.0s | Roll over | lying on the floor and rolling over; arm/body overlap up to 9 cm (l_shin x r_foot) - run fix/check and frame around it |
| `lay_down_get_up` | 114_11 | 29.0s | Laying down and getting up | lie down on the floor then get up; checker flags knee past straight on 43 frames - check legs per shot (or mask legs with an idle) |
| `get_up_from_back` | 140_08 | 7.5s | Get Up From Ground Laying on Back | starts lying on back; checker flags knee past straight on 8 frames - check legs per shot (or mask legs with an idle) |
| `get_up_from_side` | 140_03 | 8.5s | Get Up Laying on Side | starts lying on side |

**walk styles (hurt, sneaky, crouched)**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `limp` | 91_16 | 15.8s | Limp | limping walk |
| `walk_hurt_stomach` | 91_26 | 17.4s | HurtStomachWalk | walks holding the stomach; arm/body overlap up to 14 cm (l_hand x torso) - hand on stomach is meant |
| `walk_wounded` | 139_19 | 8.3s | Walk Wounded Leg | wounded leg walk; arm/body overlap up to 10 cm (r_forearm x r_thigh) - hands on thighs are meant |
| `walk_crouched` | 136_09 | 9.4s | Walk Crouched | crouched walk (sneaking low) |
| `walk_back_crouched` | 136_11 | 12.0s | Walk Backwards Crouched | backs away crouched |
| `sneak_sideways` | 139_14 | 8.3s | Sneak Sideways | sneak sideways along a wall |
| `sneaking` | 139_29 | 17.5s | Sneaking | sneaking |
| `run_to_sneak` | 139_11 | 2.7s | Run To Sneak | runs then slows into a sneak |

**emotion**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `mope` | 111_14 | 10.7s | Mope | sad mope; checker flags knee past straight on 1 frames - check legs per shot (or mask legs with an idle) |

**everyday actions**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `sweep` | 143_28 | 5.4s | Sweeping; Push Broom | push broom |
| `wash_window` | 143_26 | 5.3s | Washing Window | wipes a window |
| `hammer` | 62_07 | 9.3s | hammering a nail | hammering |
| `pull_nail` | 62_09 | 9.5s | pulling a nail | pulls with both hands |
| `open_box` | 62_19 | 5.5s | opening a box | opens a box on a table |
| `umbrella` | 62_14 | 5.6s | opening umbrella | opens an umbrella; checker flags knee past straight on 1 frames - check legs per shot (or mask legs with an idle) |
| `drink_soda` | 13_09 | 9.2s | drink soda | drink from a can/bottle |
| `eat_sandwich` | 79_15 | 7.3s | eating a sandwich | eats from the hand |
| `brush_teeth` | 79_81 | 7.8s | brushing teeth | checker flags knee past straight on 246 frames - check legs per shot (or mask legs with an idle) |
| `dial_phone` | 79_37 | 5.0s | dialing phone |  |
| `put_on_hat` | 80_22 | 8.8s | putting on a hat | checker flags knee past straight on 115 frames - check legs per shot (or mask legs with an idle) |
| `swim` | 79_02 | 6.5s | swimming | swimming strokes (actor upright - check orientation) |
| `push_swing` | 79_30 | 6.7s | pushing a swing | pushes forward with both hands repeatedly; checker flags knee past straight on 3 frames - check legs per shot (or mask legs with an idle) |

**with another person**

| clip | CMU | length | what it is | notes |
|---|---|---|---|---|
| `comfort_shoulders` | 22_05 | 4.4s | A comforts B; puts both hands on B's shoulders (2 subjects - subject A) | both hands on someone's shoulders (closest CMU has to a hug) |
| `comfort_one_hand` | 22_07 | 2.5s | A comforts B; puts one hand on B's shoulder (2 subjects - subject A) | one hand on someone's shoulder |
| `link_arms_walk` | 20_02 | 1.9s | link arms; walk (2 subjects - subject A) | walking arm in arm |
| `walk_handshake` | 18_01 | 2.5s | walk; shake hands (2 subjects - subject A) | walk up and shake hands |
| `talk_gestures` | 18_08 | 17.4s | conversation - explain with hand gestures (2 subjects - subject A) | explaining with hands |
| `scramble_seat` | 18_13 | 3.9s | run; scramble for last seat (2 subjects - subject A) | runs and grabs a seat |
| `stare_down` | 22_18 | 4.5s | A stares down B; leans with hands on high stool (2 subjects - subject A) | leans on hands and stares |
