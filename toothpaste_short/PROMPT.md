# The $8 Million Problem Fixed With a Fan - instructions for Claude Code

Make a 48.5-second vertical (1080x1920, 9:16 Shorts) 3D animated Short timed to toothpaste_voice.mp3 (47.0s of voice + 1.5s tail), using Blender.
Realistic 3D game look with a comedic tone. A bright, clean toothpaste factory and a glassy corporate office. The times below come from the voice's pauses; check them with speech recognition (Whisper) so every visual lands exactly on its words.

## WORKFLOW
0) Install Blender if it isn't installed. Everything needed is in this folder - do not look for files from other projects.
1) Import all assets.
2) Render stills of the worker, the CEO, the engineers, the factory line with boxes, the high-tech scale machine and the fan. Show me and WAIT for my OK.
3) Render a 6-second preview (540x960) of the opening. WAIT for my OK.
4) FRAME-BY-FRAME CHECK before the full render: render every frame at 360x640 on contact sheets (about 30 frames per sheet, frame numbers on each) and look through EVERY sheet for:
   a) floating objects (boxes must sit ON the belt), b) two things going through each other, c) wrong or awkward hand placement, d) limbs bending the wrong way.
   Also run scripted checks (feet height, boxes resting on the belt, mesh intersections, joint limits). Fix everything, re-render, re-check, and tell me what you fixed.
5) Full render at 720x1280 with fast settings, then upscale to 1080x1920. Commit after every stage. Save in outputs/ and tell me the render times.

## HARD RULES (every shot)
1. FOCUS: whatever the voice mentions at that moment is the visual focus and clearly in frame.
2. HUMAN MOVEMENT: natural, motion-capture-style movement; elbows and knees bend only the natural way; weight shifts; arms swing opposite to the legs when walking.
3. HANDS: fingers wrap around anything held (boxes, clipboard, blueprints, money stacks, the fan handle, a coffee cup).
4. FIRST SECONDS: lots of movement from frame 1 - the conveyor already running and the camera already flying.
5. NEW VISUAL EVERY 2-3 SECONDS, never longer.
6. CAMERA - FAST, HIGH ENERGY: quick pushes and pull-backs, swoops, fast orbits, fast tracking shots along the conveyor belt, quick rises and dives; 4-6 frame whip-pans between shots with motion blur; never still; never the same move twice in a row. No random shaking. Subject and captions stay readable.
7. NOTHING FLOATS, NO CLIPPING.
8. NO REAL BRANDS: the toothpaste is a made-up brand "SMILEX" in white and teal. No real company logos.

## ASSETS
- Character models (all included in this folder; unzip the .zip files, and if a .usdz won't open, unzip it - it contains scene.usdc):
  Man_Player.usdz = THE WORKER (blue factory overalls, cap, safety glasses pushed up).
  dave-business.zip = THE CEO (sharp suit, tie, slicked hair).
  iwi-male-character-04.zip (has a zip inside source/) = the engineers (white lab coats, hard hats; make 2-3 variations with different colors/hair).
  catherine-fun.zip = an angry customer.
- Build in code: a long factory conveyor belt with rollers, toothpaste tubes being boxed by robotic arms, "SMILEX" boxes, a giant shiny high-tech scale machine with screens, sensors, flashing lights and a siren, a red alarm light, blueprints, money stacks, a corporate office with glass walls, a laptop with a dashboard "EMPTY BOXES CAUGHT: 0", a cheap little desk fan with an extension cord, a pile of empty boxes on the floor behind the belt, a bathroom sink with a mirror.

## SCENES (seconds from the voice file - verify with Whisper)
A 0.00-4.20 "The worker solved the eight-million-dollar problem... with a simple trick."
  0.0-2.6: camera flies fast along the conveyor belt, past boxes, to THE WORKER, who winks at the camera with his arms crossed. Pop-up "$8,000,000" crashes in. 2.6-4.2: quick zoom onto a little desk fan next to him, spinning. Pop-up "SIMPLE TRICK".
B 4.20-7.30 "You see, a big toothpaste company had a problem."
  Fast aerial swoop over a giant "SMILEX" factory building, then crane down through the roof into the busy factory floor. Pop-up "PROBLEM".
C 7.30-11.40 "Every once in a while, a box came off the line... completely empty."
  7.3-9.9: robotic arms put tubes in boxes; camera tracks fast alongside the belt. 10.0-11.4: one box goes by and the camera dives INTO it - X-ray view: it's completely empty. Pop-up "EMPTY!"
D 11.40-13.50 "And customers were furious."
  An angry customer at her bathroom sink opens a SMILEX box, finds nothing, and throws her hands up; quick cut to a pile of angry letters/phone ringing. Camera pushes in fast on her face.
E 13.50-16.15 "So the bosses hired fancy engineers."
  The CEO snaps his fingers; 3 engineers in lab coats and hard hats strut in toward the camera in slow-mo, very serious. Pop-up "FANCY ENGINEERS". Camera rises and arcs around them.
F 16.15-23.00 "And they spent millions and millions of dollars building a high-tech scale that set off alarms whenever an empty box went by."
  16.2-18.5: money stacks fly onto a table; a counter spins up "$1,000,000... $8,000,000". 18.5-21.0: engineers build a giant shiny high-tech scale over the belt (sparks, screens, laser beams). 21.0-23.0: an empty box rolls onto it - red lights flash, siren, a big "ALARM!" pop-up; engineers cheer. Camera swoops around the machine.
G 23.00-25.60 "And it worked. Zero empty boxes."
  The CEO in his glass office gives a thumbs up; a huge green "0" with "EMPTY BOXES" pops up. Camera pushes in on him smiling.
H 25.60-30.00 "A few weeks later, the CEO checked how many empty boxes the alarm had caught."
  Pop-up "A FEW WEEKS LATER". The CEO sips coffee and opens his laptop dashboard; camera glides over his shoulder to the screen showing "EMPTY BOXES CAUGHT:".
I 30.00-30.90 "Zero."
  Crash-in on the screen: a giant "0". The CEO spits out his coffee.
J 30.90-35.95 "He walked down to the factory floor... and found a cheap fan blowing on the conveyor belt."
  30.9-32.8: the CEO marches fast down the factory stairs, camera tracking alongside. 33.1-35.9: he stops dead: a cheap little desk fan taped next to the belt, right before the high-tech scale; camera pushes in on the fan blowing.
K 35.95-40.75 "A worker, who was actually one of the first subscribers to my channel, got tired of the alarm..."
  36.0-38.0: THE WORKER leans on the belt, relaxed; a red "SUBSCRIBER #1" badge pops up on his overalls. 38.0-40.7: flashback - the alarm keeps going off; he covers his ears, annoyed. Camera arcs around him.
L 40.75-43.70 "so he set up a fan to blow the empty boxes off..."
  The worker plugs in the fan; an empty box rolls by and gets blown right off the belt (light, tumbling) onto a pile of empty boxes on the floor. Slow motion as it tumbles, then back to fast. Camera tracks the box.
M 43.70-48.50 "solving the eight-million-dollar problem with his noodle."
  The worker taps his head with one finger and grins; a cartoon noodle/brain icon pops up over his head; the CEO stares, jaw dropped, next to the 8-million-dollar machine. Pop-up "$20 FAN vs $8,000,000". Camera pulls back to show both, still moving after the voice ends.

## CAPTIONS & SOUND
- Captions: white bold, 2-3 words at a time, centered lower-middle, timed word by word to toothpaste_voice.mp3.
- Sound: voice loudest; conveyor belt hum and robotic arm whirs, a "dun-dun" on "EMPTY!", phone ringing (D), finger snap (E), cash/money sounds (F), sparks and lasers (F), a loud siren (F, K), a coffee spit (I), fast footsteps (J), a fan whirr and a box "whoosh" (L), a "ding!" on the noodle (M); a fun, bouncy music bed.
