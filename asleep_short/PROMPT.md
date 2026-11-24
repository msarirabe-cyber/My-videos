# Asleep on the Job (idiot video, ~27.5 s) - instructions for Claude Code

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE** (stills -> STOP for OK; preview + frame check sent and you keep going; split the final render; ONE clear purpose per shot, never ending abruptly; NO CUTS - the camera moves from shot to shot; acting guide 10.12 - move only when the story needs it, calm idle otherwise, no shaking; clean clothes; hands grip what they hold; nothing floats or clips; NO TEXT except subtitles + the opening "IDIOT" pop-up; no motion blur).

`PLAN.txt` is the shot list - follow it exactly, one shot per line, each shot timed to its words with Whisper.

Real-life inspiration: many burglars have been found asleep in the houses they broke into. Not one specific case.

## AUDIO
- Voice: `asleep_voice.mp3` (snarky, 1.1x, no echo, 26.6 s; speech ends ~25.6 s). Video ~27.5 s.
- **NO MUSIC** (the owner adds it). Export: full video (voice + SFX), voice-only WAV, SFX-only WAV.
- SFX: window creak, soft footsteps, TV unplug + lift, zipper bag, a dreamy "aww" sigh, couch cushion squish, loud cartoonish snoring (from the nap onward), birds chirping at dawn, stairs creaking, family gasp, police car door, handcuff click, more snoring.

## LOOK
Night inside the house (blue moonlight through the windows + one warm lamp) for the break-in and nap; the light shifts to bright morning daylight when "In the morning" is said (allowed story-beat shift). Rim light on everyone.

## CHARACTERS (real models only)
- **The burglar:** `assets/characters/cool_man/` - black hoodie, black beanie, dark jeans, gloves, a duffel bag. Goofy.
- **Dad:** `cool_man` copy, clearly different (pajamas, different hair colour).
- **Mom:** `assets/characters/dancer_girl/` in pajamas and a robe.
- **Kid:** `assets/characters/teen_boy/` in pajamas.
- **Cop:** `cool_man` copy in a generic dark-blue police uniform and cap (no logos/text).
- **Do NOT use mr_man_walking.** CREDITS.md: every model's credit line + "Modified: ..." + the CMU mocap line.

## SETS / PROPS
- House: `assets/buildings/living_room/` (couch, TV stand, lamp, window, stairs if possible) + outside `assets/buildings/suburban_house/` for the police car shot.
- Police car: `assets/vehicles/police_car_modern/` (hide real logos/text).
- Code-built props (must look real): flat-screen TV, laptop, jewelry box, duffel bag, couch pillow, handcuffs. No real brands.
- Lying on the couch: use mocap (lying/sleeping clips) + `mocap.fix_floor`/a seat fit so he lies ON the couch - never sinking into it.
