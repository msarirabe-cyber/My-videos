# The Better Selfie (idiot video, ~26 s) - instructions for Claude Code

**READ CLAUDE.md IN THE REPO ROOT FIRST AND FOLLOW EVERY RULE.** Workflow + checkpoints (stills -> STOP, 6 s preview -> STOP, frame-by-frame check -> final), real models only (no boxy stand-ins), mocap for ALL body movement (section 11), human body reference (section 10), hands (section 4), nothing floats / nothing clips (section 5), brisk always-focused camera (sections 6 + 13), everything the voice says is SEEN as it is said, NO TEXT ON SCREEN EXCEPT SUBTITLES + the opening "IDIOT" pop-up, no motion blur, no random colours, never repeat a camera move back-to-back.

`PLAN.txt` is the shot list (FOCUS + camera for every framing).

True story: Donald "Chris" Pugh, Lima, Ohio, January 2016 - wanted on a warrant, he saw his mugshot on the police Facebook page, called it ugly, and sent them a selfie to use instead. The police thanked him, posted it, and arrested him.

## AUDIO
- Voice: `selfie_voice.mp3` (an old "grandpa" voice, 1.2x + room echo, 24.9 s). Time everything with Whisper (word-level); PLAN.txt times are estimates.
- Video length ~26 s (voice ends ~23.9 s; last image keeps moving).
- **NO MUSIC** (the owner adds it). Export: full video (voice + SFX), voice-only WAV, SFX-only WAV.
- SFX: phone scroll clicks, an offended gasp, camera shutter for the selfie, "whoosh" of the message sending, notification ping at the station, keyboard taps, police siren (short), car doors, handcuff click.

## LOOK
Bright daylight, CLAUDE.md look. Rim light on every character. Few extras.

## CHARACTERS (from `assets/` - real models only)
- **Donald (the idiot):** `assets/characters/mr_man_walking/` restyled - 30s, short hair, a little goatee, plain t-shirt and jeans. Vain: checks his hair, poses.
- **Police officer(s):** `assets/characters/cool_man/` in a generic dark-blue police uniform (no real logos or text on patches/badges - plain shapes), + one more `mr_man_walking` copy as a second officer for the arrest.
- Credits for every model from assets/ASSETS.md + the CMU mocap line in CREDITS.md.

## SETS / VEHICLES / PROPS
- Donald's place: `assets/buildings/living_room/` (inside) and `assets/buildings/suburban_house/` (outside, for the arrest).
- Police station office: `assets/buildings/building_interior_effect/` dressed as a small police office (desks, computer).
- Police car: `assets/vehicles/police_car_modern/` (hide any real logos/text).
- Code-built props (must look real): Donald's phone; the officer's computer monitor.
- **Screens - NO TEXT, NO REAL LOGOS:** the "police Facebook page" is a generic look-alike social feed (blue top bar with no logo and no words, grey post boxes, round profile picture with a plain badge shape). The WANTED photo = an ugly mugshot of Donald (squinting, mouth open, bad hair) in front of a height-chart wall (lines only, no numbers), framed with a red border - no words. The selfie = Donald smiling handsomely, good lighting, a nice background.

## STORY BEATS (word-timed - see PLAN.txt)
- "Police wanted idiot, so idiot help police find idiot." - "IDIOT" pops up with an arrow at Donald; the ugly mugshot on the station screen, then Donald himself proudly holding up his phone.
- "In twenty sixteen, idiot named Donald, not subscribed to my channel, saw WANTED photo of idiot Donald on police Facebook page." - Donald on his couch scrolling; a subscribe-style red button on his screen that he scrolls right past (no text on it - just a plain red rounded button); then he stops on his own ugly WANTED photo on the generic social feed.
- "Idiot not happy. Photo was UGLY." - his offended face; close-up of the ugly mugshot.
- "So idiot send police better photo of idiot." - he fixes his hair, poses, takes a selfie (shutter); thumb taps send; the message flies off.
- "Police say thank you…" - at the station the officer's monitor pings; the officer smiles, gives a thumbs-up to the screen.
- "and arrest idiot." - police car at Donald's house; he opens the door smiling, phone in hand; officers handcuff him (calm, no struggle).
- CTA "If you know story about idiot…" - Donald in the back of the police car, still checking his hair in the window reflection; camera rises and keeps moving until the last frame.

## CHECKS
CLAUDE.md section 8 frame-by-frame check. The phone is gripped on every frame; he sits ON the couch; feet planted. Report fixes and render times. Commit after every stage.
