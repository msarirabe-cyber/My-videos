# Microwave Phone (idiot video, Russian-accent style) - instructions for Claude Code

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE**, except the overrides below. Stills -> STOP for OK; then preview, frame check and final render as UPDATES.md says (send and keep going). Real models only (no boxy stand-ins), mocap for ALL body movement, hands grip what they hold, nothing floats / nothing clips, no motion blur, no random colours, no shaking, clean clothes.

`PLAN.txt` is the shot list - follow it exactly. `shots_example.mp4` is a rough cartoon mock-up of the shots (timing is approximate - use PLAN.txt times).

## OVERRIDES FOR THIS VIDEO (these override CLAUDE.md / UPDATES.md)
1. **HARD CUTS between shots** (the owner asked for cuts in this video). Shot 1 is one continuous pull-back; every other shot starts with a hard cut on its first word. Inside each shot the camera still moves gently with a purpose (never still).
2. **Text on the computer screen is allowed** in shot 2: the reel shows the words "MICROWAVE CHARGE YOUR BIGASS PHONE" (white bold text with black outline, like a social-media reel). No other text except the opening "IDIOT" pop-up. **NO subtitles** - I add the captions myself.
3. **Render only up to 10.6 s** (end of "Now idiot have no phone") **+ 0.6 s extra** of shot 6 still moving (total 11.2 s). I add the subscribe ending myself. Do not make the subscribe part.

## AUDIO
- Voice: `microwave_voice.mp3` (heavy Russian accent, 13.95 s). Use only 0-10.6 s of it in your render; time every shot with Whisper.
- **NO MUSIC.** Export: full video (voice + SFX), voice-only WAV, SFX-only WAV.
- SFX: keyboard/mouse click, reel sound, microwave door open/close, beep beep, microwave hum, electric sparks crackle, BOOM, smoke hiss, cough.

## CHARACTER - ONLY COOL MAN
- **The idiot:** `assets/characters/cool_man/` (with his glasses) - plain grey t-shirt and dark sweatpants, house slippers. Goofy.
- No other people. Do NOT use mr_man_walking.
- CREDITS.md: Cool Man credit line + "Modified: ..." + Modern apartment interior credit + the CMU mocap line.

## SET / PROPS
- `assets/buildings/modern_apartment_interior/` - his desk with a computer (living area) and the kitchen. Evening: warm ceiling lights + the blue glow of the computer screen on his face. Rim light.
- Microwave: use the one in the apartment model if it has one; otherwise build a realistic one in code (stainless/black, glass window, turntable glass plate, keypad with a start button, light inside when running). Real size (~50 x 30 x 40 cm), on the kitchen counter.
- Phone: a big modern smartphone, no logos. After the boom: black, scorched, slightly melted, smoking.
- Computer: monitor + keyboard + mouse on the desk if the apartment has none (no logos).
- Reel on screen: generic vertical video player (no app logo, no real brand) showing a cartoon phone in a microwave with a full green battery, plus the text above.
- Boom: blue sparks + a bright pop + grey smoke puff inside the microwave, a 3-frame white flash. No fire on the man, nobody hurt.
