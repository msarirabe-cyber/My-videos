# Criminal Santa (2017) - Slimey Films (idiot video) - instructions for Claude Code

Make a 46-second vertical (1080x1920) 3D animated Short timed to chimney_short/chimney_voice.mp3 (44.5 s including a short echo tail, then 1.5 s more). The voice is sped up and has a room echo on purpose. THE SHOTS are in chimney_short/PLAN.txt (21 shots, each with its FOCUS) - follow them exactly, matched to the words with Whisper.

## ALL THE RULES (from CLAUDE.md - read the full file too; these are the ones that matter most here)
WORKFLOW
1. git fetch origin main, merge origin/main. Use Blender (pip install bpy==4.2.0 in a Python 3.11 venv if needed).
2. CHECKPOINT 1 - STILLS: every character, the bar outside and inside, the chimney (with its cutaway), the fire truck, the police car, and every prop you built. List which file each came from. STOP and WAIT for my OK.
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
- Hands in the right position when holding things and when walking; fingers wrap around the phone, the ladder rungs, the handcuffs, the Santa hat.
- Nothing floats. Nothing goes through anything - including body parts. Jesse is jammed IN the chimney touching the bricks, never passing through them.
MODELS
- NO BOXY STAND-INS. People, vehicles, buildings and rooms come only from the models below. Small props you build must look real (curves, bevels, detail, real materials), never plain boxes.
- Only CC BY / CC0 assets. Every one goes in CREDITS.md with its credit line from assets/ASSETS.md.

## CHARACTERS (assets/characters)
- cool_man = JESSE: early 30s, short hair, a little stubble, dark hoodie, jeans, sneakers. Make his belly a bit bigger (gently, natural). Soot on him after he's stuck.
- mr_man_walking = firefighters (full turnout gear, helmets) and two police officers (modern dark-navy uniforms). Clearly different copies.

## MODELS (all in assets/ - credit lines in assets/ASSETS.md)
- THE BAR, OUTSIDE: assets/buildings/building_interior_effect (maya2sketchfab.fbx). Turn its ground-floor shop into the bar: warm light in the windows, Christmas lights, a sign shape with no readable text. Add the chimney (below).
- THE BAR, INSIDE (for the fireplace shot): assets/buildings/barranco_bar (bar_end.fbx). It's low-poly PS1 style - upgrade its materials, textures and lighting so it matches the realistic look of everything else. Add the brick fireplace on its wall.
- THE CHIMNEY + FIREPLACE (build, must look real): a narrow square brick chimney (inside opening about 45 cm / 18 in) rising from the bar's roof, with a metal cap, real bricks and mortar, soot inside, a 90-degree bend halfway down, and a small brick fireplace inside the bar. Make a clean cutaway version (one side opened) for the X-ray shots.
- FIRE TRUCK: assets/vehicles/fire_truck/source/fire truck.glb.
- POLICE CAR: assets/vehicles/police_car_modern/Police_car.usdz (remove or blur any real department name).
- Build (realistic): the ladder, the phone, the Santa hat, the Christmas string lights, bricks being pulled off, soot, falling snow. Sky: a Poly Haven CC0 night HDRI.

## SOUND
Voice loudest; night crickets and distant traffic, sneaker steps, ladder rattle, scraping bricks and grunts, heavy breathing in the dark, phone beeps, fire truck siren and radio, handcuff click, phone camera shutter, a "jingle bell" on the Santa hat, a car door and the police car driving off. NO MUSIC - I add it in editing. Also export: chimney_voice_only.mp4 (voice, no sound effects) and chimney_sfx.wav (sound effects alone).

## CREDITS
CREDITS.md: Cool Man, Mr Man Walking, Building + Interior Effect, Barranco Bar, Fire Truck, Police car (all from assets/ASSETS.md), plus "Motion capture: CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), created with funding from NSF EIA-0196217."
