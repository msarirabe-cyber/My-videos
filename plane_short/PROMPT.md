# The Plane That Landed 35 Years Late - instructions for Claude Code

Make a 38-second vertical (1080x1920, 9:16 Shorts) 3D animated Short timed to plane_voice.mp3 (36.9s of voice + 1.5s tail), using Blender.
Same overall style as soldier_short / bullet_short: realistic 3D game look. The times below come from the voice's pauses; check them with speech recognition (Whisper) if possible so every visual lands exactly on its words.

## WORKFLOW
1) Import all assets.
2) Render stills of the plane (outside and inside the cabin), the skeleton passengers, the captain, and the airport. Show me and WAIT for my OK.
3) Render a 6-second preview (540x960) of the opening. WAIT for my OK.
4) FRAME-BY-FRAME CHECK before the full render: render every frame at 360x640 on contact sheets (about 30 frames per sheet, frame numbers on each) and look through EVERY sheet for:
   a) floating objects, b) two things going through each other, c) wrong or awkward hand placement.
   Also run scripted checks (feet height above the ground, objects resting on their surfaces, mesh intersections). Fix everything, re-render, re-check, and tell me what you fixed.
5) Full render at 720x1280 with fast settings, then upscale to 1080x1920. Commit after every stage. Save in outputs/ and tell me the render times.

## HARD RULES (every shot)
1. FOCUS: whatever the voice mentions at that moment is the visual focus and clearly in frame.
2. HANDS: fingers wrap around anything held (the captain's skeleton hands on the control yoke, workers' hands on the door handle); arms swing naturally, opposite to the legs, when running.
3. FIRST SECOND: big movement from frame 1 - the plane already touching down and the camera already flying.
4. NOTHING FLOATS: everything rests on a surface; the skeletons sit properly in their seats; snap feet to the ground.
5. CAMERA GOES CRAZY - high energy the whole video:
   - Fast whip pans side to side, swoops, dives and rises, barrel rolls / dutch-angle tilts, fast orbits, crash zooms in and out.
   - Never the same move twice in a row; change direction every 0.5-1s.
   - Shake on action beats (touchdown, the doors opening, the skeleton reveal); speed ramps that snap into slow motion on the big reveals (G, I) and back to fast.
   - 4-6 frame whip-blurs between locations in the direction the camera is already moving; strong motion blur on fast moves.
   - Whatever the voice mentions stays clearly in frame for at least 0.4s; captions stay readable.
6. NO CLIPPING: nothing passes through anything else.
7. NOT GORY: the skeletons are clean, dusty, bone-white, a bit eerie but cartoon-safe - no flesh, no blood. Passengers wear faded 1950s clothes and hats over the bones.

## ASSETS
- Already in the repo from earlier bundles (use whatever is there; build in code if missing):
  Man_Player.usdz and iwi-male-character-04.zip = 1989 airport ground workers (orange vests, ear defenders); dave-business.zip = the airport controller in the tower.
  Skies: soldier_short/evening_road_01_puresky_4k.hdr for the 1989 landing; build a bright daytime sky in code for 1954.
- Douglas_Dc_3.usdz = THE plane (if .usdz won't open, unzip it: scene.usdc). Use its exterior, its cabin seats and its detailed cockpit (pilot seat, instrument panel, control yoke). Paint it plain silver with "SANTIAGO 513" on the side; no real airline logos. Make it look new and shiny in 1954 (B) and dusty and faded in 1989 (A, E-H).
- skeleton-rig.zip (source/Skeleton Rig.blend, rigged with an armature) = ALL 92 skeleton passengers and the captain. Instance it; pose each one seated (hips and knees bent, hands on laps or armrests), vary head tilts, dress them in faded 1950s clothes and hats. The captain wears a pilot cap, bony fingers wrapped around the yoke.
- Build in code: an ocean with clouds, a 1989 airport runway and control tower, a 1989 newspaper.

## SCENES (seconds from the voice file)
A 0.00-4.30 "The plane landed in Brazil... thirty-five years after it took off."
  Frame 1: the old silver propeller plane slams down onto a runway, tires smoking, camera swooping alongside low and fast, then rolling around it. Pop-up "35 YEARS LATE" at ~2.5s.
B 4.30-9.40 "In 1954, Santiago Flight 513 left Germany for Brazil."
  Bright day in 1954: the same plane, shiny and new, taking off; camera whips around it and rises above the clouds. Pop-ups "1954", then a map line drawing from GERMANY to BRAZIL across the ocean.
C 9.40-12.60 "And somewhere over the ocean... it vanished."
  The plane over a dark ocean under clouds; camera orbits fast; on "it vanished" (~11.5s) the plane flickers and disappears with a ripple, leaving empty sky.
D 12.60-15.55 "No crash. No wreckage. Nothing."
  Three fast beats: a crossed-out crash icon, empty ocean with a red X pop-up "NO WRECKAGE", then an empty radar screen. Camera dives down to the empty ocean surface.
E 15.55-21.20 "Then, in 1989, the same plane suddenly appeared over Brazil... and landed."
  1989 airport at dusk: the control tower radar suddenly beeps; controller (Dave) leans in, shocked; camera whips out the window to the sky as the old plane bursts out of the clouds; it lands at ~20.4s. Pop-up "1989".
F 21.20-23.60 "Airport workers ran up to the doors."
  Workers sprint across the tarmac toward the plane, arms pumping, glancing at each other; camera runs alongside them, then swings up to the cabin door as a worker grabs the handle.
G 23.60-28.85 "Inside, all ninety-two passengers were still in their seats... as skeletons."
  The door swings open; camera flies inside down the aisle in slow motion past rows of passengers in faded 1950s clothes, seen from behind; on "as skeletons" (~27.6s) a fast whip-around reveals their faces: all skeletons. Pop-up "92".
H 28.85-31.55 "Even the captain was still holding the controls."
  Camera crashes through the cockpit door: the skeleton captain in his pilot cap, bony fingers wrapped around the control yoke. Push in on the hands.
I 31.55-38.40 "This story was made up... by a 1989 newspaper that wasn't subscribed to my channel."
  Hard snap: the whole scene freezes and turns into a printed tabloid front page on a newsstand (1989), headline "GHOST PLANE LANDS WITH 92 SKELETONS!" and a big red stamp "FAKE" slams onto it (~32.5s). Then a red SUBSCRIBE button pops up next to the newspaper with a little bounce (~35s). Camera keeps spinning slowly around the newsstand 1.5s after the voice ends.

## CAPTIONS & SOUND
- Captions: white bold, 2-3 words at a time, centered lower-middle, timed word by word to plane_voice.mp3.
- Sound: voice loudest; propeller engine roar (A, B, E), wind over the ocean, a whoosh when the plane vanishes, radar beeps (D, E), running footsteps (F), a creaky door, a spooky sting on "skeletons", a rubber-stamp THUD on "FAKE", a pop on the SUBSCRIBE button; a fast mysterious music bed.
