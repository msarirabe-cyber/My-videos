# Bad Weed (idiot video, ~19.5 s) - instructions for Claude Code

**READ CLAUDE.md IN THE REPO ROOT FIRST AND FOLLOW EVERY RULE.** Workflow + checkpoints (stills -> STOP, 6 s preview -> STOP, frame-by-frame check -> final), real models only (no boxy stand-ins), mocap for ALL body movement (section 11), human body reference (section 10), hands (section 4), nothing floats / nothing clips (section 5), brisk always-focused camera (sections 6 + 13), everything the voice says is SEEN as it is said, NO TEXT ON SCREEN EXCEPT SUBTITLES + the opening "IDIOT" pop-up, no motion blur, no random colours, never repeat a camera move back-to-back, no gore.

`PLAN.txt` is the shot list (FOCUS + camera for every framing).

## AUDIO
- Voice: `weed_voice.mp3` (1.2x + room echo, 18.2 s). Time everything with Whisper (word-level); PLAN.txt times are estimates.
- Video length ~19.5 s (voice ends ~17.4 s; the last image keeps moving).
- **NO MUSIC** (the owner adds it). Export: full video (voice + SFX), voice-only WAV, SFX-only WAV.
- SFX: plastic bag rustle, a cough, phone dial beeps, police siren (short), car doors, knock on the door, handcuff click, a sad little "bye" wave whoosh.

## YOUTUBE SAFETY (so the video keeps full ads)
- **Never show him smoking, rolling, or getting high.** No smoke clouds, no joints, no pipes. "Didn't LIKE the weed" = he sniffs the bag, pulls a disgusted face, coughs once.
- **Never show buying or selling.** He already has the bag in frame 1.
- Weed always looks dumb and pathetic, never cool. He ends up losing it.
- The weed = a small clear plastic zip bag with a few dull, dry, greyish-green buds (code-built, realistic). No brand, no labels.

## LOOK
Bright daylight, CLAUDE.md look. Rim light on every character. Few extras.

## CHARACTERS (from `assets/` - real models only)
- **The idiot:** `assets/characters/mr_man_walking/` restyled - messy hair, wrinkled oversized hoodie, sweatpants, socks with slides. Goofy, offended face when complaining.
- **Two police officers:** `assets/characters/cool_man/` + another `mr_man_walking` copy, each in a generic dark-blue police uniform and cap (NO real police logos or text on the badges/patches - plain shapes only).
- Add every credit line from assets/ASSETS.md + the CMU mocap line to CREDITS.md.

## SETS / VEHICLES / PROPS
- His house: `assets/buildings/suburban_shabby_house/` (outside), `assets/buildings/living_room/` (inside: messy couch, snack wrappers).
- Police car: `assets/vehicles/police_car_modern/` (generic - remove/hide any real logos or text).
- Code-built props (must look real): the weed bag, his phone (screen shows only a generic dial pad with no numbers readable), handcuffs, snack wrappers.

## STORY BEATS (word-timed - see PLAN.txt)
- "He bought WEED." - "IDIOT" pops up with an arrow at him; he holds up the little bag proudly on his couch.
- "But he didn't LIKE the WEED. It was BAD WEED." - he sniffs the bag, disgusted face, coughs; close-up of the sad dry buds.
- "So he called nine-one-one to COMPLAIN about his WEED." - phone to his ear, angrily shaking the bag at the phone like he's showing it.
- "But the police don't like WEED." - two officers at the station desk look at each other, unimpressed, arms crossed.
- "So the POLICE came to the idiot's house to take away his WEED." - police car pulls up at his shabby house; he opens the door holding the bag out proudly ("see?"); an officer takes the bag.
- "So idiot says goodbye to WEED." - he waves a sad goodbye as the officer drops the bag into an evidence bag; he's handcuffed (gently, no struggle).
- CTA "IF YOU KNOW STORY OF IDIOT PUT IN COMMENT…" - the police car drives off with him in the back seat, sadly waving at the camera through the window; camera keeps rising until the last frame.

## CHECKS
CLAUDE.md section 8 frame-by-frame check. The bag and phone are gripped on every frame; he sits ON the couch; feet planted. Report fixes and render times. Commit after every stage.
