# SNAKE BITE TUTORIAL - vertical PS1-style joke tutorial (~18.5 s) - instructions for Claude Code

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE**, except the overrides below. The voice is `snakebite_voice.mp3` (in this folder); the shot plan is `PLAN.txt`.

A deadpan fake "tutorial": a calm storyteller voice gives absurd advice for when a snake bites your butt on the toilet, and the picture shows a man doing exactly that. Pure cartoon comedy: nobody and nothing is shown hurt.

## OVERRIDES FOR THIS VIDEO (owner)
1. **HARD CUTS between shots** (this overrides CLAUDE.md's one continuous camera). Inside each shot: gentle, purposeful camera movement, never still. Never repeat the same move in two shots in a row.
2. **The small red X** in shot 2 is allowed: a plain red X SHAPE (no letters) that slams onto the screen for about 0.5 s. No other graphics.
3. **No ending beat:** the video ends right after the snake loop disappears (voice ends 0.5-1 s before the last frame; the last image keeps moving).

## LOOK - PS1 / PSX, EXACTLY LIKE 30 IQ SCENE 2 (owner)
Copy the 30 IQ PS1 pass as it was built - reuse its code, don't reinvent it:
`iq30_video/scripts/ps1.py` and `scene_bath.py` / `build.py` (branch `ccr-afd0ca50-9oqxor`). Exact settings:
- **Set textures:** shrunk to max **128 px**, nearest-neighbour, interpolation "Closest" (no smoothing) - `ps1.textures(set, 128)`.
- **Small props** (phone, towel): textures **32 px** - `ps1.textures(props, 32)`.
- **Fewer polygons:** Decimate **0.5** on set meshes over 2,000 faces - `ps1.decimate(set, 0.5)`.
- **Vertex wobble:** geometry-nodes vertex snap to a **0.006 m** world grid - `ps1.wobble(set)` (jitter when things move).
- **Flat-shaded, faceted** surfaces where it shows (no smooth shading on built props).
- **Characters (PSX models) stay as they are** - no extra texture shrink; their faces use the approved texture-swap expressions.
- **Render:** EEVEE (Next), **8 samples**, low internal resolution **270x480** (vertical version of 30 IQ's 480x270).
- **Post (every frame):** `ps1.post_array` = **15-bit colour (32 levels per channel) with 4x4 Bayer ordered dither**, then **nearest-neighbour upscale** to 540x960, then nearest-neighbour to the final **1080x1920**. No smoothing at any step.
- At the stills checkpoint show the bathroom and the snake raw vs PS1 side by side (like 30 IQ).
- Vertical 9:16. Bright morning bathroom light, rim light behind him so he stands out.

## MODESTY (owner - important)
- NOTHING private is ever visible. His long shirt/hoodie hangs down over his lap and the toilet seat in every shot; a towel around his waist once he stands.
- The feet shot (shot 1) is a low angle on the floor: shoes, ankles, pants around the ankles - no skin above the knees.
- The in-bowl shot (shot 2) shows only the snake, the bowl rim and his face/shoulders leaning over - frame it so nothing below his chest is seen.
- The bite is a sound effect + his reaction; no bite is shown, no marks, no blood.

## CHARACTERS
- The man: **"You" from 30 IQ scene 2 = `assets/characters/psx/psx_walk_cycle_man`** (the bearded man), loaded the same way as in `iq30_video/scripts/build.py` (`Player walk.fbx` + `Vitalik_edit_2.png`). Faces = his owner-approved sheet `assets/characters/psx/approved_faces/sheet_bearded_man.jpg` (shocked, scream/mouth open, angry for the narrowed eyes, neutral, blink) - use exactly the face textures 30 IQ used. **They are NOT on main yet:** take `assets/characters/psx/psx_walk_cycle_man/faces/` (13 face_*.png + README + expressions.png) and `assets/characters/psx/faces.py` from branch `ccr-84efeadc-dtoqjo` (newest, includes the new "scared" face and the fixed "big grin"). Shots use: neutral + blink (shot 1), shocked -> scream for the jolt, mouth-open "scream" frozen in shot 2, angry for the narrowed eyes (shot 3), neutral/angry while handling the tail. Mocap for all body movement.
- The snake: owner upload `snake/cc0-striped-snake-elaphe-quadrivirgata.zip` (Japanese four-lined rat snake, brown with dark stripes, non-venomous). `source/Q10983-3-1_animation_9_0_8.glb` + `textures/texture2048_0.jpeg`; rigged, 100 spine bones, 1 built-in animation. Model by ffish.asia / floraZia, CC0 (no credit needed; list it in CREDITS.md anyway). Use the spine bones for rising from the bowl, pulling back and curling into the loop. Give it the PS1 pass too (texture 128 px, wobble) so it matches. Keep its face goofy and curious, never scary.
- Everywhere the voice/plan says "python", it means this snake.

## SET & PROPS
- Bathroom: the SAME bathroom as 30 IQ scene 2 = `assets/buildings/bathroom_interior/` (toilet, floor, wall), set up like `iq30_video/scripts/scene_bath.py`.
- Props built in code (realistic shapes, real materials): phone with a blank screen, towel.

## THE SNAKE LOOP (shot 6 - must read clearly)
- He feeds the tail into the snake's own mouth: the camera stays on the mouth so it is obvious the tail goes into ITS OWN mouth.
- The snake becomes a closed loop (ring). With each push the ring gets SMALLER (shrink the loop's radius along the spine, keep the body thickness until the very end), until it is tiny and vanishes with a small "pop" + sparkle puff.
- Clean cartoon magic-trick style - the snake never looks hurt or squashed.

## SCANS - extra notes for this video (all UPDATES.md scans still run on every frame)
- **Grip on the snake's tail** (not in the grip guide): like a rope - whole hand wrapped around the tail, thumb over the fingers, 0-3 mm contact, the tail bends naturally out of the fist; when feeding it in, the other hand guides near the mouth with fingertips touching, never through.
- **Grip on the phone:** "Phone in front (reading/tapping)" row of the grip guide.
- **Allowed overlap (owner):** the tail going INTO the snake's own mouth in shot 6 is the gag - exclude only tail-vs-mouth of the snake from the intersection scan during shot 6, and log it as "intended". Everything else (his hands vs the snake, snake vs bowl/seat, his body vs toilet) is scanned as normal.
- **Snake checks:** the snake rests ON/IN the bowl and water, never through the porcelain; no jitter in its spine bones; the shrinking loop stays smooth (no pops, no stretched textures).
- **Modesty check (every frame):** nothing private visible; shirt/towel covers him in every frame.

## SOUND
Voice loudest. SFX: phone scroll taps, a sharp cartoon "chomp" for the bite, toilet seat creak when he jolts, a "thunk" for the red X, a tense low hum during the stare-down, a rope-slide "zip" as the tail comes out, a soft "gulp" for each push, a "pop" + shimmer at the end. Light, deadpan "documentary" music bed, low.

## WORKFLOW
**DO NOT STOP OR WAIT FOR THE OWNER'S OK AT ANY STAGE (owner override - this overrides the "STOP and WAIT" checkpoints in CLAUDE.md / UPDATES.md for this video).** Run the whole pipeline to the final video in one go: stills (man + expression sheet, snake, bathroom raw vs PS1, feet-shot framing, in-bowl framing) -> preview -> frame check -> ALL scans -> independent review -> QA_REPORT.md -> final. Still send the stills, preview and contact sheets as you go (so the owner can follow), but keep working - only stop if the owner replies with changes.
**THE SCANS ARE NOT OPTIONAL:** every scan in UPDATES.md and the extra notes above runs on EVERY frame, every failure is fixed and re-checked until 0 remain, and the independent review still happens. Skipping the OK never means skipping a scan. Word-time everything to the voice with Whisper (PLAN.txt times are from pause detection - confirm them). Commit after every stage.
