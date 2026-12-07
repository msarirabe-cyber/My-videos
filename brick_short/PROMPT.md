# HOW TO ROB A BANK - vertical PS1-style joke tutorial (~18 s) - instructions for Claude Code

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE**, except the owner overrides below. Voice: `brick_voice.mp3` (this folder). Shot plan: `PLAN.txt`.

A deadpan fake "tutorial" based on the real 2018 Shanghai CCTV clip where one burglar hit his partner in the head with a brick. A calm storyteller voice gives absurd advice; the picture shows Robber 1 doing exactly that to Robber 2. Pure slapstick.

## OWNER OVERRIDES FOR THIS VIDEO (these beat CLAUDE.md / UPDATES.md)
1. **DO NOT STOP OR WAIT FOR THE OWNER'S OK AT ANY STAGE.** Run the whole pipeline to the final in one go.
2. **SEND AN MP4 AT EVERY STAGE** (don't just commit it): stills as images, the preview MP4, the fixed-frames MP4 after the frame check, and the final MP4. Keep working after each send; only stop if the owner replies with changes.
3. **THE SCANS ARE NOT OPTIONAL:** every scan in UPDATES.md runs on EVERY frame, all failures fixed to 0, independent review, QA_REPORT.md. Skipping the OK never means skipping a scan.
4. **HARD CUTS between shots.** Inside each shot the camera moves gently, never still; never the same move twice in a row.
5. **CAMERA RIGHT ON THE ACTION:** whenever something happens, the camera is right there - close-ups and macros on hands, heads, the brick, the glass. Never show an action from a distance. (Only shot 1 is a little wider, and even that is close behind the robbers.)
6. **SLIGHT CARTOON GORE IS ALLOWED:** a few cartoon blood drops in the flying glass, one tooth spinning past, a cartoon bump swelling on his head, cartoon birds/stars circling. PS1 cartoon style - no wound, no cuts shown, no pooling blood, don't linger on it.
7. **ON-SCREEN MEASUREMENTS ARE ALLOWED (only these):** see "MEASUREMENTS" below. No other text, no subtitles.

## LOOK - PS1, EXACTLY LIKE 30 IQ / snakebite_short
Reuse `iq30_video/scripts/ps1.py` (branch `ccr-afd0ca50-9oqxor`): set textures 128 px nearest, props 32 px, decimate 0.5 on big set meshes, vertex wobble 0.006 m, flat-shaded built props, EEVEE 8 samples at 270x480, then `ps1.post_array` (15-bit colour + 4x4 Bayer dither) -> nearest upscale 540x960 -> nearest 1080x1920. Vertical 9:16. Night: blue moonlight + the warm glow from inside the bank; rim light on both robbers.

## CHARACTERS (PSX models, approved face textures)
- **Robber 1 (the thrower):** `assets/characters/psx/psx_walk_cycle_man` (bearded man), dressed as a robber: dark beanie, dark clothes (recolour). Faces from `psx_walk_cycle_man/faces/` on branch `ccr-84efeadc-dtoqjo` (focused/angry for the wind-up, smile/big grin for the proud nod at the end).
- **Robber 2 (the accomplice):** a different approved-face PSX man (e.g. `psx_male_02` / the dark-hair-stubble man - use his approved sheet from `approved_faces/` and its face textures), beanie + dark clothes in a different colour so they're easy to tell apart. Faces: neutral (blank) while carried, eyes closed / "dizzy" after the hit.
- Both ~1.75-1.85 m, within 10 cm of each other (height scan).

## ROBBER 2 IS MOVED LIKE AN OBJECT (owner - important)
- In shot 2 Robber 2 does NOT move himself at all: he is locked in ONE rigid standing pose (arms straight at his sides, feet together, blank face, no mocap, no idle, no blinking) - like a mannequin.
- ONLY Robber 1 moves: mocap lift/carry (`mocap/clips.csv`: `pick_up_box` 143_11, `place_object` 69_72, or add a CMU lift/carry clip). He hugs Robber 2 around the chest, lifts him a few cm off the ground, shuffles, and sets him down facing the window, then nudges his shoulders into place.
- Robber 2's rigid body is parented to Robber 1's hands while carried (one fixed offset, 0-3 mm hand contact, no sliding). His stiff feet dangle a few cm above the ground and land flat when set down.

## SET & PROPS
- Bank: `assets/buildings/low_poly_bank/` (Banca.fbx). **No real bank name or logo** - blank signs. Add a big glass front window (glass material that can shatter). Sidewalk + dark street.
- Brick: built in code - real brick size (about 20 x 9 x 6 cm, chunky look for "15 lb"), bevelled edges, red clay texture, PS1 32 px.
- Measuring props: a small yellow tape measure (built in code), a hanging scale/tag for the brick.

## THE GLASS BREAK (shot 6 - the money shot)
- His head flies forward into the window and the glass SHATTERS around it: pre-fractured glass (cell fracture) with rigid-body shards bursting inward, toward the lens.
- Camera is INSIDE the bank, right at the glass, so the shards fly at the viewer. Slow motion allowed here (object-follow rule).
- The head goes into the hole; his body stays standing outside, then sags. Shards land ON the floor (nothing floats), none go through bodies.

## MEASUREMENTS (only text allowed)
- "three inches": a white measuring line with end ticks between his forehead and the glass, label **3"** above it, white bold with black outline (subtitle font look); the tape measure slides in under it. Pinned in 3D next to the gap (moves with the camera). Pops in on "three", stays ~1.3 s.
- "fifteen pound brick": a hanging tag / label next to the brick reading **15 lb**, pops in on "fifteen", stays ~1.2 s; his arms dip under the weight.
- "at your partner's head": a dotted trajectory line from his hand to the back of Robber 2's head + a small target circle on the head, ~0.8 s, gone before the brick lands. (No words.)

## SCANS - extra notes for this video
- Carried Robber 2: his rigid pose is excluded from the mocap/idle/jitter "must breathe/blink" rules in shot 2 only (log as "intended - carried like an object"); still scanned for intersections (no arms through Robber 1, no feet through the sidewalk), hand contact 0-3 mm.
- Head-through-glass in shot 6 is the gag: exclude only head-vs-glass-hole from the intersection scan during the shatter (log "intended"). Shards vs bodies, shards vs floor: scanned normally.
- Grip: brick = "Big box / heavy object" style, two hands under/around it at pickup, one-hand throw grip (whole hand wrapped, thumb opposite).

## SOUND
Voice loudest. SFX: footsteps on pavement, Robber 1's effort grunts lifting him, stiff "creak" as he's set down, tape-measure zip, heavy brick thud in the hands, a whoosh for the throw, a cartoon BONK on impact, a big glass SHATTER, the tooth "tink" on the floor, cartoon birds tweeting. Sneaky "heist" plucked-strings music bed, low.

## WORKFLOW
Stills -> preview MP4 -> frame check -> ALL scans -> independent review -> QA_REPORT.md -> final MP4, without stopping, sending images/MP4s at each stage. Word-time everything with Whisper (PLAN.txt times are from pause detection - confirm). Commit after every stage. Credits in CREDITS.md (CMU mocap line, models).
