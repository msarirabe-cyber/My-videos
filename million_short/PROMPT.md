# The Million-Dollar Bill (Alice Pike) - instructions for Claude Code

Make a 33.8-second vertical (1080x1920, 9:16 Shorts) 3D animated Short timed to million_voice.mp3 (32.3s of voice + 1.5s tail), using Blender.
Realistic 3D game look, bright daytime, a big fluorescent-lit Walmart-style superstore (do NOT use the real Walmart logo - use a generic blue-and-yellow store sign that says "MEGAMART"). Dry, annoyed comedy tone. The times below come from the voice's pauses; CHECK THEM WITH SPEECH RECOGNITION (Whisper) and line every visual up exactly with its words.

## WORKFLOW
0) Install Blender if it isn't installed. Everything needed is in this folder.
1) Unzip and import all assets.
2) Render stills of: Alice with her cart, the cashier, the manager, the police officers, the fake million-dollar bill, and the store. List which model file each character came from. Show me and WAIT for my OK.
3) Render a 6-second preview (540x960) of the opening. WAIT for my OK.
4) FRAME-BY-FRAME CHECK before the full render: render every frame at 360x640 on contact sheets (about 30 frames per sheet, frame numbers on each) and look through EVERY sheet for:
   a) floating objects, b) ANYTHING going through anything else - including body parts (hands through bodies, arms through torsos, legs through each other, fingers through objects, bodies through the cart or counter), c) wrong or awkward hand placement, d) limbs bending the wrong way or any pose a real human couldn't do, e) any motion blur or random colors (there must be none).
   Also run scripted checks (feet height above the floor, objects resting on their surfaces, mesh intersections including body-to-body, joint rotation limits). Fix everything, re-render, re-check, and tell me what you fixed.
5) Full render at 720x1280 with fast settings, then upscale to 1080x1920. Commit after every stage. Save in outputs/ and tell me the render times.

## CHARACTERS - USE ONLY THE NEW MODELS IN THIS FOLDER
THE ONLY PEOPLE MODELS ALLOWED ARE cool_man.zip, mr_man_walking.zip, AND dancer-girl.zip FROM THIS million_short FOLDER. The repo has older character models from earlier videos (Man_Player, dave, iwi, catherine, Teen boy, Army Officer, the Skeleton Rig, and any others) - DO NOT USE ANY OF THEM, and don't build people in code.
- dancer-girl.zip (source/Wave Hip Hop Dance (1).fbx, rigged) = ALICE PIKE: casual clothes (purple sweatshirt, jeans, sneakers), a purse. Do NOT use her dance animation - give her normal human walking, pushing the cart, and gestures. FIRST look for a license file or license info inside the zip/FBX: if it's CC BY, add her credit to CREDITS.md. If it's NC, SA, or you can't find any license, STOP and tell me before using her.
- mr_man_walking.zip (scene.gltf, rigged, Mixamo walk) = THE CASHIER (blue store vest, name tag) and TWO POLICE OFFICERS (dark blue uniforms, caps) - each clearly different.
- cool_man.zip (scene.gltf, rigged, built-in animations: Pose, salute, sit, shakehand, walking, cough) = THE STORE MANAGER (white shirt, tie, blue store vest, clipboard).
- Reuse the rigs' built-in animations (walking, cough, shakehand) wherever they fit.

## HARD RULES (every shot)
1. FOCUS: whatever the voice mentions at that moment is the visual focus and clearly in frame.
2. HUMAN MOVEMENT: every action, movement, and pose must look EXACTLY the way a real human being would look doing it - natural, motion-capture-style; elbows and knees bend only the natural way; joints stay within human limits; weight shifts; arms swing opposite to the legs when walking.
3. HANDS: fingers wrap around anything held (the cart handle - both hands on it when pushing, the bill, the phone, the clipboard, the handcuffs).
4. NOTHING GOES THROUGH ANYTHING ELSE - including body parts. The cart's items sit inside the cart, not through its wires; she stands behind the cart, not inside it.
5. NOTHING FLOATS: everything rests on a surface.
6. FIRST 3 SECONDS: THE MOST MOVEMENT OF THE WHOLE VIDEO - the camera is already moving FAST at frame 1; something new every second - but the scene must stay clear.
7. NEW VISUAL EVERY 2-3 SECONDS, never longer.
8. CAMERA - FAST, so it's never boring, but ONLY as long as the scene stays clear and easy to understand: quick pushes and pull-backs, swoops, fast orbits, fast tracking shots, quick rises and dives; quick clean pans between shots.
9. NEVER REPEAT A CAMERA MOVE right after itself, even in a different form (a fast push-in followed by a slow push-in counts as a repeat) - unless the next shot is a different scene.
10. NO MOTION BLUR (turn it OFF everywhere, including fast pans) and NO RANDOM COLORS, color flashes, or tints, even when the camera moves fast.

## SET (build in code)
A huge superstore: the "MEGAMART" sign outside, a parking lot, automatic sliding doors, long aisles with shelves full of products, checkout lanes with conveyor belts, registers, and a "CHECKOUT" sign. A shopping cart piled sky-high (TV box, groceries, a microwave, toilet paper packs, a lamp). THE FAKE BILL: a green bill with a big "$1,000,000" in the corners and a goofy cartoon face in the middle - clearly NOT a copy of real US money.

## SCENES (seconds from the voice file - verify with Whisper)
A 0.00-4.89 "This IDIOT tried to pay for her GROCERIES with a one-million-dollar BILL."
  0.0-1.2: camera already flying FAST down a checkout lane straight at Alice as she slaps the bill on the counter; pop-up "IDIOT" with an arrow at her. 1.2-2.6: fast orbit around her and her overloaded cart; pop-up "GROCERIES". 2.6-4.9: fast push-in to the bill on the counter; pop-up "$1,000,000 BILL".
B 5.49-10.79 "Y'see, in two thousand four, a woman in Georgia named Alice PIKE walked into a WALMART."
  5.5-7.5: aerial dive over a Georgia town to the superstore parking lot; pop-up "2004". 7.5-9.2: Alice walks toward the store, purse on her shoulder; name tag pop-up "ALICE PIKE". 9.2-10.8: the sliding doors open and she walks in; the camera follows her through.
C 11.27-14.74 "She filled up her cart with about sixteen hundred dollars' worth of STUFF."
  Fast montage in the aisles: she grabs a TV box, a microwave, a giant pack of toilet paper and puts each into the cart (hands gripping each item); the cart gets taller and taller; a running total pop-up counts up to "$1,600".
D 15.17-16.45 "Then went to the CHECKOUT."
  She pushes the towering cart into a checkout lane; the camera tracks alongside her. Pop-up "CHECKOUT".
E 16.85-19.61 "And handed the CASHIER a one-million-dollar BILL."
  Over-the-shoulder: she holds out the bill between two fingers; the cashier takes it (his fingers on the bill). Macro on the bill; the cashier squints at it.
F 20.10-21.47 "And she wanted her change."
  Alice holds her palm out flat, waiting, unimpressed; pop-up "CHANGE: $998,400" on the register screen. The cashier stares at her, frozen.
G 22.02-23.60 "So the cashier called the MANAGER."
  The cashier picks up the register phone and talks into it; pop-up "MANAGER?".
H 23.95-25.38 "The manager called the POLICE."
  The manager walks up, looks at the bill, then pulls out his phone and calls; pop-up "POLICE".
I 25.76-27.68 "And Alice went from shopping at WALMART."
  Two police officers walk in through the sliding doors; Alice's face drops. Camera swings from the doors to her.
J 27.89-29.14 "To shopping for a LAWYER."
  Alice in handcuffs (hands behind her back), sitting in the back of a police car, scrolling a phone book of lawyers' ads; pop-up "LAWYER".
K 29.58-33.80 "And THAT'S WHY you should subscribe to my CHANNEL."
  Back at the checkout: the cashier holds the fake bill up to the camera and drops it in the trash; a red "SUBSCRIBE" button pops up and gets clicked. Camera keeps moving 1.5s after the voice ends.

## CAPTIONS & SOUND
- Captions: white bold, 2-3 words at a time, centered lower-middle, timed word by word to million_voice.mp3.
- Sound: voice loudest; store background music and beeping scanners, a "slap" when the bill hits the counter (A), sliding doors (B), items dropping into the cart and a cash-register counter tick (C), cart wheels rattling (D), a record scratch on "change" (F), a phone ring (G), police radio (I), handcuff click (J), a subscribe "click" (K); a dry, deadpan comedy music bed.
