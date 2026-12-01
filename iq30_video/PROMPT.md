# POV: The Whole World Has 30 IQ (long-form) - instructions for Claude Code

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE**, except the overrides below. This video is made scene by scene; each scene has its own SCENEn_PLAN.txt and voice file. Current scene: **SCENE2_PLAN.txt** with `scene2_alarm_voice.mp3`.
Stills -> STOP for OK, then preview, frame check and final as UPDATES.md says. Mocap for ALL body movement, hands grip what they hold, nothing floats / nothing clips, scans on every frame + QA_REPORT.md + independent review.

## OVERRIDES FOR THIS VIDEO
1. **Long-form: 16:9, 1920x1080** (render 960x540 or 1280x720 fast, then upscale). Not vertical.
2. **PS1 / PSX look** for EVERYTHING: the PSX characters as they are, and a "PS1 look pass" on every set: textures shrunk to low resolution with nearest-neighbour (no smoothing), fewer polygons where it shows, low internal render resolution scaled up with nearest-neighbour, slight colour banding/dither, subtle PS1 vertex wobble. Sets and characters must match. Show a test frame of each set with the PS1 pass at the stills checkpoint, side by side with the raw set.
3. **NO text on screen and NO subtitles** (the owner adds them). No IDIOT pop-up.
4. The toilet gag: the inside of the bowl IS shown (owner) - a cartoonish low-poly brown blob, PS1 style, comedic, not realistic.
5. **HARD CUTS between shots** (owner) instead of one continuous camera. Inside each shot: gentle, purposeful camera movement, not too fast, never still. Never repeat the same move in two shots in a row.

## CHARACTERS (assets/characters/psx/)
- "You" (main guy): `psx_walk_cycle_man`. Roommate: `psx_male_02`. Unpack sources; ignore built-in walk animations (mocap only).
- Faces: texture-swap expressions per `assets/characters/psx/FACE_TASK.md`. If the owner's Gemini faces (gemini_faces/README.md) have arrived, fit those; otherwise paint them per FACE_TASK. Show the expression sheets at the stills checkpoint.

## SETS
- Bedroom (+ window): `assets/buildings/modern_apartment_interior/`.
- Bathroom (sink + toilet): `assets/buildings/bathroom_interior/`.
- Street below the window: `assets/buildings/old_apartment_building/`.
- Small props built in code, realistic shapes but PS1-textured: twin-bell alarm clock, toothbrush, empty toothpaste spot on the shelf.

## AUDIO
Voice loudest. SFX: alarm ringing, window whoosh, clock landing clatter, roommate mumbling, sink water, toilet lid, brushing, happy "mmm". Light playful music bed.

Commit after every stage. Use the cheapest model that can do the job.
