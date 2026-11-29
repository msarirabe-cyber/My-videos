# Wrong Car - "idiot" video (true story, Sudbury, Ontario, Canada, ~May 2020)
Police were watching a man try car doors at night; they parked unmarked cruisers nearby. He tried to get into one with an officer sitting inside and was arrested. (The narrator says the cop was "off duty" - just follow the voice: a calm officer sitting in a plain grey car.)

Voice: copcar_voice.mp3 (15.6 s, English narrator - NOT Russian). Render 0-16.6 s. Plan: PLAN.txt (Whisper-timed).

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE** - especially REAL-LIFE STAGING, HOW TO MAKE HANDS ACTUALLY HOLD THINGS, zero intersections, normal faces. Stills -> STOP for OK (show close-up stills of the door-handle grip, the officer sitting in the seat, and the cuffs on the wrists from 3 angles); preview + frame check sent and keep going.

## Style
- Reference style (style/REFERENCE_STYLE.md 7-9): one continuous camera, eased glides, no hard cuts, no motion blur. compare_reference.py must pass (full + first 4 s).
- NO subtitles, NO music (the owner's chat adds captions + the ending). Sound effects: footsteps on asphalt, locked door-handle clack, crickets, distant dog, door click + creak, interior light click, a surprised gasp, car door, handcuff click.
- "IDIOT" pop-up with a red arrow at him in the first ~1.2 s. No other text.
- Night: blue moonlight + warm streetlights, rim light on both characters.

## Characters (made-up people - nothing should look like the real man)
**Owner 2026-11-29 (overrides the earlier choice):** both are MakeHuman/MPFB2 characters with full face rigs, smooth realistic look -
`assets/characters/mh_cast` (idiot.blend / officer.blend). Use their expressions with smooth 0.15-0.4 s blends.
- THE IDIOT: `mh_cast/idiot.blend` - styled like Cool Man (black side-swept hair, round dark glasses), dark jacket + dark jeans.
- THE OFFICER: `mh_cast/officer.blend` - adult (~40), short hair, light stubble, navy police uniform, generic badge (no text), belt with holster and cuff case. NOT The Fool. Never Mr Man Walking.
- Nobody else on the street.

## Sets / vehicles
- STREET: assets/buildings/suburban_house + suburban_shabby_house along a street with sidewalk, streetlights, 2-3 parked cars.
- THE GREY CAR: assets/vehicles/police_car_modern repainted plain GREY - remove the light bar, all stickers/text/logos (it's an unmarked car). Working driver door that opens on its hinge, interior light, dark-tinted windows.
- Other parked cars: the civilian sedan from assets/vehicles/police_cruiser_70s (recoloured), no logos.

## Hands & bodies (see UPDATES.md)
- Door handle: fingers wrapped around the handle, thumb on top, pulling.
- Officer sitting: butt and thighs ON the seat, back on the backrest, feet on the floor pedals area, hands on his thighs - nothing through the seat, steering wheel or door.
- Cuffing: officer behind him, one hand holding the idiot's wrists, the other closing the cuffs AROUND both wrists.
