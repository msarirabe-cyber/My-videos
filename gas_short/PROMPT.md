# He Fell Asleep at Work and It Saved His Life - instructions for Claude Code

Make a 34-second vertical (1080x1920, 9:16 Shorts) 3D animated Short timed to gas_voice.mp3 (32.5s of voice + 1.5s tail), using Blender.
Realistic 3D game look. Night: blue moonlight outside, harsh fluorescent light inside the gas station store. The times below come from the voice's pauses; the voice is fast, so CHECK THE TIMINGS WITH SPEECH RECOGNITION (Whisper) and adjust so every visual lands exactly on its words.

## WORKFLOW
0) Install Blender if it isn't installed. Everything needed is in this folder.
1) Unzip and import all assets.
2) Render stills of the clerk, the manager, the two robbers, the second clerk, and the gas station (inside and outside). Show me and WAIT for my OK.
3) Render a 6-second preview (540x960) of the opening. WAIT for my OK.
4) FRAME-BY-FRAME CHECK before the full render: render every frame at 360x640 on contact sheets (about 30 frames per sheet, frame numbers on each) and look through EVERY sheet for:
   a) floating objects, b) two things going through each other, c) wrong or awkward hand placement, d) limbs bending the wrong way or impossible poses.
   Also run scripted checks (feet height above the floor, objects resting on their surfaces, mesh intersections, joint rotation limits). Fix everything, re-render, re-check, and tell me what you fixed.
5) Full render at 720x1280 with fast settings, then upscale to 1080x1920. Commit after every stage. Save in outputs/ and tell me the render times.

## CHARACTERS - USE ONLY THESE MODELS (no other people models)
- cool_man.zip (scene.gltf, rigged, has built-in animations: Pose, salute, sit, shakehand, walking, cough) = THE CLERK. Night-shift uniform: red vest with a name tag, cap. Use its built-in "sit" animation for him sitting behind the counter.
- mr_man_walking.zip (scene.gltf, rigged, Mixamo walk) = THE TWO ROBBERS. Two copies: black hoodies, ski masks, gloves; make them different heights/colors.
- cool_man.zip (second copy, recolored: green vest, different hair color, no cap) = THE CLERK AT THE SECOND GAS STATION.
- dancer-girl.zip (source/Wave Hip Hop Dance (1).fbx, rigged) = THE MANAGER (business-casual clothes, lanyard). Do NOT use her dance animation; give her normal walking and gestures. If this model can't be used, make the manager a third copy of mr_man_walking (shirt and tie) instead.
- Reuse the rigs' built-in animations wherever they fit (walking, sit). Any extra motion must look human.

## HARD RULES (every shot)
1. FOCUS: whatever the voice mentions at that moment is the visual focus and clearly in frame.
2. HUMAN MOVEMENT: natural, motion-capture-style; elbows and knees bend only the natural way; joints stay within human limits; weight shifts; arms swing opposite to the legs when walking.
3. HANDS: fingers wrap around anything held (the cash, the bag, the coffee cup, the manager's hand on his shoulder, the register drawer).
4. FIRST 3 SECONDS: THE MOST MOVEMENT OF THE WHOLE VIDEO - the camera already flying fast from frame 1, big swoops, a fast orbit, fast push-ins, and the clerk already in motion. Something new every second in the first 3 seconds.
5. NEW VISUAL EVERY 2-3 SECONDS, never longer, for the rest of the video.
6. CAMERA - FAST, HIGH ENERGY: quick pushes and pull-backs, swoops, fast orbits, fast tracking shots, quick rises and dives; 4-6 frame whip-pans between shots with motion blur; never still; never the same move twice in a row. No random shaking. Subject and captions stay readable.
7. NOTHING FLOATS, NO CLIPPING: everything rests on a surface; the clerk's head rests ON the counter, not inside it; nothing passes through anything else.
8. NO GORE: never show the second clerk being hurt. Cut away before anything happens; show only police lights and tape afterward.

## SET (build in code)
A small 24-hour gas station at night: canopy with bright lights, two fuel pumps, a lonely road with a second gas station visible far down the road; inside: counter with a cash register, snack shelves, a coffee machine, a wall clock, a buzzing fluorescent light, a security camera. A duffel bag, cash bills, police cars with flashing red/blue lights, yellow police tape.

## SCENES (seconds from the voice file - verify with Whisper)
A 0.00-3.40 "He fell asleep at work... and it saved his life."
  0.0-1.6: camera flies FAST down the empty night road, swoops under the gas station canopy and through the glass door, whips around to the clerk slumped asleep on the counter, a "Zzz" floating up. 1.6-3.4: fast orbit around him as a glowing pop-up "SAVED HIS LIFE" appears; fast push-in to his snoring face.
B 3.40-7.45 "You see, one night, a gas station clerk was working the midnight shift."
  3.4-5.4: aerial glide over the gas station at night, pop-up "MIDNIGHT SHIFT". 5.4-7.4: the clerk sits behind the counter (built-in "sit" animation); the wall clock hits 12:00. Camera tracks along the counter to him.
C 7.45-9.35 "And he was getting tired."
  He yawns big, rubs his eyes, sips coffee; his eyelids droop. Camera pushes in on his face.
D 9.35-11.70 "So he put his head down and fell asleep."
  He folds his arms on the counter and lays his head on them; a "Zzz" pops up. Camera arcs around him and rises.
E 11.70-17.55 "Hours later, his manager shook him awake and told him that while he was snoring, the store had been robbed."
  11.7-13.8: dawn light; the manager rushes in and shakes his shoulder; he jolts up, confused. 13.8-15.6: flashback in blue tint: the two masked robbers creep past the snoring clerk, empty the register into a duffel bag. 15.6-17.5: back to dawn: the open, empty register; pop-up "ROBBED!". Camera moves fast between them.
F 17.55-20.25 "After they took the cash, they just left him alone."
  Flashback: one robber looks at the snoring clerk, shrugs to the other, and they walk out the door with the bag (use the Mixamo walk). Camera tracks them out.
G 20.25-21.70 "Which saved his life."
  Back to the clerk, wide awake now, hand on his chest, realizing; pop-up "SAVED". Fast push-in.
H 21.70-26.60 "Because that same night, they robbed the gas station down the road too,"
  The robbers walk down the dark road toward the second gas station; camera swoops ahead to it and through the window: the second clerk is wide awake, standing behind his counter. Pop-up "SAME NIGHT".
I 26.60-27.95 "and killed the clerk there,"
  Hard cut: the second station from outside, flashing police lights, yellow tape across the door, a police car. No violence shown. Slow push-in.
J 27.95-28.20+ "because he was awake."
  Quick contrast: split view - the second clerk's wide-awake eyes on one side (before), the first clerk's sleeping face on the other. Pop-up "AWAKE".
K 28.20-34.00 "So next time your boss catches you sleeping at work, just tell them it's for safety reasons."
  Daytime: the clerk sleeps on the counter again; the manager walks in, hands on hips; he opens one eye and holds up a sign "SAFETY REASONS". Pop-up "SAFETY FIRST". Camera arcs around them and keeps moving 1.5s after the voice ends.

## CAPTIONS & SOUND
- Captions: white bold, 2-3 words at a time, centered lower-middle, timed word by word to gas_voice.mp3.
- Sound: voice loudest; fast whoosh into the store (A), snoring (A, D, K), fluorescent buzz, a clock tick at midnight (B), a yawn (C), the manager's frantic voice mumble and a jolt sting (E), the register drawer and cash rustle (E), footsteps (F, H), a distant police siren (I), a "ding" on SAFETY REASONS (K); a tense but playful music bed.
