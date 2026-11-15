# The Bullet That Waited 20 Years - instructions for Claude Code

Make a 38-second vertical (1080x1920, 9:16 Shorts) 3D animated Short timed to bullet_voice.mp3 (36.8s of voice + 1.5s tail = 38.3s, 919 frames at 24fps), using Blender.
Same overall style as soldier_short / keith_short: realistic 3D game look, warm Texas daylight (1883), the camera always moving.
The times below come from the voice's pauses (ffmpeg silencedetect) and a word-by-word forced alignment (bullet_short/words.json; Whisper's model hosts are blocked in this environment, so pocketsphinx alignment was used - all 101 words matched). Line 2 was re-recorded longer, so scenes C-J moved 2.76s later.

## WORKFLOW
1) Unzip and import all assets in this folder.
2) Render stills of Henry, the girlfriend, the brother, the farmhouse and the big tree. Show me and WAIT for my OK.
3) Render a 6-second preview (540x960) of the opening. WAIT for my OK.
4) FRAME-BY-FRAME CHECK before the full render: render every frame at 360x640 on contact sheets (about 30 frames per sheet, frame numbers on each) and look through EVERY sheet for:
   a) floating objects, b) two things going through each other, c) wrong or awkward hand placement.
   Also run scripted checks (feet height above the ground, objects resting on their surfaces, mesh intersections). Fix everything, re-render, re-check, and tell me what you fixed.
5) Full render at 720x1280 with fast settings (low samples, fastest good-looking engine), then upscale to 1080x1920. Commit after every stage. Save in outputs/ and tell me the render times.

## HARD RULES (every shot)
1. FOCUS: whatever the voice mentions at that moment is the visual focus and clearly in frame.
2. HANDS: fingers wrap around anything held (the revolver, the dynamite, the match, the girlfriend's arm); arms swing naturally, opposite to the legs, when walking.
3. FIRST SECOND: big movement from frame 1 - the bullet already flying and the camera already moving.
4. NOTHING FLOATS: everything rests on the ground or is properly attached; snap feet to the ground; delete stray floating pieces from downloaded models.
5. CAMERA GOES CRAZY - the whole video is high energy:
   - The camera moves FAST all the time: whip pans side to side, fast swoops, dives and rises, barrel rolls / dutch-angle tilts, fast orbits around the characters, crash zooms in and out.
   - Never the same move twice in a row; change direction at least every 0.5-1s (left-right-left swings, up-down swoops).
   - Add handheld-style shake on action beats (shout, gunshot, axe hits, explosion), and speed ramps: fast motion that snaps into slow motion on the bullet moments (A, E, I), then snaps back to fast.
   - Transitions between locations: 4-6 frame whip-blurs in the direction the camera is already moving, so it feels like one nonstop ride.
   - Add strong motion blur on the fast moves (directional blur in compositing is fine) so the speed reads clearly.
   - Keep the subject of each line readable: the camera may fly around it, but whatever the voice mentions must be clearly in frame for at least 0.4s, and captions must stay readable.
6. NO CLIPPING: nothing passes through anything else.
7. NO GORE: no blood, no wounds. Impacts are shown with a 3-frame white flash and the body dropping.

## ASSETS
- Man_Player.usdz = Henry Ziegland (if .usdz won't open, unzip it: scene.usdc). 1880s clothes: white shirt, vest, dark trousers, boots, hat. Age him 20 years for scenes G-J (grey in hair and moustache).
- catherine-fun.zip = the girlfriend (1880s long dress).
- iwi-male-character-04.zip (zip inside source/) = her brother (1880s clothes, hat, revolver).
- pine-forest.zip (source/pine.glb) = trees around the property; pick or scale one as THE big tree (thick trunk).
- Optional, if already in the repo: keith_short/the_free_cars_barn.usdz for the farm and the evening sky from soldier_short/. Otherwise build in code.
- Build in code: a small 1880s Texas wooden farmhouse with a window, a dusty yard and fence, an 1880s revolver, the bullet, a dynamite bundle with a fuse, bark splinters, dust and smoke for the blast.

## SCENES (seconds from the voice file)
A 0.00-4.30 "The bullet missed him... but killed him twenty years later."
  Extreme slow motion: the bullet is almost frozen, spinning slowly (small heat trail). The camera orbits it smoothly the whole time (about one full turn every 2.5 s), spiraling from front to back along its path, changing direction once with gentle height changes (toned down after review: the faster version was too crazy); soft motion blur on the background. The bullet stays sharp and centred the whole time. No crash zooms in this scene. Pop-up "20 YEARS LATER?" at ~2.0s. Ends with a whip-blur out into the 1883 farmhouse.
B 4.30-11.30 "In 1883, Henry Ziegland, who wasn't subscribed to my channel, broke up with his girlfriend in Texas."
  Inside the farmhouse: Henry yelling at his girlfriend, big angry gestures; she backs away, crying. Pop-ups "1883" (~4.5s), "NOT SUBSCRIBED" (~7.2s, on "wasn't subscribed") then "TEXAS" (~10.6s). Camera drifts around them.
C 11.30-13.95 "And her brother was furious."
  Same continuous camera pulls out through the window and swings around outside to find her BROTHER watching through the glass. Push in on his face: jaw clenches, eyes narrow, furious.
D 13.95-16.90 "So he tracked Henry down... and shot at him."
  Brother marches across the yard to Henry, raises the revolver; camera zooms in fast on the barrel; on "shot at him" (~15.8s) muzzle flash + 3-frame white flash.
E 16.90-20.70 "The bullet grazed Henry's face... and got lodged in a tree."
  Slow motion: the bullet skims past Henry's cheek (a tiny scratch line, no blood), his hat flies off; the camera follows the bullet into the trunk of the big tree - bark splinters, the bullet buried in the wood. Macro close-up.
F 20.70-22.05 "Henry survived."
  Henry, hand on his chest, breathing out in relief, touching his cheek. Camera slowly rises. Pop-up "SURVIVED".
G 22.05-25.25 "Twenty years later, he decided to get rid of that tree."
  Pop-up "20 YEARS LATER". Henry, now older, walks up to the same big tree, looks up at it, hands on hips. Camera tracks alongside him.
H 25.25-28.70 "It was too big to cut down... so he used dynamite."
  25.25-26.85: he tries an axe - it barely chips the trunk. 27.05-28.65: he wedges a dynamite bundle at the base and lights the fuse; fuse sparks. Camera pushes in on the fuse.
I 28.70-33.70 "The blast blew the old bullet out of the trunk... straight into Henry's head, killing him."
  The tree explodes in slow motion (wood chips, dust, smoke); X-RAY view inside the trunk shows the old bullet being blasted loose; camera follows the bullet flying out toward Henry; 3-frame white flash on impact (~32.4s); Henry falls backward into the dust. No blood.
J 33.70-38.30 "Twenty years late... but right on target."
  Smoke drifting over the yard; slow push-in on the old bullet lying in the dirt next to Henry's fallen hat. Pop-up "BULLSEYE". Camera keeps moving 1.5s after the voice ends.

## CAPTIONS & SOUND
- Captions: white bold, 2-3 words at a time, centered lower-middle, timed word by word to bullet_voice.mp3.
- Sound: voice loudest; slow-motion whoosh for the bullet (A, E, I); gunshot (D); bark crack (E); axe thunk (H); fuse hiss and a big explosion (H-I); a quirky old-west music bed (whistle/guitar).
