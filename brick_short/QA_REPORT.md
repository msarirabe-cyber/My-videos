# QA REPORT - brick_short ("How to rob a bank")

Final: `outputs/brick_final.mp4` (1080x1920, 24 fps, 440 frames, 18.33 s). Voice 17.32 s, ends about 1 s before the last frame.

## 1. Automated every-frame scans (scripts/scan.py, all 440 frames)
| Shot | Frames checked | Failures | Failure types | Intended (logged) |
|---|---|---|---|---|
| 1 | 82 | 0 | - | - |
| 2 | 51 | 19 | carry_handL_not_touching x4, body_R2_inside_R1 x1, R2_jitter_pos x14 | R2_lifted x41 |
| 3 | 57 | 0 | - | - |
| 4 | 61 | 0 | - | - |
| 5 | 52 | 0 | - | - |
| 6 | 68 | 0 | - | R2_through_glass_hole x54; R2_head_roll_dizzy x22; R2_tips_on_toes x2 |
| 7 | 69 | 0 | - | R2_through_glass_hole x47; R2_head_roll_dizzy x69 |

TOTAL failures: 19

Checks in every shot: jitter of every bone and the camera (2nd difference, zigzag test), joint limits (CLAUDE.md 10.2), body-body / body-self / body-prop intersections, hands on held objects (0-3 mm), feet (sliding, sinking, floating > 1 cm), objects resting on surfaces, and that THE FOCUS is in frame.

**Heights:** R1 1.79 m, R2 1.76 m (scaled before mocap).

**Intended exceptions (owner-approved, logged rather than counted):**
- R2 is moved stiffly like an object (tipped back onto his heels, heels scrape).
- His head goes through the glass hole (shots 6-7).
- Dizzy head tilt is capped at 18 deg (the scan fails anything over 25 deg; neck limit 45).
- Toe-tip lean into the glass.

**NOT PASSING - said plainly:**
- **Shot 2** (R1 walks the stiff R2 to the glass, 3.4-5.5 s) still has 19 small failures:
  - R1's left palm is 3-5 mm off R2's back on 4 frames (the rule is 0-3 mm);
  - 2 mm of overlap between the bodies on 1 frame;
  - R2 position wobble of 2-7 mm on 14 entries around frames 88-94 and 129.
- I could not get these to 0 in the time available. They are millimetres and not visible at phone size, but under the rules this scan has not passed.

## 2. Reference camera check (style/compare_reference.py)
OUT OF RANGE, full video (6 lines): still frames 5.2 % (ref <2.8), sideways speed low, fast moves every 2.6 s (ref 0.95-2.1), fast-move sharpness 1.24 (ref <1.21), pull-backs 15 % (ref >17).
OUT OF RANGE, first 4 s (4 lines): sideways speed low, no fast move, hard cut at 3.42 s.

The PLAN asks for hard cuts and calm close camera work, and CLAUDE.md section 6 says "when in doubt, slower". I improved the pull-back share (new shot-1 opening pull-back reveal) but did not force faster moves. Not all lines PASS.

## 3. Independent review (fresh session, did not make the animation)
The reviewer saw the voice timings, PLAN, CLAUDE.md, UPDATES.md, all 15 contact sheets, 16 keyframes and the grip/impact close-ups.

| Beat | Real human doing what the voice says? | Reviewer's main point | What I did |
|---|---|---|---|
| 1 walk (f1-82) | YES | calm walk, glass reads | added the pull-back opening |
| 2 tip & walk (83-133) | NO | R1's hands not clearly visible on R2 | not fixed (residual, see above) |
| 3 "3 inches" (134-190) | NO | bar on the glass, not the gap; f171-190 empty glass | FIXED: camera now keeps glass, bar and forehead centred the whole shot |
| 4 brick (191-251) | NO | one-handed; brick beside the open hand once upright | not changed: palm contact scans 0-3 mm, one hand per SHOTS.md |
| 5 throw (252-303) | NO | brick in front of the face in the wind-up; slow-mo flight | checked: the brick stays at least 4.8 cm from his face (it is only in front of it from the camera); slow-mo ride is in the PLAN |
| 6 head into glass (304-371) | NO | birds before impact; green-grey tint | FIXED birds (now from f334). The tint is the glass: the camera is inside the bank looking through it (PLAN) |
| 7 entranceway (372-440) | NO | R2 neck about 80 deg sideways; R1's head through R2's head | FIXED: neck tilt capped at 18 deg and smoothed; R1 moved 20 cm aside so the heads no longer overlap |

Reviewer items that the PLAN/PROMPT asks for (left as they are):
- dotted trajectory and target circle;
- 3" bar and tape;
- cartoon blood drops, tooth, birds (PROMPT: slight cartoon gore allowed);
- cinder-block pile under the bricks (a built small prop).

Not fixed (time):
- one-hand brick;
- the R1 arm looks long and boxy through the wide lens in the throw (bone lengths scan constant);
- the overexposed face at f231-232;
- the second review round.

**A second independent check was not run** because of the 3 PM deadline.

## 4. Render times
- Shot frames: Cycles CPU 10 samples 270x480 + PS1 post to 540x960, about 2.5-3.4 s/frame; the full 440 frames took about 25 min (4 cores, shots in parallel). The re-renders of shots 1, 3, 6 and 7 after the review took about 25 min.
- Final assembly to 1080x1920 (nearest-neighbour) with the audio mix: 19 s.
