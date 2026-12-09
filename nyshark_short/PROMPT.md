# NEW YORKERS vs SHARKS - vertical PS1-style short (~12 s) - instructions for Claude Code

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE**, except the owner overrides below. Voice: `nyshark_voice_final.mp3` (this folder) = the voice the owner wants in the video: Alex sped up 1.2x with the pitch UNCHANGED (measured to match snakebite_short draft 4 exactly), then the retro PS1 pass the owner chose (owner-approved retro pass: mono, 7 kHz, 5-bit crunch at 80% mix, 180-3400 Hz, steep low-pass 3.2 kHz after the crush so there is no high whine, treble -6 dB, bass +3 dB, slight tape wobble, room echo), -15 LUFS. Give the SFX and music the same retro pass so the whole soundtrack matches. Use THIS file in the final mix AND for Whisper timing. Total voice 9.6 s; the video is ~11.1 s (the gulp runs ~1.5 s after the cut-off). Shot plan: `PLAN.txt`.

Three deadpan "fun facts", and on the third one the narrator is swallowed by a shark mid-word ("subscri—"). The video ENDS on the gulp.

## OWNER OVERRIDES FOR THIS VIDEO (these beat CLAUDE.md / UPDATES.md)
1. **DO NOT STOP OR WAIT FOR THE OWNER'S OK AT ANY STAGE.** Run the whole pipeline to the final in one go.
2. **SEND AN MP4 AT EVERY STAGE** (preview, fixed frames after the frame check, final) and the stills as images. Keep working after each send; only stop if the owner replies with changes.
3. **THE SCANS ARE NOT OPTIONAL:** every scan in UPDATES.md on EVERY frame, fix to 0 errors, independent review, QA_REPORT.md.
4. **HARD CUTS between shots.** Camera right on every action (close-ups/macros), gentle purposeful move inside each shot, never still, never the same move twice in a row.
5. **The SUBSCRIBE BUTTON is allowed** in shot 5 (red rounded button, white bell icon + the word SUBSCRIBE, NO YouTube logo). No other text, no subtitles.
6. **NO ENDING BEAT:** the video ends right after the shark crashes back into the water (last frame still moving). The voice cuts off at "subscri—" - that is intended.
7. **Swallow, not bite:** the narrator disappears whole in one gulp. Cartoon - no blood, no bite marks, no body parts.

## LOOK - PS1, EXACTLY LIKE 30 IQ
Reuse `iq30_video/scripts/ps1.py` (branch `ccr-afd0ca50-9oqxor`): set textures 128 px nearest, props 32 px, decimate 0.5 on big set meshes, vertex wobble 0.006 m, flat-shaded built props, EEVEE 8 samples at 270x480, `ps1.post_array` (15-bit colour + 4x4 Bayer dither) -> nearest 540x960 -> nearest 1080x1920. Vertical 9:16. Bright daylight. Underwater shots: blue-green fog, light rays, floating particles.

## CHARACTERS (two DIFFERENT men)
- **The New Yorker (shot 1):** `assets/characters/psx/psx_male_02` (the roommate). Faces from `psx_male_02/faces/` on branch `ccr-84efeadc-dtoqjo`, PLUS the new owner-approved **evil grin** face: `nyshark_short/assets/newyorker_evil_grin.jpg` (Gemini, approved). Fit it into his face texture like the other faces were made (`assets/characters/psx/tools/`: tiles/fit2), only eyes/brows/mouth changed -> `face_evil_grin.png`. Teeth = LONG, SHARP, POINTY SHARK TEETH (two rows) - keep them as in the approved image, they must read clearly in the zoom.
  - Shirt: white T-shirt with a red heart with a little New York skyline inside it (a look-alike - NOT the real "I ❤ NY" logo, no letters).
- **The subscribe guy (shots 5-6):** a different man = the **blond man** (`approved_faces/sheet_blond_man.jpg` + his face textures), in a dark suit and tie, standing waist-deep in the sea. Faces: smile while talking, shocked for the last frames before the gulp.

## ANIMALS (owner uploads, CC BY - credit lines in CREDITS.md)
- **Shark:** `nyshark_short/assets/stylized-shark.zip` -> `source/Shark_GreatWhite.fbx` + `textures/Body.002-color.png` (rigged, swim animations). Credit: "Stylized Shark" (https://skfb.ly/oStFK) by kasperromer is licensed under Creative Commons Attribution (http://creativecommons.org/licenses/by/4.0/). Modified: PS1 texture/wobble pass. The same shark model in all three shark shots.
- **Snail:** `nyshark_short/assets/basical-snail.zip` -> `source/basical_snail.glb` (+ `textures/Image_0_0.png`), 1 built-in animation. Credit: "Basical_snail" (https://skfb.ly/oQFID) by kenchoo is licensed under Creative Commons Attribution (http://creativecommons.org/licenses/by/4.0/). Modified: PS1 pass. (If the zip in the repo is damaged, STOP and ask the owner to re-upload it.)

## SETS
- NYC sidewalk: generic city street, brick buildings, yellow taxi in the background. No real logos, signs blank.
- Underwater: open ocean, sandy floor far below.
- Riverbank: wet rock, shallow water, reeds.
- Beach: open sea, waist-deep water, horizon.
- Water: the shark breaching = big splash particles + foam; everything that leaves the water drips; nothing floats in the air at rest.

## SCANS - extra notes
- The swallow (shot 6) is the gag: the narrator going INTO the shark's mouth is excluded from the intersection scan for those frames only (log "intended"). He must be fully gone by the time the mouth closes - no limbs sticking through the shark.
- Teeth check: the evil-grin teeth stay inside his mouth area (no teeth texture on the lips/chin), readable at 1080x1920.
- Shark/snail rest ON surfaces when still (snail on the rock, nothing floating).

## SOUND
Voice loudest. SFX: city street noise + a nasty teeth snap (shot 1), deep underwater whoosh as the shark charges (shots 2 and 4), a slimy tiny "squish" + creepy low sting for the snail, ocean waves, the subscribe button "pop", the shark breaching splash + a huge GULP, then splash settling to the last frame. Light quirky "fun facts" music bed, low; it cuts out dead on the breach.
- **LAST SECOND = SCARY + GORY SOUNDS (owner override):** from the breach to the end: a deep horror bass hit / sub-drop as the shark bursts up, a short muffled scream that is cut off by the jaws slamming shut, a heavy wet CRUNCH + bone-crack, wet squelching/chewing, a low growl/rumble, then the splash. Loud and nasty - SOUND ONLY. The picture stays clean (no blood, no body parts - he is swallowed whole).

## WORKFLOW
Stills -> preview MP4 -> frame check -> ALL scans -> independent review -> QA_REPORT.md -> final MP4, without stopping, sending images/MP4s at each stage. Word-time everything with Whisper. Commit after every stage.
