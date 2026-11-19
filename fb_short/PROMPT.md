# The Facebook Burglar (Jonathan Parker) - instructions for Claude Code

Make a 38.3-second vertical (1080x1920, 9:16 Shorts) 3D animated Short timed to fb_voice.mp3 (36.8s of voice + 1.5s tail), using Blender.
Realistic 3D game look. Night for the break-in (blue moonlight + warm lamp light inside), bright daytime for the family coming home and the police. Silly, goofy tone. The times below come from the voice's pauses; CHECK THEM WITH SPEECH RECOGNITION (Whisper) and line every visual up exactly with its words.

## WORKFLOW
0) Install Blender if it isn't installed. Everything needed is in this folder.
1) Unzip and import all assets.
2) Render stills of: Parker in his burglar outfit, Parker at the computer, the family, the police, the house (outside at night and the living room). Show me and WAIT for my OK.
3) Render a 6-second preview (540x960) of the opening. WAIT for my OK.
4) FRAME-BY-FRAME CHECK before the full render: render every frame at 360x640 on contact sheets (about 30 frames per sheet, frame numbers on each) and look through EVERY sheet for:
   a) floating objects, b) ANYTHING going through anything else - including body parts (hands through bodies, arms through torsos, legs through each other, fingers through objects, bodies through chairs/desks), c) wrong or awkward hand placement, d) limbs bending the wrong way or any pose a real human couldn't do, e) any motion blur or random colors (there must be none).
   Also run scripted checks (feet height above the floor, objects resting on their surfaces, mesh intersections including body-to-body, joint rotation limits). Fix everything, re-render, re-check, and tell me what you fixed.
5) Full render at 720x1280 with fast settings, then upscale to 1080x1920. Commit after every stage. Save in outputs/ and tell me the render times.

## CHARACTERS - USE ONLY THESE MODELS (the new ones; no other people models)
- cool_man.zip (scene.gltf, rigged, built-in animations: Pose, salute, sit, shakehand, walking, cough) = JONATHAN PARKER: black hoodie, black beanie, black gloves, a burglar's sack. Use the built-in "sit" animation for him at the computer.
- mr_man_walking.zip (scene.gltf, rigged, Mixamo walk) = EVERYONE ELSE (copies, each clearly different): the dad (sweater, glasses), a teenage son (red T-shirt), and two police officers (dark blue uniforms, caps).
- Dancer girl (dancer-girl.zip, if you already have it from the gas bundle): ONLY if her license is CC BY - use her as the mom (normal motion, no dancing) and add her credit to CREDITS.md. If NC, SA, no license, or not available, leave the mom out (just the dad and son).
- Reuse the rigs' built-in animations (walking, sit, salute) wherever they fit.

## HARD RULES (every shot)
1. FOCUS: whatever the voice mentions at that moment is the visual focus and clearly in frame.
2. HUMAN MOVEMENT: every action, movement, and pose must look EXACTLY the way a real human being would look doing it - natural, motion-capture-style; elbows and knees bend only the natural way; joints stay within human limits; weight shifts; arms swing opposite to the legs when walking.
3. HANDS: fingers wrap around anything held (the jewelry, the sack, the mouse); when typing, fingertips rest ON the keys; when scrolling, his hand is on the mouse and his finger on the wheel.
4. NOTHING GOES THROUGH ANYTHING ELSE - including body parts. His legs are under the desk, not inside it; his body sits on the chair, not inside it; nobody's arm goes through their own body or anyone else's.
5. NOTHING FLOATS: everything rests on a surface.
6. FIRST 3 SECONDS: THE MOST MOVEMENT OF THE WHOLE VIDEO - the camera is already moving FAST at frame 1; something new every second - but the scene must stay clear.
7. NEW VISUAL EVERY 2-3 SECONDS, never longer.
8. CAMERA - FAST, so it's never boring, but ONLY as long as the scene stays clear and easy to understand: quick pushes and pull-backs, swoops, fast orbits, fast tracking shots, quick rises and dives; quick clean pans between shots.
9. NEVER REPEAT A CAMERA MOVE right after itself, even in a different form (a fast push-in followed by a slow push-in counts as a repeat) - unless the next shot is a different scene.
10. NO MOTION BLUR (turn it OFF everywhere, including fast pans) and NO RANDOM COLORS, color flashes, or tints, even when the camera moves fast.

## SET (build in code)
A two-story suburban house in West Virginia (outside at night, a window he climbs through), a living room with a desk and a 2009-style desktop computer (big monitor, keyboard, mouse), a bedroom with a jewelry box on a dresser. The website on the screen: a blue social media page with his profile photo, the name "JONATHAN PARKER", a friends list - do NOT use the real Facebook logo; make it look like a generic blue social site.

## SCENES (seconds from the voice file - verify with Whisper)
A 0.00-3.28 "This idiot robbed a house. But forgot to log out of Facebook."
  0.0-1.1: camera flies FAST over the dark house roof and dives to the window as Parker climbs out with his sack; pop-up "IDIOT" with an arrow. 1.1-2.2: fast swing through the window into the living room to the computer screen glowing with his profile. 2.2-3.28: fast push-in to the screen: pop-up "STILL LOGGED IN".
B 3.63-5.05 "You see, in two thousand nine,"
  Aerial rise over a quiet West Virginia street at night; pop-up "2009".
C 5.22-8.32 "an absolute genius in West Virginia named Jonathan Parker,"
  5.2-6.8: Parker tiptoes up to the house, sack over his shoulder; a pop-up name tag "JONATHAN PARKER". 6.8-8.3: a glowing pop-up "GENIUS" with air quotes appears over his head; camera arcs around him.
D 8.51-9.93 "who wasn't subscribed to my channel,"
  A phone screen with a red SUBSCRIBE button and a big red "X" over it; he shrugs. Camera pulls back fast.
E 10.24-11.19 "broke into a house."
  He pushes up the window and climbs through (hands gripping the sill, one leg over); pop-up "BREAK IN".
F 11.58-13.51 "He grabbed some jewelry. And was about to leave."
  11.6-12.5: macro: his gloved hand opens the jewelry box and grabs a handful of rings and a necklace, puts them in the sack. 12.7-13.5: he turns to go, tiptoeing toward the window. Camera tracks beside him.
G 13.95-15.65 "But then he saw the family's computer."
  He freezes mid-step; his head turns slowly to the glowing computer; camera whips to the screen, then back to his face lit blue. Pop-up "!".
H 15.95-17.70 "And did what any genius robber would do."
  He cracks his knuckles, sets down the sack, and sits down at the desk; pop-up "GENIUS MOVE".
I 18.10-19.44 "He logged into his Facebook account."
  Over-shoulder: he types his username and password (fingers on the keys); his profile pops up on the screen.
J 19.82-20.54 "He scrolled for a bit."
  Macro: his finger rolls the mouse wheel; the screen scrolls; he chuckles at a meme.
K 20.87-22.11 "And then ran off with the jewelry."
  He grabs the sack and runs out through the window; camera stays on the computer, the profile still open.
L 22.54-25.26 "But he forgot one tiny thing. To log out."
  Slow creeping push-in to the screen's "LOG OUT" button glowing in the corner; a tiny pop-up "...forgot this". At "To log out", a big red arrow points at the button.
M 25.59-28.00 "So when the family came home, they found their jewelry missing."
  Daytime: the family walks in the front door; the dad opens the empty jewelry box; shocked faces. Pop-up "JEWELRY: GONE".
N 28.29-30.43 "And the robber's Facebook page open on their screen."
  The son points at the computer; the family leans in around the screen. Camera rises over their shoulders.
O 30.74-33.00 "With his name. His face. And his friends."
  Three fast close-ups on the screen, each with a pop-up circle: his NAME (30.7), his PROFILE PHOTO (31.6), his FRIENDS LIST (32.3).
P 33.43-34.87 "The police had him the same day."
  Parker in his own living room on his couch; two police officers stand at his open door; he looks up, mouth open. Pop-up "SAME DAY".
Q 35.19-38.30 "And they were like. Bruh."
  The two officers look at each other with tired, deadpan faces, then back at him; pop-up "BRUH" big on "Bruh". Camera slowly pushes in and keeps moving until the end.

## CAPTIONS & SOUND
- Captions: white bold, 2-3 words at a time, centered lower-middle, timed word by word to fb_voice.mp3.
- Sound: voice loudest; crickets at night (A-K), a whoosh on the opening dive (A), tiptoe steps (C, F), window creak (E), jewelry jingle (F), a dramatic "dun dun" (G), keyboard typing (I), mouse wheel clicks (J), a door opening and gasps (M), a doorbell and police radio chatter (P), a sad "wah-wah" trombone on "Bruh" (Q); a sneaky, goofy music bed.
