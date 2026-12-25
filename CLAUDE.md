# RULES FOR EVERY VIDEO - read this before any work in this repo

These rules apply to EVERY video, every time. Each video's PROMPT.md says WHAT happens (story, scenes, characters, timings); this file says HOW it must be done. If a PROMPT.md conflicts with a rule here, follow this file unless the PROMPT.md says "this overrides CLAUDE.md".

The owner works only from a phone: keep messages short and clear, show stills as images, and never ask them to run commands on a computer.

---

## 1. WORKFLOW (never skip a step)
0. **READ `UPDATES.md` (repo root) FIRST.** It holds the owner's newest instructions, and it overrides everything else, including this file. **Before EVERY stage** (stills, preview, frame check, final render) and whenever you resume after a pause: `git fetch origin main`, merge origin/main, and re-read UPDATES.md. This is how the owner talks to you while you work.
1. `git fetch origin main` and merge origin/main into the branch. Unzip the bundle (join split zips with `zip -s 0 X.zip --out X_full.zip` first).
2. Install Blender if needed. Import all assets from the video's folder.
3. **Checkpoint 1 - STILLS:** render stills of every character, the main sets, and any key prop. List which model file each character came from. **STOP and WAIT for OK.**
4. **PREVIEW:** render the first 6 seconds at 540x960 with sound, send it to the owner, and **keep going without waiting** (stop and fix only if the owner replies with changes).
5. **FRAME-BY-FRAME CHECK** before the final render (section 8). Fix everything, re-check, send the contact sheets + what you fixed, and **keep going into the final render without waiting**.
6. **Final render:** 720x1280, fast settings, then upscale to 1080x1920. Vertical 9:16 always.
7. **Commit after every stage.** Save finals in outputs/ and report render times.

## 2. CHARACTERS & ASSETS
- Use ONLY the character models the video's PROMPT.md names, from that video's folder. **Never** reuse older models in the repo unless the PROMPT.md names them. Never build people in code.
- If a shot needs another person, use another clearly different (recolored/re-clothed) copy of an allowed model.
- **Licenses:** CC BY = OK (add the credit line). **CC BY-NC = NOT allowed** (monetized channel). **CC BY-SA = NOT allowed.** No license / unknown = STOP and ask. No ripped game or franchise characters.
- Write a CREDITS.md for every video with each model's full credit line and "Modified: ..." notes.
- **No real brand logos** (Facebook, Walmart, etc.) - make a generic look-alike. No copies of real money.
- Free props/skies/textures: Poly Haven (CC0) is OK.
- **Teeth must always render white** (owner's rule, every video from now on). A missing teeth texture shows purple: fix it in the character's asset folder, never per video. Teen boy: `teen_boy/textures/AvatarTeeth_Color_1K.jpg`; Rocketbox mom: teeth whitened in `f001_head_color.tga`.
- **Shared asset library:** use models from `assets/` (see `assets/ASSETS.md`), then Poly Haven (CC0). Only CC BY / CC0 assets go into `assets/`; add new ones there with their credit line.
- **NO BOXY STAND-INS.** People, vehicles, buildings, rooms, and animals ALWAYS come from real models (assets/, Poly Haven, or models I upload) - never built in code. If one of those is missing, STOP at the stills checkpoint and tell me exactly which models to upload (with Sketchfab search words). Small props (a cooler, a soda can, a knife, a sandwich, a tank, a fence, a pole, a box, a balloon, ropes, wires, particles) you MAY build in code when no model exists - but they must look real: proper curved shapes, bevelled edges, enough detail, real materials and textures, correct real-world size. Never a plain cube/cylinder stand-in. Show built props at the stills checkpoint.

## 3. CHARACTER ANIMATION
- **Use real motion capture first.** If a mocap/ or mixamo/ folder exists, use those clips (retargeted to the character) for walking, running, sitting, climbing, falling, gestures, etc. Only animate by hand when no clip fits - and then copy how a real human moves.
- **Every action, movement and pose must look EXACTLY like a real human being doing it.** Elbows and knees bend only the natural way; joints stay within human limits; weight shifts; arms swing opposite to the legs; no stiff, robotic, or twitching movement.
- Big, readable body language. Faces neutral in calm moments; big clear expressions only at emotional peaks. Other characters react.
- Each action starts at the start of its shot and is clear within 1-2 seconds.
- Feet stay planted - no sliding.
- Follow the HUMAN BODY REFERENCE (section 10) for every character in every shot. Put Blender "Limit Rotation" constraints on every rig using the joint limits in 10.2, so a joint physically can't bend the wrong way.

## 4. HANDS
- Hands must be in the right position **when holding things AND when walking.**
- Fingers wrap around anything held (cups, bags, phones, railings, handles, papers, tools). Both hands on things that need both hands (cart handle, steering wheel).
- When touching a surface or a person, the hand rests ON it - never inside it.

## 5. PHYSICS: NOTHING FLOATS, NOTHING GOES THROUGH ANYTHING
- **Nothing floats.** Everything rests on a surface (except things meant to be falling or flying).
- **Nothing goes through anything else - including body parts:** hands through bodies, arms through torsos, legs through each other, fingers through objects, bodies through chairs/desks/cars/counters, clothes through bodies, objects through walls. Sitting characters sit ON the seat; legs go UNDER desks.

## 6. CAMERA
- **BRISK BUT CLEAR AND FOCUSED (see UPDATES.md 2026-11-24).** Every shot has ONE purpose (what the voice says right then), shown big and clear; the action completes and reads before the shot moves on - never end a shot abruptly; most shots 1.5-2.5 s; NO CUTS - the camera moves from one shot to the next (one continuous camera); the camera always moves with a reason, never random, shaky or frantic.
- **Every move has a purpose:** it follows, reveals, or pushes in on THE FOCUS of that moment. Never move just to move. Never random.
- **THE FOCUS is always the thing the voice is talking about right then** (the person, object, or action). It is always clearly in frame, sharp, and easy to read. When the voice moves on to something new, the camera moves to that new thing - carrying the eye from one to the next (follow a rope, a falling object, a look).
- **In every shot list, name the FOCUS of every shot.**
- The camera is already moving at frame 1, subject visible in frame 1 (never a still start) - a little more energy in the first 2 seconds, but still clear and calm.
- **Never repeat a camera move right after itself, even in a different form** (a fast push-in then a slow push-in counts as a repeat) - unless the next shot is a different scene.
- **NO MOTION BLUR anywhere** and **NO RANDOM COLORS**, color flashes, or tints.
- The camera never fully stops - even holds keep a small purposeful move.
- Wide lens for action, longer lens for faces.

## 7. STORY, TIMING & LOOK
- **Whatever the voice mentions at that moment is the visual focus** and clearly in frame.
- **EVERYTHING the voice mentions must be SEEN on screen at the exact moment it's said** (word-timed with Whisper) - every person, object, place, number, and idea. Nothing appears late or early.
- **NO TEXT ON SCREEN EXCEPT THE SUBTITLES.** No pop-ups, labels, titles, numbers, arrows with words, signs, or notes - show every idea with visuals instead (a growing pile instead of an amount, real objects instead of labels). This overrides any pop-ups written in a video's PROMPT.md. **The ONLY exception:** in "idiot" videos, the word "IDIOT" (with an arrow at the person) may pop up at the very beginning.
- Time everything to the voice with speech recognition (Whisper) - word-level timing, not guesses.
- Look: realistic 3D game graphics, normal human proportions. Lighting: night (blue moonlight + warm lights) OR bright daylight - one base look per video; light may shift for a story beat (night -> dawn). Rim light behind characters so they stand out. Few extras, spread out, plain clothes.
- Captions: white bold, black outline, 2-3 words at a time, centered lower-middle, word-timed to the voice.
- Sound: voice always loudest; sound effects for every action; a music bed that fits the tone.
- Ending: the voice ends 0.5-2 seconds before the video ends; the last image keeps moving.
- **No gore:** never show deaths, injuries, or blood. Cut away before impact; show aftermath only (and keep it clean/cartoonish).

## 8. FRAME-BY-FRAME CHECK (before every final render)
- Render EVERY frame at 360x640 on contact sheets (about 30 frames per sheet, frame numbers on each) and look through EVERY sheet.
- Look for: (a) floating objects, (b) anything going through anything - including body parts, (c) wrong or awkward hands, (d) limbs bending the wrong way / poses a human couldn't do, (e) motion blur or random colors, teeth that are not white, (f) foot sliding, (g) the visual not matching what the voice says.
- Also run scripted checks: feet height above floor, objects resting on surfaces, mesh intersections (including body-to-body), joint rotation limits.
- Fix everything, re-render, re-check. Report what you fixed.
- **PHYSICAL PLAUSIBILITY + LIGHTING PASS - every video runs this before the owner is shown ANYTHING (stills, preview, contact sheets, final).** Run the Zack D scan in `style/zackd_compare/` (README there): `blender_physics.py` on the .blend, `scan.py prepare`, look at every PLAUSIBILITY sheet and ask "what here looks wrong or random? does every body look like a real person or animal?", then `scan.py report`. "Physical plausibility" and "Lighting: main subjects clear" must both say PASS in ZACKD_COMPARE.md. It fails: a fist or grip held out or punching at nothing; anything held or carried (objects, kids, animals) that isn't clamped from both sides or carried from below; a held body staying stiff and level instead of hanging with gravity; anything hanging in mid-air touching nothing; feet or body floating above the ground, or crouching or sitting on thin air; a stiff straight body tipped over like a plank; feet bent at odd angles (standing on the heel with the front of the foot up, on tiptoe, rolled onto the edge); one thing passing through another; a reach or pose aimed at nothing; knees bending backwards; subjects that blend into the background, or a hazy, washed-out image. Fix every fail (RESEARCH_NEEDED.md gets YouTube research on it) and re-run before showing anything.

## 9. REPORTING
- Keep updates short. At each checkpoint, show the images and say exactly what you need from me (OK / changes).
- If something can't be done (blocked download, bad license, missing file), say so plainly - don't guess or work around it silently.

---

## 10. HUMAN BODY REFERENCE - how a real human LOOKS and MOVES (use for every character, every shot)
Numbers are for a normal healthy adult. Use them when posing, when animating by hand, when checking mocap after retargeting, and in the scripted checks.

### 10.1 Body proportions (how a human looks)
- Total height = about 7.5 head-heights. The crotch is at about half the height. The knees are at about one quarter of the height from the floor.
- Shoulders are about 2 head-widths wide (men a bit wider, women a bit narrower; hips wider on women).
- With arms hanging straight down: elbows at waist level, wrists at hip/crotch level, fingertips at mid-thigh.
- A hand is about as long as the face (chin to hairline). A foot is about as long as the forearm.
- Never stretch or squash bones. Left and right sides are the same length. Retargeted characters must keep their own proportions.

### 10.2 Joint limits (a joint must NEVER go past these)
| Joint | Bends forward / closes | Bends back / opens | Sideways | Twist |
|---|---|---|---|---|
| Neck | chin to chest 45° | look up 60° | ear to shoulder 45° | turn head 80° each way |
| Spine (whole back) | bend forward 80° | lean back 25° | side bend 30° | twist 40° each way |
| Shoulder | arm forward/up 180° | arm backward 50° | arm out to the side 180° (above 90° the shoulder blade lifts too) | 70° in / 90° out |
| Elbow | bends 0-145° | **NEVER bends backward** (max 5° past straight) | none | forearm twists 85° each way |
| Wrist | 80° down | 70° up | 20° thumb-side, 30° pinky-side | (twist comes from the forearm) |
| Fingers | each knuckle 90-110° toward the palm | **never more than 10-20° backward** | barely spread | none |
| Hip | leg forward/up 120° (with knee bent; ~80° with knee straight) | leg backward 20° | leg out 45°, across the body 25° | 40° each way |
| Knee | bends 0-140° (calf toward the back of the thigh ONLY) | **NEVER bends backward or sideways** (max 5° past straight) | none | tiny, only when bent |
| Ankle | toes up 20° | toes down 50° | 30° roll in, 15° roll out | none |
- Elbows and knees are hinges: they bend in ONE direction only. Fingers all curl toward the palm.
- When the head needs to turn more than 80°, the shoulders and then the hips turn too.

### 10.3 Standing still (idle) - a human is NEVER perfectly still
- Weight mostly on one leg: that hip is higher, the shoulders tilt the opposite way, the other knee is slightly bent (relaxed). Shift weight to the other leg every 4-8 seconds.
- Breathing: the chest and shoulders rise and fall gently every 3-5 seconds.
- Blinks every 2-6 seconds (each blink about 4 frames). Small natural head movements.
- Arms hang relaxed beside the body, elbows slightly bent, palms facing the thighs, fingers gently curled (more curl toward the pinky), thumb resting beside the index finger. Arms never stick straight out (no T-pose / A-pose ever visible).

### 10.4 Walking
- Normal walk: about 2 steps per second (1 second per full cycle), step length about 40% of the height. Slow/sneaky walk: about 1.2 steps per second. Fast walk: about 2.3.
- The HEEL touches down first, the foot rolls flat, then the toes push off. One foot is ALWAYS on the ground (no flying).
- The knee is almost straight when the heel lands, bends a little to absorb the step, and bends about 60° as the leg swings through.
- The body bobs up and down slightly (about 4-5 cm): highest when passing over the standing foot, lowest when both feet touch.
- Hips twist a little with each step; shoulders twist the OPPOSITE way.
- **Arms swing opposite to the legs** (left leg forward = right arm forward), about 20-30° forward and back from the shoulder, elbows slightly bent (10-30°), hands relaxed and passing BESIDE the hips (never through the body or the legs).
- Feet land under the body, close to the center line (5-10 cm apart sideways), toes pointing slightly outward. Legs never cross through each other.
- Torso upright with a tiny forward lean; eyes look ahead; head steady.
- Feet stay planted while on the ground - NO sliding.
- Drunk walk: uneven step lengths, weaving left and right, arms out a little for balance, stumbles and catches himself - but joints still stay within the limits above.

### 10.5 Running
- About 3 steps per second; there IS a moment with both feet off the ground.
- Clear forward lean from the ankles. Knees lift higher; land on the middle of the foot under the hips.
- Arms bent about 90°, pumping forward and back (not across the body), hands loosely closed.
- Sprinting/chased: bigger arm pump, glances back over the shoulder.

### 10.6 Turning, looking, reaching
- **Eyes lead:** when a character turns to look, the eyes move first, then the head (about 0.1 s later), then the shoulders, then the hips and feet.
- Characters look at what they touch, what they react to, and who is talking.
- Reaching/grabbing: look at the object first, the hand starts opening on the way, then closes AROUND the object. If it's farther than an arm's length (about 40% of the height from the shoulder), the body leans or takes a step.
- Heavy things: bend the knees, use both hands, lean back to balance, move slower.
- Pushing a door/cart: lean into it, legs push, hands flat or gripping.

### 10.7 Sitting down, sitting, standing up
- Sitting down: glance at or feel for the seat, step close, bend the hips and knees TOGETHER while leaning the chest forward, lower slowly, settle.
- Sitting: the butt and thighs rest ON the seat, knees bent about 90°, feet flat on the floor, back against the backrest or leaning a little forward. Hands rest on the thighs, the armrests, or the desk.
- Standing up: slide forward, feet back under the knees, lean the chest forward over the knees, push up with the legs (hands may push on the knees or armrests).
- At a desk/computer: legs UNDER the desk, forearms resting near the keyboard, fingertips ON the keys, wrists nearly straight, eyes on the screen, shoulders relaxed.

### 10.8 Hands (see also section 4)
- Relaxed hand: fingers gently curled, the pinky curled most, the thumb relaxed beside the index finger.
- Gripping: fingers wrap around the object, the thumb presses from the opposite side, skin touches the surface with no gaps and no fingers sinking in. A small object = fingertips; a handle/rail = the whole hand.
- Pointing: index finger straight, other fingers curled into the palm, thumb resting on the middle finger.
- Talking gestures: hands move with the rhythm of speech, mostly between the waist and the chest.

### 10.9 Big actions
- **Anticipation before every big action:** crouch before a jump, pull the arm back before a throw or punch, lean back before running off.
- **Follow-through after:** the arm keeps going after a throw, the body settles after landing, clothes and hair settle a moment later.
- Jumping: crouch, swing the arms back then up, push off; land on the balls of the feet with the knees bending to absorb.
- Falling over: the arms reach out to protect the body, the head tucks.
- Climbing (ladder, railing, window): look at the hold first, hands grip, then feet step onto solid surfaces; always at least 2-3 points touching.
- Surprise/shock: a quick small jump of the shoulders, the head pulls back, the eyes widen, the hands come up.

### 10.10 Timing and weight
- Real-life speed. Nothing happens instantly: most body movements take 0.2-1 second.
- All motion eases in and out (starts slow, speeds up, slows down) - never robotic constant speed, never instant snaps.
- The body's weight is always over the foot or feet holding it up; if a character leans, something balances it (the other arm or leg, a hand on something).
- Bigger/heavier characters move a little slower and land heavier.

### 10.12 ACTING GUIDE - how characters MOVE and IDLE in every shot
**The golden rule: a character only moves when the story needs it. Every movement has a reason the viewer can read. Everything else is calm, natural idle - never frozen, never fidgety, never shaking.**

**A. Idle (when the character isn't doing the shot's action)**
- Use a real standing/sitting idle mocap clip (CMU), slowed if needed - never a frozen pose, never a T/A-pose.
- Allowed idle motion ONLY: slow breathing (chest/shoulders, every 3-5 s), blinks (every 2-6 s), a small weight shift every 4-8 s, tiny head settles. Amplitude small - the viewer shouldn't notice it, only feel that the person is alive.
- NOT allowed in idle: swaying, rocking, hand waving, looking around randomly, fidgeting fingers, bouncing, twitching, jitter of any kind.
- Eyes: always on something with a reason - the thing in the shot's purpose, the person talking, or the object in their hands. Never staring into nothing, never drifting.
- Hands at rest: hanging relaxed (10.3), in pockets, on hips, on a table, or holding their prop steadily. A hand holding something stays STILL unless the action uses it.
- Background characters: even calmer than the main one; they react only when something happens near them.

**B. The action (the movement the shot is about)**
1. **Look first:** eyes -> head -> body turn toward the target (10.6) BEFORE the hand or body moves.
2. **Anticipation:** a small wind-up opposite to the action (lean back before pushing, pull the arm back before throwing, a breath before speaking).
3. **The action itself:** ONE clear action per shot, at real speed (0.3-1 s for most), big enough to read on a phone, starting early in the shot.
4. **Follow-through:** the body overshoots slightly and settles; clothes and hair settle a moment later.
5. **Hold:** the result stays on screen 0.3-0.5 s before the camera moves on (never end the shot mid-action).
6. **Back to idle:** blend smoothly (0.3-0.5 s) into idle - no snap.

**C. Reactions**
- Reactions are short and clear: surprise = quick small shoulder jump + head pulls back + eyes widen; disgust = head pulls back, nose wrinkles; pride = chest up, chin up, small smile; sadness = shoulders drop, head lowers.
- Others in the shot react a beat (about 0.2 s) AFTER the event, not at the same frame.
- Faces neutral in calm moments; strong expression only at the story's peaks.

**D. Talking / listening**
- Speaker: small head nods on the stressed words, hands gesture between waist and chest with the rhythm of speech (only if hands are free).
- Listener: still, eyes on the speaker, a small nod or blink - no random movement.

**E. Moving through space**
- Walks/runs/sits/stands follow 10.4-10.7 exactly; start and stop with a natural step (no instant start or stop), turn with the eyes-head-shoulders-hips order.
- Speed matches the mood: calm = normal walk; sneaky = slow; panic = run with glances back.

**F. Smoothness checks (part of section 8)**
- Filter/smooth mocap curves so no joint jitters frame to frame; check hands, head and feet especially.
- Every blend between clips is 0.3-0.5 s and invisible - no pops.
- Ask for every character in every shot: "Why is this person moving right now?" If there's no story reason, replace it with idle.

### 10.11 Scripted checks (run them in the frame-by-frame check)
- Every joint on every frame is within the limits in 10.2.
- No bone lengths change between frames.
- Feet on the ground don't move horizontally (no sliding) and never sink below the floor or float above it (more than 1 cm).
- No body part intersects another body part, another character, or an object (except intended contact like hands gripping).
- Hands that are holding something are touching it on every frame they hold it.
- Walking: arms swing opposite to the legs; one foot on the ground at all times.

---

## 11. MOTION CAPTURE LIBRARY (mocap/) - how section 3 is done in this repo
- ALL character body movement must come from the mocap clips in `mocap/clips/`
  (CMU motion capture, free for commercial use - see `mocap/README.md` - OR the
  owner's own phone-video clips made with `mocap/phone_mocap.py`, see below), applied
  with `mocap/mocap.py` (`mocap.Sequence` + `mocap.apply`). Do NOT hand-key limb
  rotations and do NOT use the rigs' built-in animations (walking, sit, salute,
  shakehand ...) for body movement, even if a bundle's PROMPT.md suggests it.
- Pick clips from `mocap/clips.csv`. Chain them with `Sequence.add(..., blend=0.3-0.5)`.
- Place and scale the character first, then `mocap.apply(arm, seq, at=..., heading=...)`.
- Sitting: build the seat with `mocap.fit_chair` (or check your own seat with
  `mocap.check`). Climbing a ladder: `mocap.fit_ladder`. Falls/lying: `mocap.fix_floor`.
  Hands on props: `mocap.fix_hands`.
- Run `mocap.check(arm, res, obstacles=[...props...])` for every character in every
  shot and fix anything it reports (floor, props, self-intersection, joints).
- Allowed on top of mocap: facial expressions/shape keys, eye direction, nods (`mocap.nod`), small
  head turns, finger poses for holding objects, and props parented to hands.
- If no clip fits an action, add one from the CMU set (github.com/una-dinosauria/cmu-mocap,
  `mocap/tools_downsample.py`) and list it in `clips.csv` - never use NC/ND mocap
  (LAFAN1, Bandai Namco, ...).
- PHONE MOCAP (owner's own videos): when the owner films the action on a phone, turn it
  into a clip with `python3 mocap/phone_mocap.py <video> --name my_<action> --category <cat>`.
  It writes `mocap/clips/my_<action>.bvh` on the CMU skeleton and adds it to
  `clips.csv` (cmu_id `phone`), so it is used, chained and blended with CMU clips
  exactly like any other clip, on every rig (the teen boy, the Rocketbox mom ...). Every
  rule and check above still applies to it (foot planting, `mocap.check`, the UPDATES.md
  scans, ACTIONS.md lists the phone clip like any other). Only use videos the owner
  filmed or sent for this. Phone clips have no toe, ear or jump data: feet stay flat,
  the head follows the neck, the body stays on the floor - use a CMU clip for jumps.
  Phone clips need no credit line.
- Add to the video's CREDITS.md (when a CMU clip is used): "Motion capture: CMU Graphics Lab Motion Capture
  Database (mocap.cs.cmu.edu), created with funding from NSF EIA-0196217."

## 12. BLENDER INSTALL
- If Blender isn't installed, `pip install bpy==4.2.0` into a Python 3.11 venv
  works (download.blender.org is blocked by the network proxy here).

---

## 13. CAMERA PLAYBOOK (measured frame-by-frame from 5 reference Shorts)
These numbers come from optical-flow measurement of five reference Shorts. Follow them for every video. **Section 6 comes FIRST: calm, clear, always focused on what the voice is talking about. The owner found the videos too fast and crazy - when in doubt, slower and simpler.** Use the numbers below only where they fit that. Section 7 still applies (no text except subtitles).

### 13.1 The numbers
- **Every framing has a FOCUS** (what the voice is talking about) and the move serves it.
- **The camera NEVER stops.** In the references 0-4% of frames are still, and the longest still moment is 0.27 s. Even a "hold" drifts gently: the subject changes size by about 5-10% per second, or the camera slides about 5-10% of the frame width per second.
- **A new framing every 2-3 seconds** (a new framing only when the voice moves on to a new thing). A 25 s video = about 10-12 framings. A 45 s video = about 16-20 framings.
- **Longest hold: 2-4 seconds**, only for a big reveal, a dream bubble, an anatomy cutaway, or a line of dialogue - and still creeping.
- **Framings are joined by SMOOTH GLIDES, not hard cuts.** The camera glides from one FOCUS to the next in about 18-27 frames (0.6-0.9 s) - smooth, eased, easy to follow, never a blur of motion. The whole video should feel like one flying camera. Hard cuts are rare (0-3 per video), only for time jumps or flashbacks, and then as a 3-7 frame dissolve or a 3-frame white flash.
- **Push-ins and pull-backs are about 50/50** - alternate them. Never the same move twice in a row.
- **Easing:** moves start fast and land soft (most of the distance is covered in the first half of the move).
- Inside a framing, only move faster when following real action (a fall, a run), and even then keep it easy to follow (max ~20-25% size change or ~30% of frame width per second).

### 13.2 Openings (first 2 seconds) - use one of these
a. Start tight on a face, then pull back smoothly through a window/windshield/doorway to reveal the scene (about 1 s), then push back in.
b. Start behind someone's shoulder, pushing toward what they are looking at.
c. Start top-down on the subject, then pull up and rotate as the action starts.
d. Start close behind the subject and pull back steadily as they move away or climb.
The first travel move to a new framing happens by 1.5 s.

### 13.3 The move list (pick a different one for each framing)
1. **Over-the-shoulder push** (1.5 s): behind one character, pushing toward the other.
2. **Front retreat:** camera in front of a walking/running character, moving backward at their speed, slightly low (2-2.5 s). The pursuer is visible behind them.
3. **Whip-follow:** when a character bolts, the camera swings with them in 0.3 s, then tracks them.
4. **Wrap-around:** orbit 180 degrees from in front of a moving character to behind them, revealing what is ahead (1-1.5 s).
5. **Through-glass:** push or pull through a windshield/window (0.5-1 s), no clipping.
6. **POV:** rear-view mirror, looking back through the rear window, driver's-eye view (1.5-2.5 s with a slow creep).
7. **Macro insert:** a hand and an object filling the frame (gear shifter, pen, knife, key, finger on a map), 1-1.5 s, slow creep. The important object may have a soft glowing outline.
8. **Crane-up to aerial:** launch up from the subject to a tilted high angle and follow them down the street (1.5-2 s), then dive back down to them.
9. **Dive-in cutaway:** fly into the body or object for an X-ray/anatomy view (2 s hold with a slow push).
10. **Object-follow:** ride along with a flying or falling object (1-1.5 s), slow motion allowed here only.
11. **Line-follow:** travel along a rope/chain/road/cable to arrive at the next subject.
12. **Foreground wipe:** a body, post, fence, or door passes right in front of the lens to hide the change of scene.
13. **Reveal pan:** pan slowly from one character to reveal another right behind or beside them.
14. **Side tracking:** camera runs alongside a moving character in profile.
15. **Slow lateral dolly** along a line of people or a long object (2 s).
16. **Ending move:** a slow push-in on a face, or a slow overhead rotate, that keeps moving until the last frame.

### 13.4 Angles and light
- Low angle looking up for threats and heroes. High angle looking down for victims and the final beat.
- Tilt the camera (roll 10-30 degrees) at danger and at the climax.
- Wide-angle lens close to the face for fear; longer lens for calm medium shots.
- Light may change for a story beat: red on the face when danger appears, a 3-frame white flash for a gunshot or headlights, night turning to dawn at the rescue.

### 13.5 How to chain framings
Mostly smooth glides that follow a look, a line or an object to the next FOCUS (push, pull, slide, crane); use whip-follows, wrap-arounds and dive-ins only rarely, when the story really calls for it; plus some foreground wipes and soft dissolves. The references blur their fast moves; in MY videos motion blur is OFF, so make the glides clean, smooth and eased, and let a foreground wipe hide a change of scene.

### 13.6 Check before rendering
Write a shot list with, for each framing: start time, length, move name from 13.3, start framing, end framing, and how it connects to the next one. Verify: no framing longer than 4 s, average 2-3 s, no still camera anywhere, no move repeated back-to-back, push/pull roughly balanced.
