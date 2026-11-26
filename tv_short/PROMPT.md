# TV Not Plugged In (idiot video, Russian-accent style) - instructions for Claude Code

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE**, except the overrides below. Stills -> STOP for OK; then preview, frame check and final render as UPDATES.md says (send and keep going). Real models only (no boxy stand-ins), mocap for ALL body movement, hands grip what they hold (remote, hammer handle - fingers wrapped, thumb opposite), nothing floats / nothing clips, no motion blur, no random colours, no shaking, clean clothes, no gore.

`PLAN.txt` is the shot list - follow it exactly.

## OVERRIDES FOR THIS VIDEO (these override CLAUDE.md / UPDATES.md)
1. **HARD CUTS between shots** (the owner asked for cuts in these Russian-style idiot videos). Shot 1 is one continuous pull-back; every other shot starts with a hard cut on its first word. Inside each shot the camera still moves gently with a purpose (never still).
2. **NO subtitles** - I add the captions myself. No text at all except the opening "IDIOT" pop-up + arrow.
3. **Render only up to 10.6 s** (end of "...TV was not plugged in" + 0.6 s of the last shot still moving). I add the subscribe ending myself. Do not make the subscribe part.

## AUDIO
- Voice: `tv_voice.mp3` (heavy Russian accent, 13.56 s). Use only 0-10.6 s; time every shot with Whisper.
- **NO MUSIC.** Export: full video (voice + SFX), voice-only WAV, SFX-only WAV.
- SFX: remote clicks, palm slap on the TV, hammer whoosh, glass CRACK, electric sparks, smoke hiss, a small "oh" gasp.

## CHARACTER - ONLY COOL MAN
- **The idiot:** `assets/characters/cool_man/` (with his glasses) - plain t-shirt, sweatpants, socks. Goofy. No other people. Do NOT use mr_man_walking.
- CREDITS.md: Cool Man credit line + "Modified: ..." + Living Room credit + the CMU mocap line.

## SET / PROPS
- `assets/buildings/living_room/` - couch, TV stand, a big flat-screen TV (generic, no logo), wall outlet low on the wall behind/beside the TV stand. Evening: warm lamp light, rim light.
- TV power cable runs from the back of the TV down along the floor; its plug lies ON the floor about 20 cm from the empty wall outlet (clearly not plugged in). Make the cable a real curved cable, resting on the floor.
- Code-built props (must look real): TV remote, claw hammer (wood handle, steel head, real size ~33 cm).
- **Hammer held correctly** every frame he holds it: hands grip the lower half of the wooden handle (never the head), fingers fully wrapped, thumb over the fingers, no gaps and no fingers through the handle; the flat striking face points at the TV, the claw points back. Parent the hammer to the hand and run `mocap.fix_hands` + `mocap.check`. Show a close-up still of the grip at the stills checkpoint.
- **No shaking the remote** - he holds it steady.
- TV screen: black the whole time (it has no power!). After the hit: spiderweb crack centred where the hammer hit, a few small sparks from the crack, a thin wisp of smoke. No fire, nobody hurt.
