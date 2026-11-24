# The Better Selfie - REMAKE (idiot video) - instructions for Claude Code

**⚠ NEW VOICE COMING.** The old grandpa recording is replaced by a new snarky recording of a new script. If `selfie_voice.mp3` in this folder is still the old one (24.9 s, starts "Police wanted idiot"), DO NOT start: tell the owner you're waiting for the new voice. The new one starts "This IDIOT sent the police a selfie of his ugly face."

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE**, except the overrides below. Checkpoints (stills -> STOP, 6 s preview -> STOP, frame-by-frame check -> final), real models only (no boxy stand-ins), mocap for ALL body movement, hands, nothing floats / nothing clips, everything the voice says is SEEN as it is said, NO TEXT ON SCREEN EXCEPT SUBTITLES + the opening "IDIOT" pop-up + the word "WANTED" on the wanted poster, no motion blur, no random colours, never repeat a camera move back-to-back.

`PLAN.txt` is the owner's own shot list - follow it exactly, one shot per line.

True story: Donald "Chris" Pugh, Lima, Ohio, January 2016 - wanted on a warrant, he saw his mugshot on the police Facebook page, called it ugly, and sent them a selfie to use instead. The police thanked him, posted it, and arrested him.

## OVERRIDES FOR THIS VIDEO (these override CLAUDE.md / UPDATES.md)
1. **BRISK camera** (not the calm camera from UPDATES.md): a NEW shot for EVERY thing the voice says, each shot focused on ONE thing only, clear and big in the frame. Brisk, smooth glides between shots (about 0.4-0.6 s), no blur, never frantic.
2. **No random body movements.** People move ONLY when the story needs it (clicking, posing, covering face, cuffing). Otherwise calm idle (breathing, blinking) - no fidgeting, no random gestures, no swaying.
3. **Hands holding something stay steady** - never wave or move a hand around wildly while it holds a mouse, phone, handcuffs, or anything else.
4. **Donald uses a desktop COMPUTER (monitor, keyboard, mouse, webcam) - NOT a phone.**
5. **The wanted poster SAYS "WANTED"** in big bold letters across the top - the ONLY word allowed on any screen or poster (besides subtitles and the IDIOT pop-up).
6. **NO SHAKING:** no character ever jitters, trembles, vibrates or pops between frames - smooth mocap only; filter/smooth the mocap so hands, heads and bodies never shake.
7. **CLOTHES ARE SMOOTH AND CLEAN:** no clothing layer ever pokes through another layer or through the body (shirt through jacket, body through shirt, pants through shoes, collar through neck) on ANY frame. Fix with shrinkwrap/offsets/hiding hidden body parts under clothes, and check every frame.

## AUDIO
- Voice: `selfie_voice.mp3` (NEW snarky recording, 1.2x, no echo). Time everything with Whisper (word-level).
- The voice ends 0.5-2 s before the video ends; last image keeps moving.
- **NO MUSIC** (the owner adds it). Export: full video (voice + SFX), voice-only WAV, SFX-only WAV.
- SFX: mouse clicks, keyboard taps, a "whoosh" when the message sends, an offended gasp, notification ping at the station, webcam shutter, handcuff click, car doors, police siren (short).

## CHARACTERS - ONLY COOL MAN (the guy with glasses)
- **Donald:** `assets/characters/cool_man/` - plain grey t-shirt, jeans, short messy hair, small goatee, keeps the glasses. Vain.
- **The cop(s):** `assets/characters/cool_man/` copies in a generic dark-blue police uniform and cap (no logos/text), different hair - clearly not Donald.
- **Do NOT use mr_man_walking** (the owner doesn't like him) or any other man model.
- CREDITS.md: Cool Man credit line + "Modified: ..." + the CMU mocap line.

## SETS / VEHICLES / PROPS
- Donald's house: `assets/buildings/suburban_house/` (outside) + `assets/buildings/living_room/` (inside, with a computer desk).
- Police station: `assets/buildings/building_interior_effect/` dressed as a police office (desks, computers, a wall with mugshots).
- Police car: `assets/vehicles/police_car_modern/` (hide real logos/text).
- Code-built props (must look real): computer desk, monitor, keyboard, mouse, webcam, handcuffs.
- **Screens - NO WORDS (except "WANTED" on the poster), NO REAL LOGOS:**
  - The "police Facebook page" = plain blue social page look-alike, a round badge-shaped profile picture, grey post boxes. No logo, no words.
  - **The WANTED photo = a clear wanted poster with the word "WANTED" in big bold letters across the top**, his ugly mugshot (squinting, mouth open, messy hair) in front of height-chart lines, a thick red border, a police badge stamp in the corner. No other words.
  - The selfie = Donald smiling handsomely, nice lighting.
  - The subscribe button = a plain red rounded button with no words.
