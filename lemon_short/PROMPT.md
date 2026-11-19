# The Lemon Juice Robber (McArthur Wheeler) - instructions for Claude Code

Make a 44.6-second vertical (1080x1920, 9:16 Shorts) 3D animated Short timed to lemon_voice.mp3 (43.1s of voice + 1.5s tail), using Blender.
Realistic 3D game look, Pittsburgh, 1995, bright daytime for the robberies, night for the news and arrest. The voice was sped up 1.3x - the times below are ESTIMATES from the voice's pauses (the second half is especially rough) - USE SPEECH RECOGNITION (Whisper) to get exact word times and line every visual up with its words.

## WORKFLOW
0) Install Blender if it isn't installed. Everything needed is in this folder.
1) Unzip and import all assets.
2) Render stills of: the MUGSHOT (scene A), Wheeler with lemon juice on his face, a bank teller, a policeman, the two scientists, the bank interior. Show me and WAIT for my OK.
3) Render a 6-second preview (540x960) of the opening. WAIT for my OK.
4) FRAME-BY-FRAME CHECK before the full render: render every frame at 360x640 on contact sheets (about 30 frames per sheet, frame numbers on each) and look through EVERY sheet for:
   a) floating objects, b) two things going through each other, c) wrong or awkward hand placement, d) limbs bending the wrong way or impossible poses.
   Also run scripted checks (feet height above the floor, objects resting on their surfaces, mesh intersections, joint rotation limits). Fix everything, re-render, re-check, and tell me what you fixed.
5) Full render at 720x1280 with fast settings, then upscale to 1080x1920. Commit after every stage. Save in outputs/ and tell me the render times.

## CHARACTERS - USE ONLY THESE MODELS (the new ones; no other people models)
- cool_man.zip (scene.gltf, rigged, built-in animations: Pose, salute, sit, shakehand, walking, cough) = McARTHUR WHEELER. Make him big and stocky, short hair, baggy 90s clothes (oversized plaid shirt, jeans, sneakers). A shiny wet yellow sheen on his face when the lemon juice is on.
- mr_man_walking.zip (scene.gltf, rigged, Mixamo walk) = EVERYONE ELSE (copies, each clearly different): a bank teller (white shirt, tie), a second teller at the second bank (different colors), two Pittsburgh policemen (dark blue uniforms, caps), a TV news anchor, the two scientists (white lab coats, glasses - make them different heights and hair), and a viewer at the end (hoodie, on a couch).
- Dancer girl (dancer-girl.zip, if you already have it from the gas bundle): ONLY if her license is CC BY - then use her as the second bank teller and the TV news anchor (normal motion, no dancing) and add her credit to CREDITS.md. If NC, SA, no license, or not available, skip her.
- Reuse the rigs' built-in animations (walking, sit, shakehand, salute) wherever they fit. Any extra motion must look human.

## HARD RULES (every shot)
1. FOCUS: whatever the voice mentions at that moment is the visual focus and clearly in frame.
2. HUMAN MOVEMENT: natural, motion-capture-style; elbows and knees bend only the natural way; joints stay within human limits; weight shifts; arms swing opposite to the legs when walking.
3. HANDS: fingers wrap around anything held (the lemon, the Polaroid camera, the photo, the bag of cash, the mugshot board, the handcuffs, the phone). When he rubs juice on his face, his palms touch his cheeks - not inside his head.
4. FIRST 3 SECONDS: THE MOST MOVEMENT OF THE WHOLE VIDEO - the camera is already flying FAST at frame 1; something new every second.
5. NEW VISUAL EVERY 2-3 SECONDS, never longer, for the rest of the video.
6. CAMERA - FAST, HIGH ENERGY: quick pushes and pull-backs, swoops, fast orbits, fast tracking shots, quick rises and dives; 4-6 frame whip-pans between shots with motion blur; never still; never the same move twice in a row. No random shaking. Subject and captions stay readable.
7. NOTHING FLOATS, NO CLIPPING: everything rests on a surface; the lemon juice is a thin sheen on his skin, not a separate floating layer.
8. No violence: he holds a gun low at his side in the robberies, never fires it, nobody gets hurt.

## SET (build in code)
Wheeler's small apartment (bathroom mirror, kitchen with lemons and a juicer), two 1995 bank interiors (teller counters with glass, security cameras on the ceiling with blinking red lights, a lobby), a police booking room with a height chart wall, a 90s CRT TV showing the news, a science lab with a whiteboard, a living room couch.

## SCENES (seconds from the voice file - ESTIMATES, verify with Whisper)
A 0.00-2.03 "This idiot thought he could get away with robbery..."
  THE MUGSHOT, from frame 1: Wheeler in front of the height chart wall, holding a mugshot board ("PITTSBURGH POLICE 1995"), looking REALLY STUPID AND WEIRD: eyes crossed, tongue sticking out to one side, eyebrows at different heights, lemon slices stuck in his ears, face shiny with juice. The camera ZOOMS UP FAST at his face from far back while police cameras FLASH again and again (white flash 3 frames each, 4-5 flashes); pop-up "IDIOT" with an arrow. End on an extreme close-up of his goofy face.
B 2.29-3.96 "...because he put lemon juice on his face."
  Macro: his hand squeezes a lemon right over his face, juice dripping; then he rubs it on his cheeks with both palms. Camera whips around him. Pop-up "LEMON JUICE".
C 4.14-9.58 "You see, in nineteen ninety-five, a man in Pittsburgh named McArthur Wheeler learned that lemon juice can be used as invisible ink."
  4.16-5.77: aerial swoop over 1995 Pittsburgh (rivers, bridges), pop-up "1995". 5.77-7.54: Wheeler walks down the street, name tag pop-up "McARTHUR WHEELER". 7.54-9.54: macro on paper: a hand writes with a lemon-juice brush - the writing disappears; pop-up "INVISIBLE INK".
D 9.85-11.08 "Which is true... sometimes."
  A hand holds the paper over a lamp - the brown writing appears; pop-up "TRUE" then a smaller "...sometimes".
E 11.26-14.50 "But he thought, if he rubbed it on his face... his face would be invisible too."
  Dream bubble over his head: him with an invisible head - an empty shirt collar walking around. Camera pushes in to the bubble, then pops back out to his excited face.
F 14.88-20.32 "To test it, he rubbed some juice on his face and took a selfie with a Polaroid camera... but forgot to point it at his ugly face."
  14.84-16.54: bathroom mirror: he rubs juice on his face. 16.54-18.23: he holds the Polaroid up for a selfie - camera swings behind him to reveal the lens pointing at the CEILING. 18.46-20.31: FLASH; the Polaroid photo slides out; pop-up "UGLY FACE" with an arrow at him.
G 20.49-23.44 "And when he didn't see his face in the picture, he KNEW he was INVISIBLE."
  Close-up of the photo in his hand: just a ceiling light, no face. Fast push-in on his face as his eyes go huge; pop-up "INVISIBLE!" with sparkles. He pumps his fist.
H 23.75-29.17 "So he walked into two banks and robbed them both... smiling at the security cameras."
  23.77-25.54: he walks into bank #1, no mask, juice-shiny face; tracking shot. 25.54-27.23: a quick cut to bank #2 - the teller fills a bag with cash and hands it over (both hands gripping). Pop-up "2 BANKS". 27.46-29.16: security-camera view (grainy, timestamp "04/19/1995") - he looks straight into the camera, smiles big and waves.
I 29.32-34.92 (approx) "Within an hour, the police were at his door... and they arrested the idiot. His story was so dumb that two scientists studied it,"
  29.31-30.23: night, a CRT TV shows his smiling face on the news, a clock pop-up "1 HOUR". 30.54-32.31: police knock on his door; he opens it, stunned. 32.31-33.62: they cuff him (hands behind back, cuffs closed on his wrists); pop-up "ARRESTED". 33.62-34.92: two scientists in a lab read a newspaper headline "BUT I WORE THE JUICE".
J 35.18-39.92 (approx) "and that's how the Dunning-Kruger effect was discovered: the dumber you are, the smarter you think you are."
  The scientists write on a whiteboard: a graph with "DUMB" and "THINKS HE'S SMART"; pop-up "DUNNING-KRUGER EFFECT". Then a cutaway to Wheeler in jail, proudly tapping his head; pop-up "GENIUS?".
K 40.19-44.40 (approx) "So you're probably not subscribed 'cause you think you're too smart for my channel... but then you remember... the dumber you are, the smarter you think you are."
  A guy on a couch scrolling his phone with a smug face, a lemon slice on the table; pop-up "TOO SMART". Then a lightbulb pops above his head, his face drops, and he quickly taps a red SUBSCRIBE button on his phone (finger touching the screen). Pop-up "SUBSCRIBED ✓". Camera keeps moving 1.5s after the voice ends.

## CAPTIONS & SOUND
- Captions: white bold, 2-3 words at a time, centered lower-middle, timed word by word to lemon_voice.mp3.
- Sound: voice loudest; camera shutter clicks + flash pops (A), a whoosh on the zoom (A), a lemon squeeze squish (B), a sparkle (G), a Polaroid whir (F), bank chime and cash rustle (H), TV news jingle (I), a door knock and handcuff click (I), a marker squeak (J), a lightbulb "ding" and a subscribe click (K); a sneaky, goofy heist music bed.
