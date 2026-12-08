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
| 6 | 68 | 7 | shard_inside_R2 x7 | R2_through_glass_hole x49; R2_head_roll_dizzy x3; R2_tips_on_toes x2 |
| 7 | 69 | 0 | - | R2_through_glass_hole x37; R2_head_roll_dizzy x69 |

TOTAL failures: 26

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
- **Shot 6** has 7 failures: flying glass shards from the (now bigger) hole graze R2 by 1.7-2.8 mm on 7 frames (308-342).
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
| 7 entranceway (372-440) | NO | R2 neck about 80 deg sideways; R1's head through R2's head | FIXED (round 3): the whole head is now within 12-17 deg of the spine (was 35-50 deg: the sideways tilt was capped, but the forward bend was not); R1 moved 20 cm aside so the heads no longer overlap |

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

## 3b. Review round 2 (same reviewer, after the first fixes)
- **FIXED:**
  - R1's head through R2's head;
  - birds before the impact;
  - the beat 1 opening (YES).
- **STILL THERE (reviewer):**
  - R2's head looked rolled 60-80 deg. I measured 35-50 deg head-vs-spine and fixed it afterwards (round 3, above); the reviewer has not re-checked that fix.
  - Shot 3 bar/gap framing: the reviewer still sees the bar on the glass and too much empty glass at f171-190.
  - Hole beside the head instead of around it (shot 6).
  - The shot 2 carry (hands not visible) and the one-hand brick grip.
  - In the throw: the stretched-looking arm, the brick in front of the face, and the slow-mo hang.
  - The throw release is 0.45 s after the word "throw".
  - No proud nod in shot 7.
  - Overexposed face f231-232, light pop f74-82, R1's top-of-frame entry f215-220.
  - The cinder-block pile looks like a plain grey box.
- **Reviewer asks the owner to OK the green-grey glass tint in shots 6-7.** It comes from the camera being inside the bank looking out through the glass, and R1 shows through the glass as a faded figure. PROMPT.md places the camera there but doesn't mention the tint.

**Bottom line:** the review does NOT pass beats 2-7. This final goes out because of the 3 PM deadline with the problems above still open, and I'm saying so plainly.

## 4. Render times
- Shot frames: Cycles CPU 10 samples 270x480 + PS1 post to 540x960, about 2.5-3.4 s/frame; the full 440 frames took about 25 min (4 cores, shots in parallel). The re-renders of shots 1, 3, 6 and 7 after the review took about 25 min.
- Final assembly to 1080x1920 (nearest-neighbour) with the audio mix: 19 s.

## 5. Owner changes 2026-12-07 (after the first final)
- **Shot 1:** the camera is in front of the robbers, showing their faces (it used to show their backs).
- **Shot 5:** the camera is behind the thrower and follows the brick in, zooming on the hit to the back of R2's head.
- **Shot 6:** starts zoomed in on the head hitting the glass.
- **Shot 7:** the camera is inside the bank, facing out through the broken hole.
  - R1 steps up behind the hole and gives a thumbs-up with the PSX rigged hand from the repo.
  - He grins and winks twice.
  - The arm raise is CMU mocap (`wave` 3.2-3.75 s), because `wave_hello` failed the knee scan.
- Re-scanned after the changes: shots 1, 5 and 7 have 0 failures.
- **Not re-reviewed** by the independent reviewer after these changes.

## 6. Owner changes 2026-12-08
- `outputs/brick_final_fast.mp4`: the whole video plays at 1.3x speed (14.1 s, 30 fps). The audio is time-stretched with the pitch kept. The voice ends at 13.3 s, 0.8 s before the end.
- Voiceover: a heavy PS1 voice (pitched down to 0.9, 11 kHz / 8-bit crunch, low-pass 4.2 kHz, compressed). It is about 10 dB louder than before and boosted 1.8x in the mix, with stronger ducking of the music.
- `outputs/brick_final.mp4` (normal speed, old voice) is kept.

### Owner change 12-08: PS2-style subtitles
- scripts/make_subs.py builds audio/brick_subs.ass from brick_words.json (Whisper word times / 1.3): white bold DejaVu Sans, black outline + drop shadow, 1-3 words per line, lower-middle.
- Burned in at 540x960 before the nearest-neighbour x2 upscale (assemble.sh SUBS=...) so the edges look low-res like a PS2 game.
- Output: outputs/brick_final_fast_subs.mp4 (1.3x, PS1 voice).
- Owner rejected those (not PS1 enough); samples A-D in work/contact/ps1_sub_samples.png; owner picked **B**: yellow Unifont pixel text, hard 1px black shadow, no box, no fades. scripts/burn_subs_ps1.py draws it on the 270x480 grid onto work/frames_subs, then assemble.sh SPEED=1.3. Replaces outputs/brick_final_fast_subs.mp4.
- Voice: owner rejected voice samples A-M; uses the exact PS1 voice approved on snakebite_short (audio/ps1_voice_snakebite.py: 200-3900 Hz band, 12 kHz sample-and-hold, 8-bit, soft clip, SPU echo). brick_mix.wav rebuilt (VOICE_GAIN 1.8, DUCK 0.75); outputs/brick_final_fast_subs.mp4 rebuilt.
- 'Still not enough': heavier PS1 voice samples P/Q/R (work/contact/voice4); video rebuilt with Q (7 kHz, 6-bit, clip 4, 300-3000 Hz, echo x1.4).
- Owner: heavier voice -> sample R (5.5 kHz, 5-bit, clip 5, 350-2600 Hz, echo x1.5) on the main voice AND the ending line.
- Owner: ending added (ending/make_end.py): owner's CCTV clip, 3 s of the brick throw + hit (src 5.8-8.8 s) at 0.65x to fit the owner's ElevenLabs line, timestamp/logo/"Camera 01" cropped off, blurred-fill vertical, style-B subs, thud at impact. outputs/brick_final_with_ending.mp4 (19.0 s).
- Owner: voice less heavy -> back to Q (7 kHz, 6-bit) on main + ending. PS1 SUBSCRIBE button added to the ending (pops in 2.7 s, pixel cursor clicks at 4.25 s, turns grey SUBSCRIBED; blip + click SFX); ending 5.8 s, total 19.9 s.
- Owner: subscribe button also at the beginning (0.15-2.4 s over the sky, click 1.15 s) and no dead gap between the two parts: main cut 0.15 s after its voice ends (13.47 s), ending follows at once. scripts/final_join.py builds outputs/brick_final_with_ending.mp4 (19.3 s).
- Owner 12-08: 'less heavy PS1 sound' -> voice between snakebite and Q (9.5 kHz, 7-bit, clip 3, 250-3400 Hz, echo x1.2) on main + ending; 'make end 1.3 too' -> CCTV ending sped up 1.3x in scripts/final_join.py (END_SP, pitch kept). Main video remuxed with the new mix (frames unchanged). outputs/brick_final_with_ending.mp4 now 17.95 s.
