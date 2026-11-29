# How to Build the Burj Khalifa (~58 s) - instructions for Claude Code

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE**, except the overrides below. Stills -> STOP for OK; preview + frame check sent and keep going; split the final render. Plan: PLAN.txt. Format reference: reference_bunker.mp4 (study it frame by frame first).

## OVERRIDES (this video copies the reference format)
- LOOK: clean, bright, slightly stylized 3D like reference_bunker.mp4 - a CROSS-SECTION set: the ground is cut open so we see the sand/rock layers, the hole, pillars and slab from the side, with the desert surface and sky above.
- ONE continuous camera, no cuts, ALWAYS side-on to the cross-section like the reference (see CAMERA in PLAN.txt) - no orbits, no dives inside, no side switching. This overrides CLAUDE.md section 13's move list for this video.
- Light: bright daylight, except beat 7 (night pour), beat 12 (hot orange inside) and dawn in beat 15 - story-beat light changes, eased over ~0.5 s.
- NO subtitles and NO music in the render - the owner's chat adds captions + the ending. Sound effects: digging, rumble when sinking, pile-driver thuds, water seep, concrete pour, ice clinks, cracking, pump engine, wind, sizzle (heat), glass clicks, hydraulic push (spire).
- No "IDIOT" pop-up (not an idiot video). No text anywhere.

## Voice
burj_voice.mp3 (41.6 s, already sped up 1.3x - use as is). Beat times are in PLAN.txt. Time every beat with Whisper word timings (pip install --break-system-packages faster-whisper, model small.en; decode to 16 kHz wav and pass a numpy array). Render the voice length + ~1 s.

## Models
- BURJ KHALIFA: "( FREE ) Burj Khalifa Dubai" (https://skfb.ly/6YynW) by SDC PERFORMANCE - CC BY 4.0. File: assets/buildings/burj_khalifa/Burj_Khalifa_Dubai.usdz. Use it for beats 11-15 (including its glass facade and spire). For beats 2, 8, 9 and 10 the "plain tower" is a straight version made from the same model's materials (or the Burj model with its setbacks flattened) - it must look like a real building, not a box.
- BUILDER: Cool Man (assets/characters/cool_man) in a yellow hard hat, orange hi-vis vest, work boots. Never Mr Man Walking. Mocap for all body movement.
- Built in code (must look real, correct size): shovel, round concrete pillars (1.5 m wide), the concrete slab, cracks, groundwater, concrete chute, ice cubes, concrete pumps + pipe (real-looking machines, no logos), the spire sections, wind streaks (thin white curved lines, no text), sand particles.
- Hands: both hands on the shovel handle (one on the grip, one on the shaft); otherwise hands relaxed.

## Rules to check (UPDATES.md)
Every frame: nothing floats, nothing goes through anything (pillars go INTO the ground cleanly - the cross-section shows them inside the sand), the builder's feet planted, real-life staging, compare_reference.py for camera smoothness.
