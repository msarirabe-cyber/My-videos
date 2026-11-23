# Ponzi Scheme (finance channel, minimal style, ~37.5 s) - instructions for Claude Code

**READ `UPDATES.md` AND `CLAUDE.md` IN THE REPO ROOT FIRST AND FOLLOW EVERY RULE.** Checkpoints (stills -> STOP, 6 s preview -> STOP, frame-by-frame check -> final), real models only (no boxy stand-ins), mocap for ALL body movement, hands, nothing floats / nothing clips, **CALM, CLEAR, FOCUSED camera (CLAUDE.md section 6 - not fast, not crazy)**, everything the voice says is SEEN as it is said, NO TEXT ON SCREEN EXCEPT SUBTITLES, no motion blur, no random colours, never repeat a camera move back-to-back.

`PLAN.txt` is the shot list (FOCUS + camera for every framing).

## AUDIO
- Voice: `ponzi_voice.mp3` (heavy Russian accent, robotic delivery, 1.2x, NO echo, 36.9 s). Time everything with Whisper (word-level); PLAN.txt times are estimates.
- Video length ~37.5 s (voice ends ~35.9 s; the last image keeps moving).
- **NO MUSIC** (the owner adds it). Export: full video (voice + SFX), voice-only WAV, SFX-only WAV.
- SFX: cash rustle, coins clinking, a cash-register "ka-ching", happy chatter, a door bell, an empty echoey room, a sad trombone-ish "wah" (sound effect, not music), jail door clang, running footsteps.

## LOOK
1920 Boston, bright warm daylight (one base look). Rim light on every character. Few extras, plain 1920s clothes. **No copies of real money:** banknotes are generic made-up 1920s-style notes (no real faces, no words, no numbers).

## CHARACTERS (real models only)
**Every man in this video is `assets/characters/cool_man/` (the guy with glasses). Do NOT use mr_man_walking, muscular_man or Catherine.** Each copy must look clearly different (hair colour/style, 1920s clothes, colours, hat), but all keep the glasses.
- **Ponzi:** cool_man - 1920s three-piece suit, straw boater hat, thin moustache, cane, big fake smile.
- **Investors:** cool_man copies in 1920s clothes (flat caps, suspenders, coats).
  - "OLD people" in the script = the FIRST investors, NOT elderly people. The first group wears **blue** coats/caps and the new group **brown**, so it's always clear who is who.
- **The young man who runs to mama:** another cool_man copy.
- **Hot girlfriend:** `assets/characters/dancer_girl/` restyled as a glamorous 1920s flapper (fringe dress, pearls, headband) - tasteful, not revealing.
- **Mama:** a second `dancer_girl` copy restyled clearly differently - older-looking 1920s mom (grey hair in a bun, apron, long dress), arms open.
- CREDITS.md: every model's credit line + "Modified: ..." + the CMU mocap line.

## SETS / PROPS
- Ponzi's office: `assets/buildings/building_interior_effect/` dressed as a 1920s office (wooden desk, money piles).
- Street: `assets/buildings/old_apartment_building/` as a 1920s Boston street.
- Girlfriend scene: Ponzi's office or the street with a fancy 1920s car if one is available (otherwise skip the car).
- Mama: `assets/buildings/living_room/` dressed 1920s.
- **Jail cell: needed - if not in the repo, STOP at stills and ask me to upload one** (Sketchfab search: "jail cell", "prison cell").
- Code-built props (must look real): stacks of generic banknotes, coins, a money bag, a wooden desk drawer, a small "money pile" that grows and shrinks.

## STORY BEATS (word-timed - see PLAN.txt)
- "Ponzi say: Give me money. I invest. I give you DOUBLE back." - Ponzi at his desk TALKS TO A SECOND PERSON (the first investor, blue coat, sitting across the desk): he leans in, mouth moving with the words, holds out his hand, then holds up one money stack, then two (DOUBLE) in front of the investor, who looks amazed.
- "People give Ponzi money." - blue investors line up and hand him money.
- "Ponzi not invest money. Ponzi buy hot girlfriend. Ponzi wait." - he stuffs the money into his desk drawer; walks arm-in-arm with the flapper girlfriend; sits back with feet on the desk, checking his pocket watch.
- "New people come. Give Ponzi MORE money." - brown investors arrive with more money; his pile grows.
- "Ponzi take NEW people money… give to OLD people." - he takes the brown group's money and hands it straight to the blue group.
- "Old people happy! Old people tell friends. MORE people come." - blue investors cheer, whisper to friends, and a bigger crowd forms outside.
- "But one day… new people no more coming." - the street outside is suddenly empty; Ponzi waits at the door.
- "No new money. No money for anybody." - the money pile shrinks to nothing; the drawer is empty; investors turn their pockets out.
- "Everybody lose money. Ponzi go to JAIL." - investors sad; Ponzi in the jail cell, holding the bars.
- "That is Ponzi scheme. If someone promise you easy money… RUN to mama." - a smiling stranger (cool_man copy) offers money to a young man (cool_man copy), who turns and runs home into his mama's open arms.
- "Subscribe if you want understand money in simple words." - Ponzi in his cell waves sadly; slow push-in until the last frame.

## CHECKS
CLAUDE.md section 8 frame-by-frame check. Money gripped in fingers on every frame; nothing floats; feet planted. Report fixes and render times. Commit after every stage.
