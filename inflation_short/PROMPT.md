# The Greedy King's Coins (Inflation) - finance channel - instructions for Claude Code

**READ CLAUDE.md IN THE REPO ROOT FIRST AND FOLLOW EVERY RULE.** Workflow + checkpoints (stills -> STOP, 6 s preview -> STOP, frame-by-frame check -> final), real models only (no boxy stand-ins), mocap for ALL body movement (section 11), human body reference (section 10), hands (section 4), nothing floats / nothing clips (section 5), brisk always-focused camera (sections 6 + 13), everything the voice says is SEEN as it is said, NO TEXT ON SCREEN EXCEPT SUBTITLES, no motion blur, no random colours, never repeat a camera move back-to-back.

This file says WHAT happens. `PLAN.txt` is the shot list (FOCUS + camera for every framing).

## AUDIO
- Voice: `inflation_voice.mp3` (already sped up 1.2x with room echo, 41.7 s). Time every shot to the words with Whisper (word-level). The times in PLAN.txt are estimates - Whisper wins.
- Video length: about 43 s (voice ends ~40.8 s, last image keeps moving to the end).
- **NO MUSIC** - the owner adds it. Export: (1) full video with voice + SFX, (2) voice-only WAV, (3) SFX-only WAV.
- SFX for every action: coins clinking/pouring, bread crust crackle, crowd cheer, metal melting/hiss, coin press stamp, bakery bell, printing press rumble and paper flutter, mattress creak.
- Captions: CLAUDE.md section 7 (white bold, black outline, 2-3 words, word-timed).

## LOOK
Bright medieval daylight for the kingdom (scenes A-E), one warm golden base look. The modern part (F-H) is daylight too: a bright modern room. Rim light behind every character. Realistic 3D game graphics, normal proportions.

## CHARACTERS - ONLY THESE (from `assets/`)
- **The greedy king:** `assets/characters/mr_man_walking/` - fat-ish build if possible (scale the belly area only through clothing, never stretch bones), rich red-and-gold robe, gold crown, rings, a smug greedy face.
- **The baker:** `assets/characters/cool_man/` restyled - white baker's apron over a plain brown tunic, flour on his sleeves, baker's cap. Smart, unimpressed.
- **Townspeople (3-4, spread out):** more Mr Man Walking copies in plain medieval tunics (each clearly different) + `assets/characters/dancer_girl/` re-clothed as a medieval townswoman (long plain dress, head scarf).
- **Modern man (scene G-H):** a Mr Man Walking copy in modern casual clothes (jeans, t-shirt).
- No people built in code. Add every model's credit line to CREDITS.md (from assets/ASSETS.md) + the CMU mocap line.

## SETS (from `assets/` first)
- Throne room: `assets/buildings/throne_room/` (king, treasury, coin making).
- Castle exterior + town square: `assets/buildings/bellver_castle/` with the square below it.
- Bakery: needs a medieval bakery / market stall model - **if it isn't in the repo, STOP at stills and ask me to upload it** (Sketchfab search: "medieval bakery", "medieval market stall").
- Modern room with a bed (mattress scene): `assets/buildings/modern_apartment_interior/`.
- Investing payoff: `assets/buildings/suburban_house/`.
- Sky/ground textures: Poly Haven (CC0).

## PROPS (code-built allowed, must look REAL - curved, bevelled, real materials, real size)
Gold coins (stamped with a generic crown/face design - NOT any real currency), coin piles and sacks, a wooden coin press and coin moulds, a crucible of molten gold with grey cheap metal being poured in, loaves of bread with a real crust texture, a medieval wooden bread counter, a modern printing press printing **generic made-up banknotes** (no real currency, no real faces, no words/numbers on them), a mattress with money stuffed under it, small gold bars. Show every built prop at the stills checkpoint.

## STORY BEATS (word-timed - see PLAN.txt for every framing)
- **A** "The greedy king paid EVERYONE in gold COINS." - the king on his throne tosses handfuls of gold coins to a line of townspeople who catch them (fingers closing round the coins).
- **B** "And ONE gold coin could buy a piece of bread." - a single coin slides across the baker's counter; the baker hands over ONE loaf.
- **C** "But the KING wanted MORE money. So he made MORE coins, with the SAME amount of gold, mixing in cheaper metal as well." - the king eyes his single gold pile greedily; at the furnace a servant pours molten gold and a ladle of grey cheap metal into the same crucible; the coin press stamps out coin after coin.
- **D** "NOW there were TWICE as many coins. So everyone felt rich!" - the king's pile visibly DOUBLES (one pile becomes two equal piles); townspeople in the square hold up double handfuls of coins, cheering.
- **E** "But the BAKER wasn't stupid. More coins were getting the same bread. NOW a loaf cost TWO coins. So nobody got RICHER. The money just became less valuable." - the baker squints at a coin, bites it, unimpressed; a crowd pushes coins at the same small stack of bread; the baker now slides back one coin and holds up the loaf until TWO coins are on the counter; the townswoman's double handful buys the same one loaf - her smile drops; a coin in close-up dulls from shiny gold to dull grey.
- **F** "That's inflation. Prices don't really go up... your money goes DOWN." - the bread stays still at the same height while a stack of coins next to it SINKS lower and lower (show "down" with the coins, not the bread).
- **G** "And today, instead of governments MIXING metal... they PRINT." - the crucible pour dissolves into a modern printing press spitting out generic banknotes, sheets flying.
- **H** "So if your money is sitting under your mattress... it's slowly melting." - modern man lifts a mattress: money stuffed underneath; the stack of notes slowly melts/shrinks like ice. "And this is why you should invest, to make sure your money is backed up with actual value." - he takes the money out; it turns into real things: small gold bars, then a house (`suburban_house`) - solid things that keep value.
- **I** "Subscribe if you want to understand money in simple words." - back in the kingdom: the baker, holding ONE loaf, tosses a single shiny gold coin up and catches it, smiling to camera; the camera keeps pushing in slowly until the last frame.

## CHECKS
CLAUDE.md section 8 frame-by-frame check before the final. Coins in hands are gripped on every frame; coins lie ON surfaces (counter, piles) - nothing floats except coins being thrown. Report fixes and render times. Commit after every stage.
