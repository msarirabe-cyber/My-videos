# The Shower Burglar (Portland, 2011) - Slimey Films (idiot video) - instructions for Claude Code

Make a 49-second vertical (1080x1920) 3D animated Short timed to shower_short/shower_voice.mp3 (47.5 s including a short echo tail, then 1.5 s more). The voice is sped up and has a room echo on purpose. THE SHOTS are in shower_short/PLAN.txt (20 shots, each with its FOCUS) - follow them exactly, matched to the words with Whisper.

## ALL THE RULES (from CLAUDE.md - read the full file too; these are the ones that matter most here)
WORKFLOW
1. git fetch origin main, merge origin/main. Use Blender (pip install bpy==4.2.0 in a Python 3.11 venv if needed).
2. CHECKPOINT 1 - STILLS: every character, the dogs, the house outside and inside, the bathroom, the police car, and every prop you built. List which file each came from. STOP and WAIT for my OK.
3. CHECKPOINT 2 - PREVIEW: the first 6 seconds at 540x960 with sound. STOP and WAIT for my OK.
4. FRAME-BY-FRAME CHECK before the final render: every frame at 360x640 on contact sheets, plus the scripted checks (feet on the floor, objects on surfaces, mesh intersections including body-to-body, joint limits). Fix everything and tell me what you fixed.
5. Final: 720x1280, then upscale to 1080x1920. Commit after every stage. Report render times.
CAMERA
- Brisk, always moving, always focused on what the voice is talking about right then; clear and easy to read; every move has a purpose; never random, never frantic, never slow and drifting.
- The first 3 seconds have the most movement; the camera is moving at frame 1 with the subject visible.
- Never repeat a camera move right after itself (even in another form). No motion blur. No random colors or tints. The camera never fully stops.
STORY & TEXT
- Everything the voice mentions is SEEN on screen at the exact moment it's said.
- No text on screen except the subtitles and the opening "IDIOT" pop-up with an arrow. Subtitles: white bold, black outline, 2-3 words at a time, lower-middle, word-timed.
- No gore. The voice ends 1.5 s before the video ends; the last image keeps moving.
ANIMATION
- ALL body movement from the mocap library (mocap/, section 11 of CLAUDE.md) - never hand-keyed limbs, never the rigs' built-in animations. Run mocap.check on every character in every shot.
- Every action, movement and pose looks exactly like a real human (CLAUDE.md section 10 joint limits). Big readable body language; faces neutral in calm moments, big expressions at the peaks; other characters react.
- Hands in the right position when holding things and when walking; fingers wrap around the phones, the window sill, the door lock, the towel, the dogs' collars, the handcuffs.
- Nothing floats. Nothing goes through anything - including body parts. The dogs' paws stay on the floor; the towel stays on him; nobody passes through the door or each other.
MODELS
- NO BOXY STAND-INS. People, vehicles, buildings and rooms come only from the models below. Small props you build must look real (curves, bevels, detail, real materials), never plain boxes.
- Only CC BY / CC0 assets. Every one goes in CREDITS.md with its credit line from assets/ASSETS.md.

## CHARACTERS (assets/characters)
- muscular_man (assets/characters/muscular_man - NOT RIGGED YET: rig him first, following the instructions in assets/ASSETS.md, and show him walking at the stills checkpoint) = TIMOTHY: mid 20s, messy short hair, muscular. He wears a dark hoodie and jeans when he breaks in (add them over the model); later wet hair and a white towel around his waist (keep it tasteful - towel always secure; in the shower only his head, shoulders and arms show above frosted glass).
- mr_man_walking = THE HOMEOWNER (a man in his 30s, button-up shirt, work bag) and TWO POLICE OFFICERS (Portland-style dark-navy uniforms). Clearly different copies.

## MODELS (assets/ - credit lines in assets/ASSETS.md)
- House outside: assets/buildings/suburban_house (a leafy Portland street - add trees, a porch light).
- Inside: assets/buildings/living_room and assets/buildings/modern_apartment_interior (hallway and rooms).
- Bathroom with shower: assets/buildings/bathroom_interior.
- Police car: assets/vehicles/police_car_modern (remove or blur any real department name).
- GERMAN SHEPHERDS: assets/animals/german_shepherd - NOT RIGGED YET: rig it first, following the instructions in assets/ASSETS.md (Rigify Wolf meta-rig), and animate it from real dog reference (walk, trot, sit, sniff, pant, ears, tail). Make three copies: the homeowner's two dogs (slightly different coat shades) and a police dog with a vest. Show all three at the stills checkpoint, plus a short test of one walking.
- Build (realistic, not boxy): the phones, the towel, shower steam and water, the police dog's vest, the thought bubble. Sky: a Poly Haven CC0 HDRI.

## SOUND
Voice loudest; evening birds and a distant dog bark (B), a window sliding (B), the shower running and humming (C), keys and the front door (D), dog panting and paws on the floor (D, H), a door slam and a lock click (F), phone beeps (F, H), a police siren and car doors (J), handcuff click (J). NO MUSIC - I add it in editing. Also export shower_voice_only.mp4 (voice, no sound effects) and shower_sfx.wav (sound effects alone).

## CREDITS
CREDITS.md: Muscular mMan, Mr Man Walking, Suburban House, Living Room, Modern apartment interior, Bathroom Interior, Police car, German Shepherd Rig (all from assets/ASSETS.md), plus "Motion capture: CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), created with funding from NSF EIA-0196217."
