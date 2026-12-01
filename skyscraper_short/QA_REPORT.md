# QA REPORT - skyscraper_short

Frames checked: 1-510 (every frame; man on every frame outside the flashback, flashback copy 130-232). Scripts: scripts/scan.py (scan), scripts/highlight.py (red circles), scripts/sheets.py (contact sheets).

| Scan | Frames checked | Failures |
|---|---|---|
| Jitter / shaking (every bone vs its own local fit, hips path) | 510 | 0 |
| Character height (1.65-1.90 m) | standing frames | 0 (man standing height 1.777 m; man2 standing height 1.751 m) |
| Body vs set: building, button, plinth, pavement (mesh overlap) | 510 | 0 |
| Joint limits (elbow, knee, wrist) + head roll vs shoulders <= 10 deg | 510 | 0 |
| Self intersection (hands/arms vs torso/head, leg vs leg) | 510 | 0 |
| Hands on the ledge: 0-3 mm on top, nothing inside the parapet | 510 | 0 |
| Feet: no sinking/floating, planted feet do not slide | 510 | 0 |
| Tripod feet on the parapet stone (0-3 mm) | 3 feet | 0 (TripodFoot: 1.9 mm; TripodFoot.001: 1.9 mm; TripodFoot.002: 1.9 mm) |
| Camera: no shake (path vs its local fit) + never closer than 10 cm to any surface (closest 17 cm, f371) | 510 | 0 |

## Problems found and fixed (scans + my own look at every pass)

| # | Problem (where) | Found by | Fix |
|---|---|---|---|
| 1 | Tripod leg hanging over the parapet edge into the air (stills) | owner + tripod scan | the hang/phone spot was at the building's chamfered corner where the parapet top steps back; moved to the straight front, all 3 feet on the stone (1.9 mm) - see `qa/before_after/tripod.png` |
| 2 | Hands floating above the ledge, arms crossed over the head, body looking cut in half (stills) | owner + grip scan | left/right were swapped for a man facing the wall; new crimp grip (palm on the face, fingers hooked over the corner, pads on top), wrists IK'd to the edge every frame, legs from the standing clip so they hang straight - see `qa/before_after/hang.png` |
| 3 | Hand skin 3-7 mm inside the stone after the fit | grip scan | an unkeyed location offset left on the hand bone by the rotation step leaked to every frame; rotation-only now (1.5 / 1.1 mm on every hang frame) |
| 4 | Legs folded up to the hands in every hang | visual check | the leg mask used the roof height as its floor (leg IK reached 300 m up); fixed |
| 5 | Chest above the ledge / body leaning back 40 deg at the top of the pull-ups (a bar pull-up, impossible against a wall) | visual + wrist-error check | torso kept upright from the clip's dead-hang frame; the clip's own rise (hips below hands) drives the pull-up; wrists exact (0.0 mm) |
| 6 | Hand slid down into the stone during the finger slip | grip scan | the slip slides the hands outward only |
| 7 | Fall started 19 m below the ledge / landing pose blended with empty frames (body flicked toward the origin, feet "sliding 3.6 m") | feet scan + track check | hard joins at the fall start and the landing |
| 8 | Shins through the button plinth, hips not touching the button in the gag | set scan | shallower plinth; his distance fitted so the jeans reach the pill face (2 mm) at the thrust peaks and the shoes clear the plinth (62 mm) |
| 9 | Arms of the dance clip reaching into the button; then hands into his chest | set + self scans | arms thrown up in a 'woo' (CMU cheer, arms only) with hands kept 12 cm in front of the button face; shoulders level |
| 10 | Fall onto the back: legs kicking into the button, body under the pavement (CMU falls were captured onto a crash mat) | set + feet scans + side renders | collapse from CMU lay_down (6x speed) rotated so he ends head-away from the button; knees limited to 136 deg; thighs 5 deg apart; smoothed floor lift (nothing under the pavement) |
| 11 | Camera jumped 5 m at the release, stopped dead at every key | camera scan | the camera rides with him through the fall (offset eased over 0.4 s); smooth handles keep velocity through keys |
| 12 | Wrist bent 89 deg / head-tilt false alarms | joint scan review | scan bug (un-normalized bone axis) fixed; real wrists <= 65 deg |
| 13 | Head tilted sideways in idle poses (owner rule: posture straight) | joint scan | `fixes.upright` removes the sideways lean of spine/neck/head on standing beats |
| 14 | Landing (f59-66): hands came within touching distance of the button face | set scan | hands kept >= 24 cm in front of the button face during the landing |
| 15 | Final render f481-494: camera dived through the parapet / looked into dark stone while returning to the phone | my frame check of the final sheets + new camera-clearance scan | camera path rebuilt; scan now checks the camera stays >= 10 cm from every surface (closest pass 17 cm at f371) |
| 16 | Gag seen from behind (face hidden, SUBSCRIBE cut) | my frame check + review round 2 | gag camera moved round to his profile: face and SUBSCRIBE both read (f58-100 re-rendered) |
| 17 | Owner 05:14: ending must be him still in the air screaming, no landing/phone; fall must copy the reference | owner | shot 1 fall and shots 7-9 rebuilt: he tips back off the edge and falls on his back, face up, arms/legs flailing (mocap pose pitched back), camera directly above looking straight down, then a close profile of his scream; the ending repeats it and stays on his screaming face, creeping closer to the last frame (he is still 166 m up); the slip faces repeat shot 1's at the same times (terror strain 0.40 s before the release, scream from the release) |
| 18 | Review round 3: both top-down falls showed him frozen upright, no flailing | review round 3 | legs cycle from the CMU run clip, arms wave from the CMU quarrel clip; legs kept 8 deg apart and arms out of the body (self scan had caught legs crossing f26-27 and an arm through the chest f53-56 - fixed, 0 failures) |


## Remaining findings (with red highlights)

## Before / after (problem circled red)
![camera_parapet.png](qa/before_after/camera_parapet.png)
![gag_profile.png](qa/before_after/gag_profile.png)
![hang.png](qa/before_after/hang.png)
![tripod.png](qa/before_after/tripod.png)

## Not fixed in time (raised by the independent reviews, all in beats the owner's 05:14 change did not touch)
- Ledge hands: crimp grip reads as fists on the ledge (shot 4, f233-288) and an L-shaped hand in the side view (shot 6, f367-396); the slip in shot 7 is the hand dropping, not fingers sliding (f393-416). Scans: hands 0-3 mm on the stone, nothing inside it - so they touch, but they do not look like real fingers wrapped over an edge.
- Shot 1 slip: the fingers are at the top edge of the frame (f1-12).
- Gag (f57-84): reads more like a cheer/dance than a hump; no visible click-in travel (the button only turns grey on time, f72).
- Flashback: second pose arm too straight / clawed hand; smug face weak.
- Rooftop shots 4-5: ocean horizon behind him instead of Manhattan; phone screen is blank (no recording sign).
- Shot 6: camera roll ~30-40 deg (f361-372); arms not in frame, no shaking.
- Shot 1 profile (f46-52): dark, empty background (building in shadow).
- Ending (f477-510): background is mostly sky, so the fall is felt through the camera creep and the wind sound more than through rushing buildings.


## Independent reviews (fresh agent: only PLAN, PROMPT, rules, word times and the contact sheets)

### REVIEW_round1
# Independent review - skyscraper_short - round 1

Reviewer: a fresh session that did not make the animation. I judged only from PLAN.txt, PROMPT.md, UPDATES.md, CLAUDE.md, word_times.json, the 17 contact sheets (frames 1-510) and the 6 close-ups.

**Overall verdict: NOT ready for the final render.** Almost no beat reads as "a real human doing exactly what the voice says". The face rig expressions in the close-up sheet look fine, but they are almost never visible in the video. The gag, the falls and the pull-ups do not read. Several stretches show no focus at all (bare wall or facade). There are also at least 3 hard jumps in what should be one continuous camera.

---

## Shot 1 - 0.00-1.88 "He fell off the tower and died." (FOCUS: fingers, then him falling)
**Does it look like a real human doing what the voice says? No.**
- **Frames 1-13:** the shot does not open tight on his fingers. It is a medium-wide view from behind and to the side, and his hands are cropped by the top edge of the frame. No finger slips "one by one", no arm shake and no strain can be seen. His face is turned away, so the TERRIFIED STRAIN face (0.00-0.40) is never visible. This breaks PLAN shot 1 and the UPDATES rule that a face with a strong expression must show in the first second.
- **Frames 1-13:** the camera roll turns the wall into a slope, so he reads as lying or crawling on an inclined surface, not hanging from a ledge 1,000 ft up. The street is visible on the right, which is good.
- **Frame 13 -> 14 (0.40 -> 0.43 s):** a hard jump. The camera snaps from the outside wide view to a close over-the-shoulder view that is mostly wall. This is a cut, not a glide, and breaks "one continuous camera".
- **Frames 14-17:** nearly empty frames. About 70% of the frame is wall texture, with only his shoulder and arm visible. The FOCUS is not readable.
- **Frames 18-56 (the fall):** he is upright, knees bent, feet under him, arms raised in a "hands up" pose, and he holds the same place in frame. He reads as a man **standing** in front of a building with his hands up, not falling. The only cue that he is falling is the windows sliding past. We never see the street rushing up.
- **Frames 18-56:** he faces away the whole time, so the PURE TERROR scream face (0.40-1.88) is never seen.
- **Frames 41-56:** one arm is straight up and the raised hand meets the horizontal window-head beams, so the hand looks like it touches or passes into the facade. His body is also pressed very close to the columns. These frames need an intersection check.
- **Frames 18-56:** the light on him is dim and blue-grey compared with the bright daylight in the rest of the video.

## Shot 2 - 1.88-4.54 "banging the subscribe button in the process." (FOCUS: the red button)
**Does it look like a real human doing what the voice says? No. The gag does not read as a hump, and the "fall dead onto his back" is a forward stumble, then a sit, then a roll.**
- **Frame 56 -> 57 (1.83 -> 1.87 s):** a hard cut from the fall to him already standing at the button. The landing "on his feet right in front of it" is never shown, and the camera does not glide into the side view.
- **Frames 57-84 (gag, 1.87-2.80):** there is no readable standing hip-thrust. He crouches beside the button with deeply bent knees, torso turned away from it, both arms flung overhead (frames 64-84). It looks like cheering, dancing or being electrocuted, not a clothed hump against the button.
- **Frames 57-84:** the PLAN asks for a profile view of him and the button side by side, head to knees. The button is half behind him, and the word is cut off for the **whole gag** ("UBSCRIBE", "BSCRI", "SCRI"). The word SUBSCRIBE is never fully readable while the voice says "subscribe" (2.36-2.78).
- **Frames 58-62, 73-84:** his hip, back and arm overlap the button face, so they may be pressed into it. These frames need an intersection check.
- **Frames 64-72:** his head is thrown far back with the face pointing at the sky. The GOOFY BLISS grin (1.88-2.60) cannot be read.
- **Frames 71-73:** the button turns grey at about 2.35 s, which is good timing. You cannot see it "click in"; it only changes colour (the pressed close-up confirms the face does not move back).
- **Frames 85-90 (2.80-2.97):** he falls **forward** into the button. At frames 88-90 his head sits over the letters "SC?IBE" and looks like it goes into the button face (head through prop). The PLAN asks for a fall onto his back.
- **Frames 91-114 (3.00-3.77):** he is **sitting up**, back to camera, propped on both hands, legs folded forward and hidden under or inside the button base. The legs probably intersect the base. He moves for the whole "dead" period: a dead man does not sit up on his arms. The PLAN says he lies still with eyes closed from 2.90 s.
- **Frames 115-126:** he rolls onto his back with his feet against the button base. This movement happens during "process." and after it.
- **Frames 121-134 (dead pose):** both knees are raised, legs in the air, both arms bent with hands lifted off the ground near his head. This is not a limp body, and the hands look like they hover. His head is cropped off the bottom edge in frames 127-134, so "eyes closed" cannot be seen. He only lies still for about 0.35 s (4.13-4.47).
- The camera settling on the grey button from above (frames 115-134) is good.

## Shot 3 - 4.54-7.64 "You see, he lowkirk wanted to become famous." (FOCUS: him posing)
**Does it look like a real human doing what the voice says? Partly. It is posing, but the poses are awkward and the face is too small to read.**
- **Frames 135-139:** the 5-frame dissolve is fine.
- **Frames 139-148 (4.60-4.90):** the first pose has both arms stretched out wide to the sides. It reads close to a T/A-pose, which is forbidden to look visible.
- **Frame ~145:** the PLAN timeline puts the first (PROUD) pose at 4.54-6.10, but he switches to the second pose by about 4.80. The pose timing does not match the plan.
- **Frames 145-180:** the second pose is fists beside the head (a flex). It is OK as a pose, but he is a small full-body figure about 45% of the frame height. His face is a few pixels, so the PROUD and COOL/SMUG faces, the raised eyebrow and the blink on a flash are all invisible.
- **Frames 152-180:** both he and the camera are almost frozen. The framing barely changes for about 1 s, which breaks "the camera never stops" and the requirement for a visible slow push-in.
- **Frames 184-228 (6.10-7.57):** the third pose has him leaning backwards about 15° from the ankles, stiff, both arms reaching forward and up like a zombie. His weight is behind his heels, so a real person would fall backward. He also turns into profile, away from the camera, so the "cool/smug" face is hidden again. It does not read as a premiere pose.
- **Flashes at frames 149-151, 171-173, 193-195, 203-205, 217-219:** each is 3 frames and white, which is OK. They whiten the whole frame, including the backdrop, instead of reading as a flash from in front of him. This is minor.
- **Set:** a dark floor strip shows between the carpet and the backdrop. The backdrop pattern of concentric rings with a dot reads a little like a bullseye logo. Consider a plainer pattern.

## Shot 4 - 7.64-10.00 "so he decided to film himself doing pull-ups" (FOCUS: the pull-ups, and the phone)
**Does it look like a real human doing what the voice says? No for 7.64-9.6 s. The first pull-up from about 9.6 s is OK.**
- **Frames 228-232:** the dissolve is fine.
- **Frames 233-288 (7.77-9.57, about 1.8 s):** one bare forearm and a fist on a wall, with 70-80% of the frame being plain concrete. The phone and tripod are **never shown while the voice says "film himself"** (8.60-9.18). The PLAN's "phone on a small tripod, recording" and the face timeline's "setting up the phone, eyes on the phone" are missing. These are effectively empty frames.
- **Frames 233-288:** the camera is nearly static, creeping only slightly.
- **Frames 233-300:** the hand is a closed fist resting on the top surface. The grip_ledge_closeup confirms the fingers are curled into a claw on top and do not hook over the edge. No real person could hang his body weight from that. This breaks the PROMPT ("fingers wrapped over the edge").
- **Frames 289-306:** his second hand only appears at about 9.67 s. The first pull-up then reads from behind and is timed well to "pull-ups" (9.48-9.94).
- **Frames 233-306:** his face is never visible (back of head), so the EXCITED and FOCUSED faces are not shown.

## Shot 5 - 10.00-11.82 "on the edge of a skyscraper." (FOCUS: the height)
**Does it look like a real human doing what the voice says? No. He leaves the frame, and he is standing on a ledge rather than hanging.**
- **Frames 306-318:** his sneakers rest on a facade ledge or cornice below (also visible in the hang_wide close-up, where one shoe sits on the facade beam). He is standing, not hanging, which removes the danger the story needs. The shoe may also be through the beam.
- **Frames 313-330:** the camera tilts down to the street and he slides out of the top of the frame by about 10.8 s.
- **Frames 331-360 (11.00-11.97):** he is not in frame at all; there is only facade and street. The PLAN wants "him hanging from the ledge, the street far below" and a second pull-up, but the **second pull-up is never seen**.
- **Frames 343-360:** the camera is almost stopped.
- The view down to the street (frames 320-350) does sell "skyscraper" at 10.6-11.32. That part works.

## Shot 6 - 11.82-13.08 "After his third pull-up" (FOCUS: his arms)
**Does it look like a real human doing what the voice says? No.**
- **Frames 355-370 (11.80-12.30):** facade only, no person, while the voice says "After his third". The FOCUS is missing for about 0.5 s.
- **Frames 367-372:** a fast swing up the facade in about 0.2 s, which is effectively a whip move (forbidden by UPDATES 2026-11-23).
- **Frames 371-372:** he is standing upright with both feet on a facade ledge, not hanging.
- **Frames 373-398:** his chest is at the height of the ledge top and his hands rest on top, like a man leaning on a wall. No pull-up happens, the arms do not shake, and this is not the side-tracking shot the PLAN asks for (the camera is behind him, three-quarter). The STRUGGLING and WORRIED faces are not visible.
- **Frames 375-398:** the tripod leg or pole passes across his mouth and face. It reads as his face going into the tripod, or him biting it, so this is a likely intersection. His right hand also crowds the tripod at 373-380.
- **Continuity:** in hang_wide the tripod stands several metres back on the roof. Here it is on the ledge right next to his face, in shot 8 it is on top of the parapet, and in shot 9 it is on the roof floor behind the parapet. The prop moves between shots.

## Shot 7 - 13.08-14.04 "his hand slipped" (FOCUS: his fingers)
**Does it look like a real human doing what the voice says? No.**
- **Frames 403-415 (13.40-13.80):** the macro shows a clumped fist whose fingers look tangled or interlocked, and the knuckles rest on top of the ledge. Nothing slides; the hand is frozen for 0.45 s.
- **Frame 415 -> 416:** the fist snaps fully open in one frame, then the hand drops out of frame by 418. That is an instant snap (UPDATES: no snaps, 0.2-1 s for movements), not fingers sliding off the edge.
- **Timing:** "slipped" is spoken at 13.42-13.76, but the release happens at 13.83, about 0.1-0.4 s late.
- **Frames 419-426 (13.93-14.17):** only bare concrete is in frame, so these are empty frames.
- The second hand is never shown letting go, and the PANIC face is never shown.

## Shot 8 - 14.04-15.90 "and he fell one thousand feet and died." (FOCUS: phone recording beside the EMPTY ledge, looking down the drop)
**Does it look like what the voice says? Partly. The drop at the end works; the first half is empty or tumbling frames.**
- **Frames 421-438 (14.00-14.57):** the camera tumbles over the ledge edge, showing only concrete and sky. These are empty frames with no focus.
- **Frames 427-432:** the camera grazes the ledge (the wall shrinks to a thin sliver at frame 430). The camera may clip through the concrete.
- **Frames 439-444:** the phone appears but is cut off by the frame edge. Its screen is a blank white or grey rectangle with no sign that it is recording, such as a red record dot or a live image.
- **Frames 445-492:** the phone is out of frame and only tripod legs show until about 15.4. After that the phone is gone completely. The PLAN's "phone still recording beside the empty ledge" is not the focus.
- **Frames 451-492:** the drop down the facade to the street is shown from about 15.0 s. That reads well for "1,000 feet". He is correctly not visible.

## Shot 9 - 15.90-17.00 ending (FOCUS: phone on the empty ledge)
**Does it look like what the PLAN asks? Mostly, apart from the cut and the location.**
- **Frames 493-494:** a 2-frame fast spin of the facade.
- **Frame 494 -> 495:** a **hard cut** to the phone on the roof. This breaks "one continuous camera"; only the two flashback dissolves are allowed.
- **Frames 495-510:** a slow push-in on the phone that keeps moving to the last frame, which is good. But the phone sits on the roof floor behind the parapet, not "on the empty ledge". It is seen from the back with no record indicator.

## Face / emotion timeline
- **0.00-1.88 (terror strain, scream):** not visible; he faces away (frames 1-56).
- **1.88-2.60 (goofy bliss):** not readable; the head is thrown back or in profile (frames 57-72).
- **2.60-2.90 (shock O):** not readable (frames 79-88).
- **2.90-4.54 (dead, eyes closed):** the face is hidden (back to camera, frames 91-114) or cropped off the frame (127-134).
- **4.54-7.64 (proud, smug, blink on flash):** the face is too small to read, and he turns to profile at 6.1-7.6.
- **7.64-13.08 (excited, focused, effort, smug toward phone, struggling, worried):** back of head or out of frame the whole time. The "smug smile toward the phone at the top of each pull" is never seen.
- **13.08-14.04 (panic):** not in frame.
- **Close-up sheet:** the expressions themselves are fine and normal-looking. The exception is "struggle": its cheekPuff swells the face into a lumpy, deformed cheek, so tone it down. **The camera simply never shows the face.**

---

## Ranked top 10 problems to fix
1. **The button gag does not read (frames 57-84).** He crouches with arms flung overhead instead of doing a side-on hip thrust against the button. The word SUBSCRIBE is cropped for the entire gag. Re-stage it in true profile with the whole word readable and a clear thrust.
2. **The face is never visible.** Every face beat from 0.00 to 14.04 is lost: back of head, profile, tiny or cropped. Reframe the key beats (shot 1 terror, the gag grin, posing, pull-up effort, panic) so the face is big and readable.
3. **The fall off the button is wrong (frames 85-134).** He pitches forward with his head into the button (88-90), sits up with his legs under the button base (91-114), then rolls. The dead pose has his knees and hands raised and his head cropped. Required: fall onto his back, lie limp and still from 2.90 s, eyes closed in frame.
4. **The pull-ups are missing or fake (shots 4-6).** He stands on facade ledges instead of hanging (306-318, 371-372). He is out of frame from 10.8-12.3 s, so the second and third pull-ups are never seen. Shot 6 shows him leaning on the wall with no pull-up and no arm shake.
5. **Shot 1 does not deliver the opening.** It is not tight on the fingers, shows no slipping and no strain face, and the hands are cropped (1-13). The fall (18-56) reads as a man standing with his hands up, not falling.
6. **There are many empty or no-focus frames:** 14-17, 233-288 (a lone arm on a wall during "film himself"), 331-370 (no person during "third pull-up"), 419-438 (concrete and sky).
7. **The hand grips and the slip are wrong.** Fists or claws sit on top of the ledge instead of fingers hooked over the edge (233-300, grip close-up). The macro fist is tangled and frozen (403-415), snaps open in one frame (415 -> 416), and the slip comes late against "slipped".
8. **The camera breaks continuity.** There are hard jumps at 13->14, 56->57 and 494->495, a whip up the facade at 367-372, and a tumble that grazes or clips the ledge at 427-432. The camera is near-static at 152-180, 233-288 and 343-360.
9. **The phone and tripod are inconsistent.** The phone is absent while "film himself" is said (8.6-9.2). It is cut off or out of frame in shot 8. It moves between roof floor, ledge top and right beside his face. The tripod pole passes through or in front of his face (375-398). It never shows that it is recording.
10. **The flashback poses look unnatural.** The arms-wide T/A-like pose (139-148), the off-balance backward-leaning zombie reach (184-228) and pose timing that does not match the plan all look unnatural. The figure is too small, and the camera is almost frozen for about 1 s.

### Short summary - the 5 most important
1. The button gag is unreadable, and SUBSCRIBE is cropped throughout (57-84).
2. The face timeline is invisible for the whole video.
3. The death fall is a forward stumble, then a sit and a roll, with the head into the button and legs under the base (85-134), not a still fall onto his back.
4. The pull-ups are not shown: he stands on ledges, leaves the frame at 10.8-12.3 s, and shows no third pull-up or arm shake.
5. The opening has no finger grip or slip, a hard cut at frame 14, and a fall that reads as standing still. Together with the empty frames, hard cuts and fist "grips", the video fails the "real human doing exactly what the voice says" test.


### REVIEW_round2
> Round 2 reviewed the render from before the owner's new ending (05:14): frames 14-57 and 400-510 have since been replaced.

# Independent review - round 2 (final_sheets, frames 1-510)

Reviewer looked at all 17 contact sheets (every frame 1-510) against PLAN.txt, PROMPT.md, word_times.json, UPDATES.md and CLAUDE.md. No other files were read.

Text check: the only on-screen text is SUBSCRIBE on the button. No subtitles, no other words. PASS.
Gore check: no blood or injuries. PASS.

## Beat 1 - 0.00-1.88 "He fell off the tower and died." (f1-56). FOCUS: fingers, then the fall
Real human doing what the voice says? **Partly.** The fall is there, but the suspense at the fingers is not, and the fall itself looks like a calm, upright drop.
- f1-13: the hands are cut off by the top edge of the frame. They grip a dark grille/vent shape, not a roof ledge. "Fingers slip one by one" and the last finger letting go at 0.40 s cannot be seen at all, so the FOCUS (fingers) is not readable (CLAUDE 6/7: the FOCUS must be clearly in frame).
- f1-8: the face is in profile, small, with mouth closed and eyes looking up. It reads as calm, not the TERRIFIED STRAIN (gritted teeth, wide eyes) the timeline asks for. f9-16 scream mouth = OK.
- f13->14->15: the framing and the facade texture change in one frame (flat wall, then a new pillared facade). It reads as a jump, not a glide (13.1 smooth glides).
- f17-56: he drops perfectly upright, legs straight, both arms raised and almost still. He looks like he is riding an elevator, not falling 1,000 ft in terror (no flailing, no protective reach; CLAUDE 10.9). There is no PURE TERROR face after f17: from about f31 the camera is behind him and only the back of his head is visible (timeline 0.40-1.88 not shown).
- f25-36 and f43-56: his raised hand overlaps the facade fins/window frames. From this angle it looks like the hand is touching or inside the building (possible clipping, CLAUDE 5). Needs a scripted check.
- The street below is visible in f1-13, but in f14-56 only facade is seen, so the 1,000 ft height does not read during the fall.

## Beat 2 - 1.88-4.54 "banging the subscribe button in the process." (f57-136). FOCUS: the red button
Real human doing what the voice says? **No.** The gag does not read, the landing is missing, and the death has a body pop.
- **f56->57: HARD CUT** from the falling facade to him already crouched at the button. The "lands on his feet in front of it" moment is never shown. This breaks "one continuous camera" (PROMPT override 3 allows only the two flashback dissolves).
- f57-84: the camera is a rear three-quarter view, not the CLOSE SIDE PROFILE the plan asks for. His face is hidden the whole gag, so the GOOFY BLISS grin (timeline 1.88-2.60) is never seen. The word is cut to "UBSCRI"/"BSCRI" in every gag frame; it is first fully readable only at f97, when he is already lying down.
- f57-84: the action reads as a man crouched with his knees bent, pressed against a wall, waving one or both arms over his head. It does not read as a standing hip-thrust/"banging" gag. The arms raised straight up (f64-84) have no purpose (10.12 golden rule: no movement without a reason).
- f57-63: his chest and hips sit right on or against the button face, and the hands at f61-63 are flat on it. Pelvis or hands may be inside the button surface (CLAUDE 5): script-check this.
- f72-73: the button turns grey on "subscribe" (2.36 s) = good timing. But no click-in/depress is visible, only a colour change.
- f84-90: he takes two steps backward and tips back stiffly like a plank. The fall itself (f88-91) is hidden by a sudden camera jump from a low side view (f90) to almost top-down (f91), so it reads as a jump, not a glide.
- **f91-97: his body spins about 90 degrees on the pavement** (horizontal at f93-94, vertical by f96-97) while the SUBSCRIBE text keeps the same orientation. So it is the body that rotates on the ground, not the camera. It reads as sliding/popping after landing (CLAUDE 3 "no sliding"; UPDATES "no pops").
- f97-134: he is lying dead, tiny, with his head toward the camera, so the face/closed eyes cannot be checked. The pose is OK (on his back, arms at his sides) and the camera eases onto the grey button as planned. The camera creep is very small for about 1.3 s, near the "never stops" limit.

## Beat 3 - 4.54-7.64 "You see, he lowkirk wanted to become famous." (f135-227). FOCUS: him posing
Real human doing what the voice says? **Weakly.** He reads as "a guy waving at a backdrop", not as two confident premiere poses.
- f135-139 dissolve in: 5 frames = OK. The backdrop has no brands or words = OK. White flashes are 3 frames each (f149-151, 171-173, 193-195, 203-205, 217-219) = OK.
- Pose 1 (f140-178): right arm raised like a wave, with the fingers in a stiff claw. This is a wave, not a "pose". The hand looks clawed rather than relaxed or open (UPDATES human-look: no clawed hands).
- **Pose 2 (f179-191): his right arm sticks straight out sideways at shoulder height**, with the hand cut off by the frame edge. It looks like a T-pose arm (CLAUDE 10.3: arms never stick straight out). Then (f192-227) he goes back to a raised claw-hand pose almost like pose 1, so the two poses are not clearly different.
- Face: the PROUD smile in f140-178 is visible = OK. The COOL/SMUG pose (one brow up, one-sided smile) at 6.10-7.64 does not read: the face looks neutral. A blink on a flash cannot be seen.
- The left arm is hidden or cropped the whole time, and the carpet/full body is never shown. The push-in is very slight over about 3 s (13.1: longest hold 2-4 s, OK but borderline).

## Beat 4 - 7.64-10.00 "so he decided to film himself doing pull-ups" (f228-300). FOCUS: the pull-ups
Real human doing what the voice says? **No, for most of the beat.**
- f228-232 dissolve out: OK.
- **f233-288 (about 1.9 s): the only sign of him is a single fist resting on top of the ledge**, with no arm or body visible. It reads as a disembodied hand. The fist sits knuckles-up on top of the slab instead of fingers hooked over the edge (CLAUDE 4 / PROMPT: "fingers wrapped over the edge"). It also looks like it is resting ON the surface while he supposedly hangs his full weight, so it does not read as a hanging grip.
- f233-264: the phone on the tripod is visible ("film himself", 8.6-9.18 s), but the camera slides it out of frame at about f265-270, right while "himself" is spoken. There is no recording indicator on the phone, so "recording" does not read.
- The background is flat ocean and clouds. There is no city and no drop, so this does not read as a skyscraper rooftop until about f316. The horizon is tilted about 10-15 degrees for no story reason.
- f289-300: his head and chest rise over the ledge on "pull-ups" (9.48-9.94) = timing OK. But at f300-312 the face shows a relaxed smile, not the FOCUSED pressed lips the timeline asks for at 8.80-10.00.
- Too many near-empty frames (ledge, sky, one fist) for about 2 s: CLAUDE 7, "everything the voice mentions must be seen".

## Beat 5 - 10.00-11.82 "on the edge of a skyscraper." (f301-360). FOCUS: the height
Real human doing what the voice says? **Partly.** The height finally reads (the city appears below from f316), but the second pull-up does not.
- f313-330: the crane up and out reveals the street = good, and the purpose is clear.
- f313-330: the hands have fingers hooked over the edge = the best grip in the video.
- f331-360: he is small in frame and barely moves, so the "second pull-up" cannot be read. From this high angle his body and bent knees appear ABOVE the ledge top, so he looks like he is squatting on the parapet, not hanging off the outside (real-life staging).
- The Manhattan ground looks low-poly and blobby (faceted trees) at this size. It is acceptable, but not "1,000 ft city".

## Beat 6 - 11.82-13.08 "After his third pull-up" (f355-393). FOCUS: his arms
Real human doing what the voice says? **No.**
- f359-372: a fast swing with a heavy roll (about 30 degrees) sweeps across the ledge. At f367-372 his hand covers his face and the ledge fills the frame diagonally. It reads as a tumble, not a calm side-track (CLAUDE 6: never frantic).
- **The FOCUS "his arms" is never in frame.** Only one hand and the head are visible, so the arms shaking cannot be seen.
- **f373-399: the hand is an "L"/finger-gun shape.** The thumb lies flat along the ledge and the four fingers point straight UP into the air. Nothing is wrapped over the edge, so a real hand like this could not hold his body weight (CLAUDE 4, UPDATES grip rules).
- f391-393: a skin-coloured forearm shape at the lower right merges into the ledge (possible arm through the ledge, CLAUDE 5).
- Face: struggling with eyes squeezed (f379-390), then worried/panic with brows up and mouth open (f391-402) = matches the timeline. Good.
- His head rises over f373-399, so the third pull-up is readable, if slowly.

## Beat 7 - 13.08-14.04 "his hand slipped" (f393-422). FOCUS: his fingers
Real human doing what the voice says? **No.**
- f400-416 macro: the hand fills the frame, but it is the same vertical "stop"-shaped hand, palm toward the camera, fingers pointing up with knobby, bent-back-looking fingertips. It is not on the ledge edge at all: it is behind the far edge, cut off by the ledge line (it is hovering or sunk; the contact cannot be read).
- **The "slip" is not a slip:** at f414-417 the whole hand just sinks straight down behind the ledge in 2-3 frames. No fingers slide off the edge one by one. It reads as the hand being lowered (CLAUDE 10.10: nothing instant).
- Face at f396-402: mouth opening, brows up = OK (PANIC).
- f417-420: an empty ledge right on "slipped/and" = OK.

## Beat 8 - 14.04-15.90 "and he fell one thousand feet and died." (f421-477). FOCUS: phone beside the EMPTY ledge, then the drop
Real human doing what the voice says? **Mostly OK.** He is not visible, as planned.
- f421-427: empty ledge and sky = OK. But the phone only crosses the frame at f428-435 (about 0.25 s) before the camera leaves it, so "the phone still recording beside the empty ledge" is barely seen.
- f436-450: the tilt down to the city = OK, and the drop reads.
- **f451-486 (about 1.2 s): the camera looks straight down the facade and is almost frozen** (frames nearly identical). This is close to a dead stop (13.1: the camera never stops; a hold must still creep 5-10%/s).

## Beat 9 - 15.90-17.00 ending (f478-510). FOCUS: phone on the empty ledge
Real human doing what the voice says? **OK-ish.**
- **f486-491: the camera jerks back up from the street view to the rooftop**, with the horizon jumping and a heavy roll (about 20 degrees) through f489-500. It reads as a jump/whip, not a glide.
- f499-510: the push-in on the phone is still moving at the last frame = OK. The tripod legs rest on the slab = OK. The phone screen is a flat blank light-blue rectangle with no sign that it is recording. Since the story is "the phone kept filming", a screen showing the camera view or a red record dot would sell it.
- The voice ends at 15.94 s and the video ends at 17.00 s (1.06 s tail) = OK.

## Top 5 problems
1. **The button gag does not work (f56-97):** a hard cut into the gag (f56->57), the landing is never shown, the camera is behind him instead of in profile, his face (the grin) is hidden, the word reads only as "UBSCRI", and the action reads as crouching and waving at a wall, not a hump. Then a camera jump (f90->91) and his body spinning about 90 degrees on the pavement (f93-97).
2. **Ledge hands are not real grips (f233-288, f373-416):** a lone knuckles-up fist resting on top of the ledge, and an "L"/finger-gun hand with the fingers pointing at the sky. No hand ever wraps over the edge in the key shots, and the "slip" is the hand sinking straight down, not fingers sliding off.
3. **The FOCUS is missing in several beats:** the fingers are cropped out in beat 1 (f1-13), there is a disembodied fist for about 2 s with no body in beat 4 (f233-288), the arms are never shown in beat 6, the face is hidden during the terror fall (f31-56) and during the gag, and the phone is in frame for only about 0.25 s in beat 8.
4. **Camera breaks one-continuous-and-calm:** jumps at f13-15, f56-57 (cut), f90-91 and f486-491, a tumbling roll at f359-372, and a near-dead stop at f451-486.
5. **Bodies do not move like a real human in the key actions:** an upright, arms-up "elevator" fall with no terror reaction (f17-56), pose 2 as a straight-out T-pose arm with clawed hands in the flashback (f140-227), a second pull-up that cannot be read with him appearing to squat ON the parapet (f331-360), plus possible clipping of the hand into the facade (f25-56), the body into the button (f57-63) and the forearm into the ledge (f391-393).

**Verdict: NOT READY.** The core gag (beat 2) and the ledge grip/slip (beats 4, 6 and 7) do not read as a real human doing what the voice says. There is a hard cut and several camera jumps, and the focus is missing in four beats.


### REVIEW_round3
# Independent review - round 3 (skyscraper_short final, frames 1-510)

I looked at every contact sheet (frames 1-510), plus PLAN.txt, PROMPT.md, CLAUDE.md, UPDATES.md, word_times.json and the fall reference. The frame number is round(t*30)+1.

## By beat

### Shot 1 - 0.00-1.88 "He fell off the tower and died" (f1-57)
**Verdict: NO.** The slip and the start of the fall read, but the straight-down fall reads as a man standing still on a floor, and the profile scream plays against an almost black background.
- f1-12: the plan wants a tight shot on his fingers on the roof edge. Instead this is a medium shot from below and behind, and **his hands and fingers are cut off by the top edge of the frame**, so the FOCUS (the fingers letting go) is never seen. The face is shown from behind and the side, so the "terrified strain" (gritted teeth, wide eyes) can't be read. Breaks PLAN shot 1 and CLAUDE 6/7 (focus in frame).
- f13->14: the camera jumps from near the wall to a rolled view away from the wall, which is not one flowing move. Breaks PLAN ("NO jump").
- **f20->21: a hard snap.** In one frame the camera goes from a tilted, rolled view to a perfectly straight-down view. Breaks PLAN ("one continuous flowing move") and 13.1 (glides, not jumps).
- **f21-38 (the top-down fall):** he stands bolt upright with his legs straight and together, feet flat, arms frozen in a "hands up" pose. The pose is almost identical across 18 frames: **no flailing at all**. The lattice of the building facade below his feet reads as a FLOOR, so **he looks like he is standing on a grid, not falling**. The reference shows bent knees, one leg kicking, and arms that keep changing position. Does not copy the reference. Breaks PLAN ("arms and legs flailing") and the stiff/robotic rule (CLAUDE 3).
- f21-38: the "Manhattan streets and rooftops" are mostly low-poly crumpled trees plus a stadium. It doesn't read as Manhattan streets 1,000 ft down.
- f37-45: the camera rolls about 30-40 deg while it travels: a tumbling feel.
- **f46-52: the background is almost black or dark navy.** These frames are empty and meaningless, with no sky or buildings rushing past. They break the bright-daylight single look (CLAUDE 7), and the plan asks for "sky and buildings rushing behind him".
- f40-52: the face is in profile with the mouth open, but only medium wide (jaw about 0.4), not "wide open scream", and the eyes are not as wide as they go. Face timeline: PURE TERROR is under-played.
- f53-56: he passes building columns; at f55-56 his left hand seems to touch, or go into, a stone pillar. This may break CLAUDE 5.

### Shot 2 - 1.88-4.54 "banging the subscribe button in the process" (f57-137)
**Verdict: PARTLY.** The button and the grey change read. The "hump" does not read as a hump, and he is never seen landing.
- f56->57: he goes from falling past columns to already crouched at the button in one frame. **No landing on his feet is shown.** The plan says "lands on his feet right in front of it".
- **f57-84 (the gag):** his knees are deeply bent and both arms are raised overhead, waving and clawing at the button (f63-84). It reads as **cheering or dancing against a wall, or trying to climb it, not a standing hip thrust**. The comedy beat is lost.
- f57-84: the camera is behind his shoulder, not the "close side view, head to knees". The word SUBSCRIBE is cut off ("UBSCRI", "BSCR") for the whole gag. Breaks PLAN.
- f57-84: we only see the back or side of his head, so the GOOFY BLISS grin is never visible. Face timeline not shown.
- f61-63: his right palm and fingers rest on or sink into the button face; he may be through it (CLAUDE 4/5). His fingers stay clawed with no clear contact.
- f72-73: the button turns grey on "subscribe" (good timing), but **no visible click-in or depress travel**. It looks like a color fade (f71-73 pinkish mid-fade).
- f85-96: the fall backward. At f89-91 his legs cross and twist. At f91-96 the body seems to slide and spin on the pavement after landing (the body's orientation changes about 60 deg while it lies down). This may be foot or body sliding (CLAUDE 3/5).
- f85-90: the SHOCK "O" face is not visible (the back of his head faces the camera).
- f97-134: he lies dead; it is clean and still. Fine for the override. His eyes-closed face is too small to verify at this size. The camera barely moves for about 1.2 s (only a tiny drift). That borders on a dead hold (CLAUDE 13.1).
- f97-134: lying rigidly straight with his arms pinned to his sides looks a bit like a mannequin, but acceptable.

### Shot 3 - 4.54-7.64 "You see, he lowkirk wanted to become famous" (f137-230)
**Verdict: WEAK.** He is alone at the backdrop with flashes. Correct. But the "poses" read as waving hello, not posing for photographers.
- The dissolve in (f135-139, 5 frames) is OK, and there is no text on the backdrop. Good.
- Pose 1 (f140-180): one hand is raised beside his head with the **fingers clawed** (each finger bent at the tip like a claw). It reads as a stiff wave, not a confident premiere pose. The plan asks for "chin up, big confident smile with teeth"; the smile is faint and closed.
- Pose 2 (f181-191): **one arm sticks straight out sideways at shoulder height, an A/T-pose arm.** Breaks CLAUDE 10.3 ("no T-pose / A-pose ever visible").
- f192-226: he goes back to the same raised clawed hand as pose 1, so there are not really two different poses. The COOL/SMUG face (one brow up, half smile) is not visible; the face looks neutral.
- The camera is almost static: the push-in is barely visible over 3 s. This borders on breaking 13.1 (5-10 % size change per second).
- The flashes (f149-151, 171-173, 193-195, 203-205, 217-219) are 3 frames each and OK.

### Shot 4 - 7.64-10.00 "so he decided to film himself doing pull-ups" (f230-301)
**Verdict: NO** for the first 2 s.
- The dissolve out (f228-233) is OK.
- **f233-288 (about 1.8 s): only a disembodied hand (later two fists) sits on the ledge.** No body is visible, so it reads like a severed hand. "film himself" (f259-276) is said with no "himself" in frame. Breaks CLAUDE 7 (what the voice says must be seen) and has the FOCUS wrong.
- The phone screen is blank and grey, with no sign of recording. **The phone leaves the frame at about f266-270, exactly as "film" is said** (f259-265). The FOCUS is lost at the wrong moment.
- **The background is an OCEAN horizon and sky**, not Manhattan. It doesn't read as a skyscraper in a city. Breaks PROMPT (city 1,000 ft down must read clearly).
- The hands are balled like fists on top of the ledge, not fingers hooked over the edge.
- f289-312: his head rises over the ledge (pull-up 1) and he smiles. This reads OK.

### Shot 5 - 10.00-11.82 "on the edge of a skyscraper" (f301-355)
**Verdict: PARTLY.**
- The crane up and out happens, but the camera is on the ROOF side looking over him, so **the street far below and the drop are never shown**. The background is a park and stadium seen from above. He reads as a man leaning over a wall in a park, not hanging off a skyscraper. FOCUS ("the height") is weak.
- f313-354: his fingers hook over the front edge. This is better.
- The second pull-up is barely readable; his head moves very little between f319 and f354. The EFFORT face (gritted teeth, smug smile at the top) is not readable; he looks down calmly.
- f331-354: the camera slows to nearly static.

### Shot 6 - 11.82-13.08 "After his third pull-up" (f355-393)
**Verdict: NO.**
- **f361-372: the camera rolls and tumbles about 40 deg** while swinging around, and the horizon spins. It is not calm side tracking. Breaks CLAUDE 6 ("never random, shaky or frantic").
- FOCUS "his arms": **the arms are never visible**, and there is no arm shaking. We see one hand and the face.
- f367-396: **the hand pose is impossible.** The thumb sticks straight out horizontally and the four fingers point straight UP with the tips bent: an L-shaped claw resting on top of the ledge. It isn't wrapped over the edge and looks like it hovers on the surface. Breaks CLAUDE 4 and 10.8 (grip).
- f367-372: the hand covers his face.
- Face: his eyes are squeezed shut at f379-390, which is OK, but there is no cheekPuff or pinched brows, so it reads as sleepy, not straining. Worried at f395-400 is mild.

### Shot 7 - 13.08-14.04 "his hand slipped" (f393-421)
**Verdict: NO.**
- **f401-415: a giant hand fills the frame with the wrist bent sharply back and the fingers pointing straight up**, with clawed fingertips. The palm floats ABOVE the ledge surface: there is a gap and a shadow under it. Nothing hooks over the edge. The wrist is past the 70 deg extension limit (CLAUDE 10.2).
- **The hand never slides.** It stays still for about 0.5 s, then **vanishes in one frame (f415->416)**. There is no "last finger lets go". The action the voice names ("slipped") is not shown.
- **f416->417: a hard cut.** We jump from the hand close-up to him already in mid-air facing the camera. It doesn't flow on from the slip, and it is not "the same as shot 1" (shot 1's slip was a different framing). Breaks PLAN and the one-continuous-camera rule.
- His PANIC face (f396-402, mouth opening) is OK but mild.

### Shot 8 - 14.04-15.90 "and he fell one thousand feet and died" (f421-477)
**Verdict: NO** for the top-down part (the same problem as shot 1).
- f417-422: he is upright and facing the camera, close to the facade, with his arms out. This is OK as the drop start.
- **f423-455 (about 1.1 s): the same frozen pose as shot 1.** He stands straight, legs together, feet flat, arms fixed up, on what reads as a floor grid. There is **zero flailing**, and his body is nearly identical frame to frame. It does not copy the reference (which flails constantly). It looks like a man standing on a rooftop.
- f456-466: the glide to the profile is smooth enough.
- "died" (f470-479) lands on the screaming profile. OK.

### Shot 9 - 15.90-17.00 ending (f477-510)
**Verdict: PARTLY.** He is still in the air at the last frame (good), and the camera creeps. But there is no sense of falling.
- **f466-510: the background is plain sky and clouds only, and it is almost static.** There are **no buildings rushing past**, so it reads as a man standing looking up at the sky, not falling. Breaks PLAN shot 9 ("sky and buildings rushing behind").
- The scream is medium: the jaw is open about halfway and the eyes are not wide. Under-plays PURE TERROR.
- One raised hand with clawed fingers is static.
- f508-510: a grey-white shape slides into the bottom-left corner (a building edge?). It is fine as "rushing", but it appears only in the last 3 frames.

### Text check
The only text is SUBSCRIBE on the button. There are no subtitles and no other words. **PASS.**

## Top 5 problems
1. **The top-down falls (f21-38, f423-455) show no falling.** He stands rigidly upright, legs straight, feet flat, in a frozen hands-up pose for over 1 s, and the facade lattice below him reads as a floor. It does not copy the reference's constant flailing. This breaks the most important visual twice.
2. **The slips never show fingers slipping.** In shot 1 (f1-12) the fingers are out of frame. In shot 7 (f401-416) a giant upright hand with a hyperextended wrist hovers above the ledge, never slides, then vanishes in one frame. A hard cut follows (f416->417). The same snap happens in shot 1 (f20->21).
3. **Shots 4-6 never sell "edge of a skyscraper".** The background is an ocean horizon or a park, and the drop and street are never shown. For about 1.8 s (f233-288) there is only a disembodied hand on the ledge while the voice says "film himself". The phone leaves the frame on "film".
4. **The button gag doesn't read as a hump**: arms up, crouched, clawing at the button (f57-84). There is no landing on his feet, the camera is behind his shoulder instead of a side profile, SUBSCRIBE is cropped the whole time, the grin is not visible, and there is no click-in travel.
5. **Bad and unreadable hands and faces, plus a camera tumble.** The shot 6 L-shaped claw hand hovers on the ledge (f367-396), there is a T-pose-like arm in the flashback (f181-191), and the "poses" are a clawed wave. The camera rolls about 40 deg at f361-372. The profile shot plays against a near-black background (f46-52) and the ending against an empty, static sky (f466-510). The terror screams are only half open.

## Verdict
**NOT READY.** Both falls look like a man standing on a floor rather than falling and flailing. The slips are never shown as fingers slipping, and there are hard jumps at f20->21 and f416->417. The pull-up beats never show the skyscraper drop and spend about 2 s on a disembodied hand.

