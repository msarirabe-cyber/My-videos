# RULES FOR EVERY VIDEO - read this before any work in this repo

These rules apply to EVERY video, every time. Each video's PROMPT.md says WHAT happens (story, scenes, characters, timings); this file says HOW it must be done. If a PROMPT.md conflicts with a rule here, follow this file unless the PROMPT.md says "this overrides CLAUDE.md".

The owner works only from a phone: keep messages short and clear, show stills as images, and never ask them to run commands on a computer.

---

## 1. WORKFLOW (never skip a step)
1. `git fetch origin main` and merge origin/main into the branch. Unzip the bundle (join split zips with `zip -s 0 X.zip --out X_full.zip` first).
2. Install Blender if needed. Import all assets from the video's folder.
3. **Checkpoint 1 - STILLS:** render stills of every character, the main sets, and any key prop. List which model file each character came from. **STOP and WAIT for OK.**
4. **Checkpoint 2 - PREVIEW:** render the first 6 seconds at 540x960 with sound. **STOP and WAIT for OK.**
5. **FRAME-BY-FRAME CHECK** before the final render (section 8). Fix everything, re-check, and report what you fixed.
6. **Final render:** 720x1280, fast settings, then upscale to 1080x1920. Vertical 9:16 always.
7. **Commit after every stage.** Save finals in outputs/ and report render times.

## 2. CHARACTERS & ASSETS
- Use ONLY the character models the video's PROMPT.md names, from that video's folder. **Never** reuse older models in the repo unless the PROMPT.md names them. Never build people in code.
- If a shot needs another person, use another clearly different (recolored/re-clothed) copy of an allowed model.
- **Licenses:** CC BY = OK (add the credit line). **CC BY-NC = NOT allowed** (monetized channel). **CC BY-SA = NOT allowed.** No license / unknown = STOP and ask. No ripped game or franchise characters.
- Write a CREDITS.md for every video with each model's full credit line and "Modified: ..." notes.
- **No real brand logos** (Facebook, Walmart, etc.) - make a generic look-alike. No copies of real money.
- Free props/skies/textures: Poly Haven (CC0) is OK.
- **Shared asset library:** before building ANY model in code, check `assets/` (see `assets/ASSETS.md`), then Poly Haven (CC0). Build in code only if neither has it, and say what you built. Only CC BY / CC0 assets go into `assets/`; add new ones there with their credit line.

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
- **FIRST 3 SECONDS = THE MOST MOVEMENT OF THE WHOLE VIDEO.** The camera is already moving fast at frame 1; something new every second. Subject visible in frame 1. Never a still start.
- **New visual every 2-3 seconds, never longer.**
- **Fast camera moves so it's never boring - but ONLY as long as the scene stays clear** and easy to understand. Quick pushes and pull-backs, swoops, fast orbits, tracking shots, rises and dives, clean fast pans between shots.
- **Never repeat a camera move right after itself, even in a different form** (a fast push-in then a slow push-in counts as a repeat) - unless the next shot is a different scene.
- **NO MOTION BLUR anywhere** (turn it off, including fast pans) and **NO RANDOM COLORS**, color flashes, or tints, even when moving fast.
- The camera never fully stops - even "holds" creep slowly. No random shaking.
- Smooth eased moves (no robotic straight-line moves). Wide lens for action, longer lens for faces.

## 7. STORY, TIMING & LOOK
- **Whatever the voice mentions at that moment is the visual focus** and clearly in frame.
- Time everything to the voice with speech recognition (Whisper) - word-level timing, not guesses.
- Look: realistic 3D game graphics, normal human proportions. Lighting: night (blue moonlight + warm lights) OR bright daylight - one base look per video; light may shift for a story beat (night -> dawn). Rim light behind characters so they stand out. Few extras, spread out, plain clothes.
- Pop-up graphics (yellow/white bold words, arrows, labels) on key words/objects.
- Captions: white bold, black outline, 2-3 words at a time, centered lower-middle, word-timed to the voice.
- Sound: voice always loudest; sound effects for every action; a music bed that fits the tone.
- Ending: the voice ends 0.5-2 seconds before the video ends; the last image keeps moving.
- **No gore:** never show deaths, injuries, or blood. Cut away before impact; show aftermath only (and keep it clean/cartoonish).

## 8. FRAME-BY-FRAME CHECK (before every final render)
- Render EVERY frame at 360x640 on contact sheets (about 30 frames per sheet, frame numbers on each) and look through EVERY sheet.
- Look for: (a) floating objects, (b) anything going through anything - including body parts, (c) wrong or awkward hands, (d) limbs bending the wrong way / poses a human couldn't do, (e) motion blur or random colors, (f) foot sliding, (g) the visual not matching what the voice says.
- Also run scripted checks: feet height above floor, objects resting on surfaces, mesh intersections (including body-to-body), joint rotation limits.
- Fix everything, re-render, re-check. Report what you fixed.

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
  (CMU motion capture, free for commercial use - see `mocap/README.md`), applied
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
- Add to the video's CREDITS.md: "Motion capture: CMU Graphics Lab Motion Capture
  Database (mocap.cs.cmu.edu), created with funding from NSF EIA-0196217."

## 12. BLENDER INSTALL
- If Blender isn't installed, `pip install bpy==4.2.0` into a Python 3.11 venv
  works (download.blender.org is blocked by the network proxy here).
