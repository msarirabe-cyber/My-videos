# Posted It Online (idiot video, ~27 s) - instructions for Claude Code

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE**, except the overrides below. Stills -> STOP for OK; then preview, frame check and final render as UPDATES.md says (send and keep going). Real models only (no boxy stand-ins), mocap for ALL body movement, hands, nothing floats / nothing clips, everything the voice says is SEEN as it is said, NO TEXT ON SCREEN EXCEPT SUBTITLES + the opening "IDIOT" pop-up, no motion blur, no random colours, never repeat a camera move back-to-back.

`PLAN.txt` is the shot list - follow it exactly, one shot per line.

## OVERRIDES FOR THIS VIDEO (these override CLAUDE.md / UPDATES.md)
1. **BRISK camera:** a NEW shot for EVERY thing the voice says, each shot focused on ONE thing only, big and clear in the frame. Brisk, smooth glides between shots (about 0.4-0.6 s), no blur, never frantic.
2. **No random body movements, no shaking.** People move ONLY when the story needs it; otherwise calm idle. Hands holding something stay steady.
3. **Clothes smooth and clean** - no layer ever goes through another layer or the body.

## AUDIO
- Voice: `posted_voice.mp3` (snarky, 1.1x, no echo, 26.1 s; speech ends ~25.1 s). Time every shot to its words with Whisper (word-level). Video length ~27 s.
- **NO MUSIC** (the owner adds it). Export: full video (voice + SFX), voice-only WAV, SFX-only WAV.
- SFX: store door bell, stuff being grabbed and stuffed in a bag, running footsteps, front door slam, phone camera "record" beep, upload whoosh, a "like" pop, a subscribe click, three knocks, handcuff click, police radio.

## CHARACTERS - ONLY COOL MAN (the guy with glasses)
- **The idiot:** `assets/characters/cool_man/` - black hoodie, jeans, sneakers, a backpack. Proud, goofy.
- **The cop(s) and the store clerk:** `cool_man` copies, each clearly different (hair, clothes). Cops in a generic dark-blue uniform and cap (no logos/text); clerk in a plain store polo (no logo).
- **Do NOT use mr_man_walking** or any other man model.
- CREDITS.md: Cool Man credit line + "Modified: ..." + the CMU mocap line.

## SETS / VEHICLES / PROPS
- Store: `assets/buildings/building_interior_effect/` dressed as a small convenience store (shelves, counter) - no brand names or readable labels anywhere.
- His home: `assets/buildings/living_room/`; front door of `assets/buildings/suburban_shabby_house/`.
- Police: an office in `building_interior_effect` for the cop at a computer; `assets/vehicles/police_car_modern/` (hide real logos/text).
- Code-built props (must look real): snacks, energy drinks, headphones, a cap, a backpack, his phone, the cop's computer, handcuffs. No real brands, no readable labels.
- **Screens - NO WORDS, NO REAL LOGOS:** the video app = a plain generic video feed (no logo, no words); the "like" = a plain heart icon; the subscribe button = a plain red rounded button with no words.

## CHECKS
CLAUDE.md section 8 frame-by-frame check (and the UPDATES.md rules). Report fixes and render times. Commit after every stage.
