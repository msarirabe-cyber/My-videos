# Stuck in the Vent (idiot video, ~35.5 s) - instructions for Claude Code

**READ CLAUDE.md IN THE REPO ROOT FIRST AND FOLLOW EVERY RULE.** Workflow + checkpoints (stills -> STOP, 6 s preview -> STOP, frame-by-frame check -> final), real models only (no boxy stand-ins), mocap for ALL body movement (section 11), human body reference (section 10), hands (section 4), nothing floats / nothing clips (section 5), brisk always-focused camera (sections 6 + 13), everything the voice says is SEEN as it is said, NO TEXT ON SCREEN EXCEPT SUBTITLES + the opening "IDIOT" pop-up, no motion blur, no random colours, never repeat a camera move back-to-back, no gore (nobody gets hurt).

`PLAN.txt` is the shot list (FOCUS + camera for every framing).

## AUDIO
- Voice: `vent_voice.mp3` (old "grandpa" voice, robotic delivery, 1.2x + room echo, 34.4 s). Time everything with Whisper (word-level); PLAN.txt times are estimates.
- Video length ~35.5 s (voice ends ~33.6 s; last image keeps moving).
- **NO MUSIC** (the owner adds it). Export: full video (voice + SFX), voice-only WAV, SFX-only WAV.
- SFX: ladder/roof footsteps, vent grate unscrewing, metal duct thumps and creaks as he crawls, a stuck "squeak", muffled yelling through metal, a rooster/morning birds, store bell, fire truck siren (short), power saw on sheet metal, police radio, handcuff click.

## LOOK
Night for the break-in (blue moonlight + warm streetlights), then bright morning daylight for the rescue (CLAUDE.md allows the night -> dawn shift for a story beat). Rim light on every character.

## CHARACTERS (from `assets/` - real models only)
- **The idiot:** `assets/characters/mr_man_walking/` restyled - black hoodie, black beanie, dark jeans, sneakers, a small backpack. A bit chubby through clothing only (never stretch bones) so getting stuck makes sense.
- **Store workers (2):** `assets/characters/cool_man/` + `assets/characters/dancer_girl/`, re-clothed in a plain store uniform (same colour polo + apron, no logos/text).
- **Firefighters (2):** `mr_man_walking` copies in firefighter gear (helmet, tan/black turnout coat with reflective stripes, no text).
- **Police officer:** another copy in a generic dark-blue uniform (no logos/text).
- Credits for every model from assets/ASSETS.md + the CMU mocap line in CREDITS.md.

## SETS / VEHICLES / PROPS
- The store: `assets/buildings/building_interior_effect/` (storefront outside + inside; no readable shop name - blank sign).
- Fire truck: `assets/vehicles/fire_truck/`. Police car: `assets/vehicles/police_car_modern/` (hide real logos/text).
- Code-built props (must look real): rooftop AC unit with a vent grate and screws, a long sheet-metal air duct with riveted seams running above the store's ceiling tiles, ceiling tiles, a ladder, a firefighter's power saw, handcuffs, a screwdriver.
- **Duct cutaway (X-ray) shots:** show the idiot inside the duct from the side with the duct's wall see-through (like an X-ray cutaway, CLAUDE.md 13.3 move 9) so the viewer sees exactly where he is. He must fit the duct realistically - squeezed, shoulders touching the walls, never passing through the metal.

## STORY BEATS (word-timed - see PLAN.txt)
- "Idiot want to ROB store." - "IDIOT" pops up with an arrow at him; he rubs his hands in front of the dark store at night.
- "So idiot, who not subscribed to my channel, climb on ROOF at night." - he climbs a ladder onto the roof (mocap climb, hands gripping rungs).
- "Idiot crawl in VENT." - he unscrews the grate and squeezes in head first, legs kicking.
- "Idiot crawl. And crawl. And idiot get STUCK." - X-ray cutaway: he crawls along the duct, then the duct narrows and he jams; his face squished.
- "Idiot can't go FORWARD. Idiot can't go BACK." - he pushes forward: nothing. Pushes back: nothing. His feet kick.
- "Idiot stuck in vent ALL NIGHT." - time passes: moon moves across the sky over the roof, then the sky turns to morning; he sighs inside the duct.
- "Morning come. Workers hear idiot yell from CEILING." - store opens, bell rings; two workers freeze and look up at the ceiling tiles as muffled "HELP" comes from above.
- "Firemen cut idiot out." - fire truck outside; firefighters on a ladder inside cut the duct open with a saw (sparks, clean, no injury); they pull him out by the arms, dusty and embarrassed.
- "And police say hello to idiot." - the police officer waves hello at him, smiling.
- "Police arrest idiot. Bye bye idiot." - handcuffs click; he's walked to the police car; the workers wave bye bye.
- CTA "If you know story about idiot… But you need subscribe first." - police car drives off, him sadly waving from the back window; camera rises over the store roof to the open vent, still moving until the last frame.

## CHECKS
CLAUDE.md section 8 frame-by-frame check. Hands grip the ladder, grate, screwdriver; he never clips through the duct walls; feet planted on the roof and floor. Report fixes and render times. Commit after every stage.
