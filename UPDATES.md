# UPDATES FROM THE OWNER - read this first, it overrides everything (newest at the top)

## 2026-11-29 - STOP REPEATING THE SAME MISTAKES (ALL videos) - read before animating anything
The same failures keep coming back (hand-made waves bent backwards, floating hands, creepy faces, shaking). These rules close the gaps:
1. **NO HAND-KEYED BODY MOTION, EVER.** Every arm, hand, leg and body movement comes from a real mocap clip (mocap/clips.csv), applied to only the bones that need it (mask the rest). Allowed by hand: finger curl for grips, face expressions, small head turns, nods. If no clip fits an action, do NOT invent it - simplify the action to one that has a clip, and say so in the shot list.
2. **ACTION TABLE BEFORE ANIMATING.** Before any animation, write ACTIONS.md: for every character in every beat - the action, the mocap clip that drives it, which bones it drives, and what the hands touch. No clip = change the action.
3. **CAST ONCE, REUSE FOREVER.** Characters that need facial acting (smiles, shock, sadness) must have a working face rig. Build them once as MakeHuman/MPFB2 characters (styled like our models), render an EXPRESSION SHEET (neutral, smile, shock, sad, angry, blink, mouth open) and save them in assets/characters/ for every future video. A face that can't make an expression is never used for a beat that needs it.
4. **INDEPENDENT REVIEW BEFORE THE FINAL RENDER.** Open a separate, fresh Code session that did NOT make the animation. Give it only: the voice, PLAN.txt, UPDATES.md, CLAUDE.md and the contact sheets + key-pose stills (every beat, final framing, plus close-ups of every hand contact and face expression). It answers for each beat: "Does this look like a real human doing exactly what the voice says?" and lists every problem. Fix everything it finds, then have it check again. Its answers go into QA_REPORT.md.
5. **NO REPORT = NOT DONE.** Never send or push a final without QA_REPORT.md (scans + independent review). If a scan or the review was skipped, say so plainly instead of sending the video.

## 2026-11-29 - MANDATORY AUTOMATED SCANS WITH A PASS/FAIL REPORT (ALL videos) - a video is NOT done until every scan passes
The copcar draft shipped with shaking characters, a cop's head through the car roof, a creepy bent wrist and absurd height differences. The scans either did not run or did not check these. From now on, run ALL of these on EVERY frame of the final animation (before rendering), and send the owner the report table (scan / frames checked / failures = 0) together with the video. Any failure = fix and re-run. Never send a video with a failed or skipped scan.
1. **Shaking / jitter:** for every bone of every character, and for the camera, compute frame-to-frame acceleration (2nd difference of position and rotation). Flag any spike: bone rotation acceleration > 2 deg/frame^2 on head, spine, shoulders, hands; position jitter > 2 mm. Filter mocap with a smoothing pass (e.g. Butterworth / Gaussian over 5-7 frames) and re-check. Idle characters must look calm and still (UPDATES 10.12 idle rules), not vibrating.
2. **Heights:** measure each character's standing height in metres. Adults 1.65-1.90 m; two adult men within ~10 cm of each other unless the PROMPT says otherwise. Scale characters BEFORE applying mocap. Report every character's height.
3. **Seats / cars / furniture:** a seated character's pelvis rests ON the seat (0-3 mm), the head is BELOW the car roof inside the cabin with clearance (at least 5 cm), knees under the dashboard/steering wheel, nothing through the roof, door, seat, wheel or dash. Check every vertex of the body against the car interior meshes.
4. **Joint limits incl. wrists and fingers:** every joint inside CLAUDE.md 10.2 limits - especially wrists (80 deg down / 70 deg up / 20-30 deg sideways) and elbows. A wave = open hand, wrist nearly straight, the forearm rocks gently from the elbow; never a hand bent back or sideways.
5. **Body intersections:** body-to-body, body-to-self, body-to-props, clothes-to-body (existing rule, every frame, 1 mm).
6. **Hands holding things:** contact 0-3 mm every frame they hold (existing rule).
7. **Feet:** no sliding, no sinking or floating (> 1 cm).
Save the report as <video>_short/QA_REPORT.md and commit it.

## 2026-11-29 - HOW TO MAKE HANDS ACTUALLY HOLD THINGS (ALL videos)
Mocap has NO finger data, so grips must be built. The swing preview failed: the bottle floated in front of open, clawed fingers and he looked like he was DRINKING, not pouring. Do it like this:
1. **Attach the object to the hand properly:** an empty at the palm centre of the hand bone; the object gets a Child Of constraint to the hand bone, positioned so the handle/body sits IN the palm (touching the palm skin, 0-3 mm, never inside). Check the gap every frame with a script.
2. **Auto-grip script for fingers:** for each finger, curl its 3 joints step by step (within the joint limits) and stop each joint the moment its finger segment touches the object's surface (BVH raycast / closest-point distance <= 2 mm). Thumb closes from the opposite side. Result: fingers wrapped around the object, touching, never through it. Bake the finger pose per frame.
3. **Pick objects that are easy to hold:** a bottle/jug WITH A HANDLE, held by the handle (whole hand wrapped around it); the other hand flat under the base. Small objects = fingertips pinch.
4. **The action must read correctly:** pouring over the head = bottle ABOVE the head, tipped forward, spout pointing DOWN at the top of the head, his head bowed slightly forward/down (NOT tilted back toward the mouth - that reads as drinking). The liquid stream must visibly leave the spout and hit his hair.
5. **Handshake:** right hands palm-to-palm, each thumb over the other's hand, fingers wrapped around the other's palm edge - use the auto-grip script with the other hand as the object.
6. **Before any preview:** render a close-up still of EVERY grip (3 angles). If you would not believe it in a real photo, fix it. Show these close-ups with the preview.
7. If a grip still looks wrong after fixing, frame the shot so the hands are smaller/partly hidden behind the object or body - but the object must still be clearly attached and touching.

## 2026-11-28 - REAL-LIFE STAGING: EVERY BEAT MUST LOOK LIKE IT WOULD IN REAL LIFE (ALL videos)
Before animating ANY beat, ask: "How would this look if it happened for real?" and stage exactly that.
- **People with a relationship interact.** A cop with a kid, a parent with a child, friends: side by side (within ~1 m), facing each other or the same thing, DOING something together (holding hands, kneeling at eye level, handing over an object, pushing a cart together, talking with small gestures). Never scattered alone in empty floor space far apart.
- **Background people do real things in real places** - at shelves, in line, at tables - not standing in the middle of an empty floor.
- **Arrests:** the officer stands BEHIND the person, facing his back. The person's hands are behind his back; one officer hand holds his upper arm or wrists, the other closes the cuffs AROUND the wrists (rings fully around, chain between, nothing through skin or sleeve). A second officer at his side holds his other arm at the bicep. Walking him out: officers beside/behind him, hands on his arms - heads and bodies never touching.
- **Stopping someone:** officers step INTO his path from the side, one puts a flat hand on the front of the cart / raises a palm; he and the cart slow to a stop (no sliding), he freezes, lets go, slowly raises his hands. Readable cause -> reaction.
- **Nobody walks through anybody.** Plan every walk path so characters go AROUND each other. Scripted check every frame: keep at least 15 cm between any two characters' bodies unless it is an intended touch (hand on arm, holding hands).
- **Your own review before sending anything:** look at the contact sheets and, for every beat, write one line: "Would a viewer say this looks like real life?" Fix every no.

## 2026-11-28 - MAKE A "NEW FOOL" - THE RUSSIAN IDIOT ONLY (Russian videos only)
1. Build a NEW character with MakeHuman/MPFB (CC0) that looks VERY SIMILAR to The Fool (assets/characters/the_fool): same face shape and features (long face, big nose, ears, chin), same brown hair style and colour, brown eyes, same natural skin tone, same body build and height. Put the original Fool next to him in a comparison still (front, 3/4, side) and match him as closely as possible.
2. But SMOOTH and realistic: no blocky/faceted texture or geometry, smooth skin (subdivision + good skin shader), real hair that covers the scalp, and a WORKING face rig with expressions that pass the 2026-11-28 FACES MUST LOOK NORMAL test (smooth open/close, subtle, nothing poking through).
3. Save him as assets/characters/new_fool/ with an ASSETS.md row (CC0 + licences of any textures/hair) and a README with his face-test stills.
4. USE HIM ONLY as the idiot in the RUSSIAN-accent idiot videos (museum_short, paint_floor_short, stickshift_short, Zoom-court and every future Russian one). Do NOT use him in the regular (normal narrator) idiot videos - those use the MakeHuman man or other characters.
5. The old blocky Fool is retired as the Russian idiot. (He may still appear as a background extra only if he looks right in that shot.)
6. Museum video: replace the guard with the New Fool now.

## 2026-11-28 - FACES MUST LOOK NORMAL + ABSOLUTELY NOTHING THROUGH ANYTHING (ALL videos)
The owner saw (museum_final, ~5 s): The Fool with the added face rig looked monstrous - jagged faceted skin, a mouth ripped open far too wide with the teeth/gum plane sticking out, bulging cartoon eyes, the cap brim cutting through his face/eye, bald head. This must never happen again.

**1. Faces look like a normal human face in EVERY frame**
- Smooth skin: smooth shading + subdivision on the head; no visible polygons/facets, no jagged edges around the mouth or eyes.
- Mouth: opens at most about 2 cm for talking/shock (a real human jaw), lips stay together at rest; lips always cover the teeth edges; teeth, gums and tongue never poke through the lips or cheeks; no tearing, no stretched triangles at the mouth corners.
- Eyes: stay in their sockets, normal size, eyelids follow the eyeballs and close fully on a blink; no bulging, no white showing all around the iris unless it is a planned shock beat (and then only slightly).
- Expressions are SUBTLE and human: about 30-60% of the full shape-key/bone range, never 100%. Shock = brows up + eyes slightly wider + mouth slightly open. Smile = mouth corners up, cheeks up, lips mostly closed.
- Opening and closing the mouth/eyes is SMOOTH: ease in and out over 0.15-0.4 s (blinks about 4 frames), no snapping, no popping between expressions, no jitter.
- Test before animating: render the face close-up at 1080x1920 in neutral, talk (open/close), blink, smile, shock and sad, and look at every frame of a 3 s open-close clip. If ANY of it looks unnatural and you can't fix it, DO NOT use that face rig: use a character whose face already works (assets/characters/makehuman_man, or a new MakeHuman character), and say so in the report.
- The Rigify face rig added to The Fool FAILED this test - don't use it again. For the Russian idiot videos use the NEW FOOL (see the entry above).

**2. ZERO intersections - no two things ever go through each other, no matter what**
- Hats/caps sit ON the head: the brim never cuts into the face, eyes or ears; the cap never sinks into the skull; hair stays under the cap.
- Pens in pockets sit inside the pocket opening, never through the cloth. Badges sit ON the shirt.
- Everything from the 2026-11-27 every-frame scan applies (body, clothes, hair, props, other people, the set) with 0 mm tolerance for penetration. Script-check every frame and also look at every face close-up frame at full size.

## 2026-11-28 - EVERY STEP IS CHECKED AGAINST THE REFERENCE VIDEOS + EVERYONE MUST LOOK AND MOVE 100% HUMAN (ALL videos)

### 1. Reference comparison at EVERY step (plan, preview, frame check, final)
- Tool: `python3 style/compare_reference.py <video.mp4>` - measures camera speed, cuts, still frames, fast-move length/frequency, easing, push/pull balance, sharpness, subject centering, smoothness, for the FULL video and for the FIRST 4 SECONDS separately, against the 9 reference Shorts (numbers in style/ref_stats.json). Every line must say PASS. Fix and re-run until "OUT OF RANGE: 0" (first 4 s and full).
- Run it on: the 6 s preview (first-4 s table), the frame-check render, and the final. Paste both tables to the owner with the preview and the final.
- Before rendering, check the shot list against style/REFERENCE_STYLE.md sections 7-9: each sentence tagged with its move, push/pull alternating, cuts only for jumps in time/place (max 3 per video), a fast move about every 1.5-2 s with calm creep in between.

### 2. THE FIRST 4 SECONDS (the most important part - check frame by frame)
Must match what all 9 references do:
1. Frame 0 = the most dramatic/visual moment of the story ALREADY HAPPENING (not a person standing calmly).
2. A face with a strong, clear expression in the first second (wide lens, close, low or high angle - not straight-on at eye level).
3. ONE smooth flowing camera move that links 2-3 things in the order the voice names them (e.g. face -> object -> hand). NO hard cuts in the first 4 s, NO whip pans, NO blank/white frames.
4. The camera is moving from frame 0 and never stops (still frames under 6%), medium speed (zoom 13-59 %/s typical, sideways under 155 %/s at its fastest).
5. A glow outline on the key object within the first 2-3 s.
6. Write the first 4 s as its own mini shot list (what is on screen every 0.5 s) and look at every frame of it at full size before the final render.

### 3. HUMAN-LOOK SCAN - every character, every frame, every detail
Look (stills from front, side, back, above, below + every frame of the video):
- Body proportions per CLAUDE.md 10.1; left/right symmetric; no stretched or squashed parts; neck length normal; hands and feet normal size.
- Face: two eyes looking at the SAME point (no wall-eye/cross-eye), eyes that blink (every 2-6 s), eyelids closing fully on a blink, mouth closed at rest, teeth/tongue never poking through lips, no face clipping through hair/hat, skin with natural colour (not grey, not plastic-white, no shiny patches), eyebrows and lashes present.
- Expression: matches the moment (neutral when calm, clear emotion at the beats); never frozen, never a fixed grin; changes ease in over 0.2-0.4 s.
- Hair: covers the scalp, no bald patches or holes, never through the head, hat or collar.
- Clothes: complete from every angle (trousers, shirt, shoes), no skin showing where cloth should be, no patches, no clipping, no floating cloth.
- Hands: 5 fingers, natural relaxed curl at rest, correct grip when holding (grip guide), never flat stiff paddles, never inside objects.
Move (scripted on every frame + watched at full speed):
- Joints within CLAUDE.md 10.2; elbows/knees never bend backward; head upright (roll <= 10 deg) unless planned.
- No jitter: frame-to-frame rotation of any bone during idle under breathing/blink amplitude; no pops between clips (blends 0.3-0.5 s).
- Walks: heel first, arms swing opposite to legs, one foot always planted, no foot sliding (planted foot moves < 1 cm), body bob 4-5 cm.
- Every movement has a purpose (look first -> anticipation -> action -> follow-through -> back to idle); otherwise human idle (breathing, blinks, small weight shifts).
- Eyes look at what the character touches, reacts to, or is talking to; others react about 0.2 s after an event.
- Real-life speed: actions 0.3-1 s, eased in and out; nothing instant, nothing in slow motion (except a planned object-follow).
Report to the owner with each stage: "Human-look scan: frames checked N, problems found X, fixed X, remaining 0" + the reference tables from section 1.

## 2026-11-28 - NO PHONE/OBJECT SHAKE + EVERY CHARACTER COMPLETE FROM EVERY ANGLE (ALL videos)
The owner saw (wrongnumber draft): the phone shaking in its close-up, and a detective seen from behind who looked like a "creature" (skin-coloured bare legs where trousers should be, a grey patch on the neck, lumpy pale bald head - broken clothes/hair).
1. **Close-ups of held objects are rock steady.** A phone/pen/object close-up never shakes, wobbles or jitters: smooth (filter) the hand/arm curves for the whole shot, and never parent the camera to a hand. The camera's own move stays one smooth eased path. Script check: the held object's screen position may only change by the planned camera move - no frame-to-frame jitter.
2. **No full-frame blank screens.** A phone screen never fills the whole frame as a flat grey/white area; keep the hand, the phone edges and some background in frame, and show a picture/bubbles on the screen.
3. **Every character is complete from EVERY angle (front, side, BACK, above, below):** full clothes (trousers, shirt, shoes), hair or a cap covering the scalp properly, no skin showing where clothes should be, no missing textures, no grey/black patches, no broken or see-through faces, no stretched geometry. Re-clothed copies of a model must be checked from behind too.
4. **Stills checkpoint now includes a BACK view and a SIDE view of every character in their final outfit.** The frame-by-frame scan also checks each character whenever seen from behind.
5. If a model can't be made complete from the back, don't show it from the back - frame it from the front or use another character.

## 2026-11-27 - SCAN EVERY SINGLE FRAME FOR ERRORS - ZERO TOLERANCE (ALL videos, before EVERY final render)
Not a sample. EVERY frame of the video, scripted AND looked at. Fix everything found, re-render the fixed frames, re-scan. Report the numbers (how many frames checked, how many errors found, how many fixed).

**1. NOTHING GOES THROUGH ANYTHING - not even a tiny bit**
- Script check on every frame with BVH-tree / mesh overlap tests (all evaluated meshes, after modifiers and armature):
  - body vs. body (own arms vs. torso, legs vs. each other, fingers vs. fingers, hands vs. face/head)
  - body vs. clothes and clothes vs. clothes (shirt through jacket, skin poking through sleeves, collar through neck, pants through shoes, hair through hat)
  - character vs. other characters
  - character vs. set and props (feet in the floor, hips in the chair, legs in the desk, hands in walls, counters, car doors)
  - held object vs. the hand holding it (fingers sinking into the phone/pen/handle)
  - props vs. props and props vs. set (things inside tables, through walls, floating above surfaces)
- Tolerance: ANY penetration deeper than 1 mm = error. Contact surfaces (feet on floor, hand on object, butt on seat) must touch with a gap of 0-3 mm, never inside, never floating.
- Hair and clothes: check every frame, especially during fast moves and close-ups.

**2. EVERY HELD OBJECT IS HELD PROPERLY - ALWAYS (every frame it is held)**
General rules:
- Look at the object before grabbing it. The hand opens on the way, then closes AROUND it.
- Fingers wrap around it; the thumb presses from the opposite side (opposable grip). Skin TOUCHES the surface: 0-3 mm, never a gap, never sinking in.
- The object is parented to the hand bone with ONE fixed offset while held - it never slides, rotates, floats or jitters in the hand.
- Finger poses are fixed while holding (no finger wiggling); joints within CLAUDE.md 10.2 limits (fingers curl toward the palm only).
- Two-handed things (steering wheel, big box, heavy bag, duffel by both handles if heavy) use two hands.
- When the hand lets go, the object stays where it was put (resting ON a surface) - it never drops through or floats.
Grip guide per object:
| Object | How it MUST look |
|---|---|
| Phone at the ear | Right hand; phone vertical, screen against the cheek, top end over the ear, bottom by the jaw; thumb along the front edge, 3 fingers wrapped on the back, pinky under the bottom; elbow down at chest height; gap to cheek 0-3 mm |
| Phone in front (reading/tapping) | Held 25-30 cm in front of the chest, screen tilted ~35 deg toward the face; 4 fingers on the back, pinky under the bottom, thumb on the side; tapping = thumb pad or other hand's index fingertip touching the glass (never through); eyes on the screen |
| Pen | Writing grip: between thumb and index finger, resting on the middle finger, ring + pinky curled; tip touches the surface when writing |
| Cup / mug | Fingers through or around the handle, thumb on top of the handle; or whole hand around the body of the cup for a cup without a handle; cup upright |
| Bag / duffel by the handles | Fingers hooked through the handles, thumb resting on top; arm hangs straight from the weight; bag hangs below the hand, never stiff in the air |
| Steering wheel | Both hands ON the rim at about 10 and 2, fingers curled over the rim, thumbs on the inside |
| Door / car handle | 4 fingers under/around the handle, thumb resting on the door; pull with the arm, the body leans back slightly |
| Hammer / tool | Whole hand around the lower half of the handle, thumb wrapped over the fingers; heavy tools with two hands |
| Paper / ticket / note / photo | Pinched between thumb (front) and fingers (back) at an edge; two hands for a big sheet; paper flat or gently curved, never bending through the fingers |
| Keys | Key ring in a loose fist or the key held between thumb and the side of the index finger |
| Remote / small box | Resting in the palm, fingers wrapped around the sides, thumb on top |
| Big box / heavy object | Two hands underneath or on the sides, knees bent to lift, held close to the body |
| Animal carried (e.g. alligator) | Across both forearms, palms up under its belly, its body resting on the arms |
| Food (nugget, sandwich) | Small food = fingertips pinch; sandwich = both hands, thumbs underneath, fingers on top |

**3. ALSO SCAN EVERY FRAME FOR** (see the STAGING & POSTURE entry below)
- head hanging / tilted sideways without a reason, slumped or leaning posture, arms floating
- random movement with no purpose; jitter or pops between frames
- the FOCUS hidden (by an arm, a person, a prop) or out of frame
- frames of just floor / wall / table, black or empty frames
- floating objects, foot sliding, motion blur, random colours, any text except subtitles

**4. How to scan**
1. Run the scripted checks on EVERY frame (overlaps, contacts, held-object distance and offset stability, joint limits, head roll, foot sliding, black/empty frames). Write the results to a log with frame numbers.
2. Render EVERY frame at 360x640 on contact sheets and look through EVERY sheet, zooming into hands, faces, feet and clothes edges.
3. Fix every error, re-render those frames, re-run both checks until the log shows 0 errors.
4. Send the owner: the contact sheets + "Frames checked: N. Errors found: X. Fixed: X. Remaining: 0."

## 2026-11-27 - STAGING & POSTURE: COMMON SENSE FOR WHERE PEOPLE STAND AND HOW THEY HOLD THEMSELVES (ALL videos)
The owner saw: heads hanging sideways for no reason, shots of the floor/table with nobody in them, a black frame, the phone hidden behind an arm. Fix with these rules on every shot. Check them in the stills and the frame-by-frame check.

**A. Head and body posture (default = upright and natural)**
1. Head UPRIGHT by default: neck straight, chin level, ears over shoulders. Head tilt sideways max 5-10 deg, and ONLY with a reason (listening, confused, cute moment) - never a hanging/drooping head, never leaning on one shoulder.
2. Shoulders level and relaxed (not shrugged, not slumped) unless the emotion says so (sad = shoulders drop; proud = chest up).
3. Spine upright with its natural curve; standing people are balanced over their feet; sitting people sit ON the seat, back against or slightly forward from the backrest.
4. Arms relaxed at the sides (or a purposeful pose: hands in pockets, arms crossed, hands on hips, hands behind back for guards). Never T/A-pose, never arms floating away from the body.
5. Feet planted about hip-width apart, toes slightly out, weight on both feet or shifted to one (human idle).

**B. Where people stand (staging)**
1. Each person stands where a real person would for that moment: a cashier behind the counter facing the window; a customer facing the counter ~40-60 cm from it; two people talking face each other at 0.8-1.2 m, bodies angled about 30 deg toward the camera so both faces read; a guard stands near the wall, not in the middle of the room.
2. People face what they are dealing with: the thing they look at, touch or talk to. Eyes on it (eyes lead, then head, then body).
3. Nobody blocks the FOCUS: the main subject is never hidden behind another person, an arm, a door or a prop. If something is held (phone, pen), its hand and the object are fully visible in the shot that is about it.
4. Background people are spread out, at different depths, never in a straight line, never overlapping the main character's silhouette, never walking into the frame for no reason.
5. Keep the main character's whole head inside the frame (never cut off at the forehead or chin unless it is an intentional extreme face close-up).

**C. Movement must have a purpose - otherwise HUMAN idle**
1. A character moves ONLY when the story needs it (the voice says it, or it reacts to what just happened). Ask for every movement: "why is this person moving right now?" No reason = no movement.
2. Otherwise a calm, human idle (CLAUDE.md 10.3 and 10.12 A): slow breathing, a blink every 2-6 s, a tiny weight shift every 4-8 s, eyes on something meaningful. Never frozen, never swaying, never head bobbing, never fidgeting, never random looking around.
3. After any action, blend back to the SAME upright idle (0.3-0.5 s), not to a drooped or leaning pose.

**D. Framing (camera side)**
1. Every frame shows the FOCUS. No frames of just floor, rug, table or wall with no subject (except a brief pass while travelling through something).
2. No black frames, no empty frames.
3. Land the subject centred at 35-45% down the frame (style/REFERENCE_STYLE.md section 8).

**E. Scripted checks (add to the frame-by-frame check)**
- Head roll (side tilt) relative to the shoulders <= 10 deg unless the shot list says otherwise; neck/head never droops below the shoulder line.
- Shoulder line within 5 deg of level when standing idle.
- No idle bone motion bigger than breathing/blink/weight-shift amplitudes when the shot list gives the character no action.
- The FOCUS object/face is inside the frame and not covered by anything on every frame.
- No frame is mostly black or mostly floor/wall.

## 2026-11-25 - CAMERA SPEED: BRISK, LEANING TOWARD SLOW - ONE CONTINUOUS CAMERA (ALL videos)
- Not fast, not plain brisk: **brisk but on the slower side.** Moves are smooth and unhurried; shots about **2-3 s** each; glides between purposes about **0.7-1 s**, eased in and out.
- **ONE camera, NO CUTS for the whole video** - it travels from purpose to purpose (following looks, objects, movement); a change of place = the camera moves through/over something (window, sky, wall). No hard cuts, no dissolves.
- Everything else from the 2026-11-24 rules stays (one clear purpose per shot, action completes before moving on, never random, no shaking).

## 2026-11-24 - ACTING GUIDE (ALL videos)
Read and follow the new **CLAUDE.md section 10.12 ACTING GUIDE** for how every character moves and idles: move only when the story needs it; idle = calm breathing, blinks, small weight shifts, eyes on something meaningful (never frozen, never fidgety, never shaking); every action = look first -> small anticipation -> one clear action -> follow-through -> hold the result -> smooth blend back to idle; others react a beat later.

## 2026-11-24 - EVERY SHOT: ONE PURPOSE, SHOWN CLEARLY, NEVER ENDS ABRUPTLY (ALL videos)
This is the camera/pacing rule from now on (it replaces "calm" and "brisk" - it is BRISK BUT CLEAR AND FOCUSED):
1. **Every shot has ONE purpose** - the thing the voice is saying right then (a person, an object, an action, an idea). Write it in the shot list as "PURPOSE:". The whole shot is built to make that purpose obvious: it is big, centered/well-framed, sharp and lit, and nothing else competes with it.
2. **Never end a shot abruptly.** A shot never leaves mid-action: the action starts, completes, and READS (the viewer sees the result) - then hold about 0.3-0.5 s on the result before moving on. The camera move eases out and lands before the transition starts.
3. **Not too quick, not slow:** most shots about 1.5-2.5 s (long enough to read the purpose, short enough to stay brisk). Big reveals up to 3-4 s, still creeping.
4. **NO CUTS - MOVE INSTEAD.** Go from one shot to the next by moving the camera, not by cutting: the camera glides (about 0.4-0.7 s, eased) following a look, an object, a line or a movement to the next purpose, so the whole video feels like ONE continuous camera. Only when the story jumps to a different place or time, use a smooth camera move through something (a window, a wall, the sky, a foreground wipe) - avoid hard cuts and dissolves whenever possible.
5. **The camera always moves with a reason** (follow, reveal, push in on the purpose) - never random, never shaky, never frantic.
6. In the frame-by-frame check, verify for every shot: purpose clear? action completed and readable? shot didn't end abruptly? If not, fix the timing.

## 2026-11-24 - DON'T WAIT AT THE PREVIEW OR THE FRAME CHECK (ALL videos)
- **Stills: still STOP and WAIT for the owner's OK** (no change).
- **6 s preview: send it to the owner, then KEEP GOING right away - don't wait for an OK.** If the owner later replies with changes, stop, fix them, and continue from there.
- **Frame-by-frame check: do it, send the owner the contact sheets and a 2-line list of what you fixed, then KEEP GOING** into the final render without waiting.
- The render split below now starts right after the frame-by-frame check (no preview OK needed).

## 2026-11-24 - SPLIT THE FINAL RENDER INTO 2 SESSIONS (ALL videos)
After the owner OKs the stills, and after the preview is sent and the frame-by-frame check is done, split the final render in two so it finishes about twice as fast:
1. Commit and push EVERYTHING first (scene files, character setup, settings, shot list) so a second session can rebuild the exact same look. Change nothing after this.
2. Split at a shot boundary near the middle of the video.
3. **If you have a tool that can start another Claude Code session** (a scheduled-task / trigger tool such as create_trigger or send_later to a new session), start ONE new session yourself, on the same repo, with this instruction: "Fetch and merge origin/main. Read UPDATES.md, CLAUDE.md and <video>/PROMPT.md. The look is already built and committed - reuse it exactly, change nothing. Render ONLY shots <X>-<end> (<start time>-<end time> s) of <video> and save as <video>/part2.mp4, commit and push. No background tasks, one render at a time." Then render part 1 yourself.
4. **If you have NO such tool**, don't pretend: tell the owner in 2 lines "Paste this in a new Code chat (Opus):" followed by that exact instruction, then render part 1.
5. When both parts are pushed, join part1 + part2 + the voice into the final video, check the join frame, and report.
Never start more than ONE extra session, and never start one before the owner has OK'd the stills.

## 2026-11-24 (ALL videos)
1. **NO SHAKING.** No character ever jitters, trembles, vibrates or pops between frames. Smooth the mocap (filter the curves) so hands, heads and bodies are always steady. Hands holding something never move around wildly.
2. **CLOTHES SMOOTH AND CLEAN.** No clothing layer ever goes through another layer or through the body (shirt through jacket, skin through shirt, pants through shoes, collar through neck) on ANY frame. Fix with shrinkwrap/offsets or hide the body parts under clothes, and check it in the frame-by-frame check.
3. **No random body movements** - people only move when the story needs it; otherwise calm idle.

## 2026-11-23
1. **Voices: NO ECHO.** The voice files in `inflation_short/`, `weed_short/`, `selfie_short/` and `vent_short/` were replaced with versions WITHOUT echo (same file names, same length, same timing). Fetch, merge, and use the new files for the voice track and every export. Nothing else needs re-timing.
2. **Camera: less fast and crazy, more focused.** The camera was too fast and too busy. From now on (CLAUDE.md section 6 + 13 are updated):
   - Calm, smooth, simple moves (push-in, pull-back, slide, gentle crane). No whips, spins or crazy orbits.
   - A new framing every **2-3 seconds**, and ONLY when the voice moves on to a new thing. If two framings in PLAN.txt cover the same thing, merge them into one.
   - The thing the voice is talking about is ALWAYS the clear center of the shot, big and easy to see, the whole time it's being talked about.
   - Glides between framings take 0.6-0.9 s, smooth and easy to follow.
   - Still never fully stopped: holds keep a gentle creep.
   **Before rendering anything more, rewrite your shot list with these rules, tell me in 2 lines what you changed, and re-do any preview that already used the old fast camera.**
