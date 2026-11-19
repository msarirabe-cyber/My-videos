# Big Apple vs. Mini Apple - instructions for Claude Code

Make a 10.9-second vertical (1080x1920, 9:16 Shorts) 3D animated Short timed to apple_voice.mp3 (9.4s of voice + 1.5s tail), using Blender.
Realistic 3D game look, bright daylight. A quick joke Short: it should feel FAST and punchy the whole way. The times below are estimates (the voice has only one clear pause, at 6.3s) - USE SPEECH RECOGNITION (Whisper) to get exact word times and line every visual up with its words.

## WORKFLOW
0) Install Blender if it isn't installed. Everything needed is in this folder.
1) Unzip and import all assets.
2) Render stills of: the New Yorker with the giant apple in Times Square, the Minnesotan with the tiny apple in snowy Minneapolis (so I can confirm it doesn't look like the New York shots), and the split-screen ending. Show me and WAIT for my OK.
3) Render a 6-second preview (540x960) of the opening. WAIT for my OK.
4) FRAME-BY-FRAME CHECK before the full render: render every frame at 360x640 on contact sheets (about 30 frames per sheet, frame numbers on each) and look through EVERY sheet for:
   a) floating objects, b) two things going through each other, c) wrong or awkward hand placement, d) limbs bending the wrong way or impossible poses.
   Also run scripted checks (feet height above the floor, objects resting on their surfaces, mesh intersections, joint rotation limits). Fix everything, re-render, re-check, and tell me what you fixed.
5) Full render at 720x1280 with fast settings, then upscale to 1080x1920. Commit after every stage. Save in outputs/ and tell me the render times.

## CHARACTERS - USE ONLY THESE MODELS (the new ones; no other people models)
- cool_man.zip (scene.gltf, rigged, built-in animations: Pose, salute, sit, shakehand, walking, cough) = THE NEW YORKER: leather jacket, "I ❤ NY" T-shirt, sunglasses, a coffee cup.
- mr_man_walking.zip (scene.gltf, rigged, Mixamo walk) = THE MINNESOTAN: puffy winter coat, plaid flannel, a knit hat with a pom-pom, mittens.
- Reuse the rigs' built-in animations (walking, salute, shakehand) wherever they fit. Any extra motion must look human.

## PROPS - USE THESE MODELS
- Manhattan.usdz = the NEW YORK CITY skyline/streets for scenes A, B and D, AND (from a different, unrecognizable area of the same model) MINNEAPOLIS for scenes A and C - see SET. Import it into Blender (File > Import > USD). It may come in without textures - if so, give the buildings realistic materials (glass, concrete, brick, lit windows). Scale it so the streets are real size next to the characters, and put Times Square's billboards, taxis and the giant apple on one of its streets. The New Yorker's feet must stand on its street surface.
- apple_model.zip (scene.gltf, a scanned real apple, very high-poly - DECIMATE it to about 50k faces first so renders stay fast) = BOTH APPLES: scaled up to 2 stories tall for the BIG APPLE (resting on the street, not floating, not sinking in), and scaled down to grape-size for the MINI APPLE (pinched between the Minnesotan's thumb and finger). Use the same model for both so the joke reads clearly.

## HARD RULES (every shot)
1. FOCUS: whatever the voice mentions at that moment is the visual focus and clearly in frame.
2. HUMAN MOVEMENT: natural, motion-capture-style; elbows and knees bend only the natural way; joints stay within human limits; weight shifts; arms swing opposite to the legs when walking.
3. HANDS: fingers wrap around anything held (the coffee cup, the tiny apple pinched between his thumb and finger). When the New Yorker leans on the giant apple, his palm rests flat on its surface - not inside it.
4. FIRST 3 SECONDS: THE MOST MOVEMENT OF THE WHOLE VIDEO - the camera is already flying FAST at frame 1; something new every second.
5. NEW VISUAL EVERY 2 SECONDS, never longer (this is a short joke - keep it snappy).
6. CAMERA - FAST, HIGH ENERGY: quick pushes and pull-backs, swoops, fast orbits, quick rises and dives; 4-6 frame whip-pans between shots with motion blur; never still; never the same move twice in a row. No random shaking. Subject and captions stay readable.
7. NOTHING FLOATS, NO CLIPPING: the giant apple sits on the ground; the tiny apple sits in his fingers; snow on the Minneapolis streets, feet on top of the snow.

## SET (build in code)
New York: use Manhattan.usdz, plus billboards, yellow taxis, and the GIANT apple (apple_model, 2 stories tall) in the middle of a street. MINNEAPOLIS: ALSO built from Manhattan.usdz, but from a DIFFERENT, UNRECOGNIZABLE AREA of the model - far from the streets used for New York, with NO famous landmarks or recognizable skyline in frame (no Empire State Building, no Times Square, no tall famous towers). Shoot it from a different angle and height, mostly at street level with medium-height buildings. Disguise it as Minneapolis in winter: thick snow on the streets, sidewalks and rooftops, snowbanks, falling snow, a gray overcast sky, bare trees, a "WELCOME TO MINNEAPOLIS" street sign. The TINY apple (apple_model, grape-size). The two cities must NOT look like the same place.

## SCENES (seconds from the voice file - estimates, verify with Whisper)
A 0.00-2.80 "New York is the exact opposite of Minnesota..."
  0.0-1.4: camera dives FAST between New York skyscrapers down to the New Yorker on the street, sipping coffee; pop-up "NEW YORK". 1.4-2.8: hard whip-pan to snowy Minneapolis; the camera swoops low down a snowy street to the Minnesotan waving with his mitten; pop-up "MINNESOTA". A big "VS" pops between the words.
B 2.80-6.30 "...because New York is where the Big Apple is..."
  2.8-4.5: the camera rises fast up the side of the GIANT apple in Times Square to reveal how huge it is; pop-up "BIG APPLE". 4.5-6.3: the New Yorker walks up and leans on it with one hand, looking cool; a taxi honks past. Fast orbit around them.
C 6.62-9.40 "...while Minnesota is where the Mini Apple is."
  6.6-8.0: whip-pan to snowy Minneapolis; fast push-in toward the Minnesotan's mitten as he holds up a TINY apple between his thumb and finger; pop-up "MINI APPLE" with a tiny arrow. 8.0-9.4: macro close-up of the tiny apple next to his proud smiling face.
D 9.40-10.90 (tail)
  Split screen: the giant apple on the top half, the tiny apple on the bottom half; pop-up "EXACT OPPOSITES ✓". The camera keeps moving (slow push) until the end.

## CAPTIONS & SOUND
- Captions: white bold, 2-3 words at a time, centered lower-middle, timed word by word to apple_voice.mp3.
- Sound: voice loudest; city traffic and a whoosh on the dive (A), wind and a crunchy snow footstep (A, C), a taxi honk (B), a big "BOOM" sting on BIG APPLE (B), a tiny squeaky "boop" on MINI APPLE (C), a rimshot at the end (D); a quick upbeat music bed.
