# POV: The Whole World Has 30 IQ (long-form) - instructions for Claude Code

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE**, except the overrides below. This video is made scene by scene; each scene has its own SCENEn_PLAN.txt and voice file. Scenes so far: **SCENE2_PLAN.txt** with `scene2_alarm_voice.mp3`; **SCENE2B_PLAN.txt** with `scene2b_iq_voice.mp3` (goes between scene 2 and 3); **SCENE3_4_PLAN.txt** with `scene3_4_voice.mp3`; **SCENE5_PLAN.txt** with `scene5_hospital_voice.mp3`; **SCENE6_PLAN.txt** (10 AM toenail strike) with `scene6_toenail_voice.mp3`; **SCENE7_PLAN.txt** (11 AM trend) with `scene7_trend_voice.mp3`; **SCENE8_PLAN.txt** (12 PM richest man) with `scene8_richest_voice.mp3`; **SCENE9_PLAN.txt** (subscribe line, after scene 8; the 1 PM president scene is SKIPPED) with `scene9_subscribe_voice.mp3`; **SCENE10_PLAN.txt** (2 PM money) with `scene10_money_voice.mp3`; **SCENE11_PLAN.txt** (3 PM language) with `scene11_language_voice.mp3`; **SCENE12_PLAN.txt** (4 PM animals) with `scene12_animals_voice.mp3`; **SCENE13_PLAN.txt** (6 PM lights go out) with `scene13_lights_voice.mp3`; **SCENE14_PLAN.txt** (night) with `scene14_night_voice.mp3`; **SCENE15_PLAN.txt** (next morning, THE END) with `scene15_morning_voice.mp3`.
Stills -> STOP for OK, then preview, frame check and final as UPDATES.md says. Mocap for ALL body movement, hands grip what they hold, nothing floats / nothing clips, scans on every frame + QA_REPORT.md + independent review.

## OVERRIDES FOR THIS VIDEO
1. **Long-form: 16:9, 1920x1080** (render 960x540 or 1280x720 fast, then upscale). Not vertical.
2. **PS1 / PSX look** for EVERYTHING: the PSX characters as they are, and a "PS1 look pass" on every set: textures shrunk to low resolution with nearest-neighbour (no smoothing), fewer polygons where it shows, low internal render resolution scaled up with nearest-neighbour, slight colour banding/dither, subtle PS1 vertex wobble. Sets and characters must match. Show a test frame of each set with the PS1 pass at the stills checkpoint, side by side with the raw set.
3. **NO text on screen and NO subtitles** (the owner adds them). No IDIOT pop-up. **One exception (owner): the TV screen graph in scene 2B shot 2** ("WORLD IQ", 100/50/0, 6 AM/NOW, red 30) - copy iq30_video/reference/ps1_tv_iq_graph.png.
4. The toilet gag: the inside of the bowl IS shown (owner) - a cartoonish low-poly brown blob, PS1 style, comedic, not realistic.
5. **HARD CUTS between shots** (owner) instead of one continuous camera. Inside each shot: gentle, purposeful camera movement, not too fast, never still. Never repeat the same move in two shots in a row.

## CHARACTERS (assets/characters/psx/)
- "You" (main guy): `psx_walk_cycle_man`. Roommate: `psx_male_02`. Unpack sources; ignore built-in walk animations (mocap only).
- Faces: texture-swap expressions per `assets/characters/psx/FACE_TASK.md`. If the owner's Gemini faces (gemini_faces/README.md) have arrived, fit those; otherwise paint them per FACE_TASK. Show the expression sheets at the stills checkpoint.

## SETS
- Bedroom (+ window): `assets/buildings/modern_apartment_interior/`.
- Bathroom (sink + toilet): `assets/buildings/bathroom_interior/`.
- Street below the window: `assets/buildings/old_apartment_building/`.
- Small props built in code, realistic shapes but PS1-textured: twin-bell alarm clock, toothbrush, empty toothpaste spot on the shelf.

## SCENES 3-4 (commute + crime wave) - extra characters, sets, props
- Extras: recolored/re-clothed copies of the PSX characters in `assets/characters/psx/` (psx_man, psx_high_school, psx_rigged_low_poly, psx_male_02 with new clothes): drivers, 2 highway walkers, 3 businessmen in suits, masked car thief, bank thief, attacker, 2 medics in uniforms. Each clearly different. Not psx_ronald (photo face) or the schoolgirl.
- Vehicles: `assets/vehicles/lowpoly_cars/` (3 cars - recolor copies for traffic and crashes; his car is one of them), `assets/vehicles/ps1_bus/`, `assets/vehicles/white_van_ps1/` (also the AMBULANCE: add a red stripe and roof light bar, no text). Blank all badges, plates and the bus destination sign.
- **NO BARE ROADS (owner): every road shot - street AND highway - has buildings lining BOTH sides**, from `assets/buildings/elbolillo_buildings/Buildings.usdz` (vary and repeat them, rotate/recolor copies so the rows don't look copy-pasted; blank any sign text). The road is never shown alone with empty space beside it.
- Sets: street = `assets/buildings/low_road/` lined with the Buildings set (plus `old_apartment_building` where he starts); highway = `assets/buildings/modular_bridge/`; bank = `assets/buildings/low_poly_bank/` (blank its sign); empty lot with tall grass for the scarecrow.
- Scarecrow: `assets/props/scarecrow/`.
- Props built in code (realistic shapes, PS1-textured): white one-way arrows painted on the road, blank red octagon stop sign on a pole, wristwatches, ski mask, bulging sack + toilet rolls, kitchen knife, stretcher, crash bits (dented panels, a dropped bumper, steam puffs).
- Crashes (owner): a bit aggressive - hard impacts, spins, a flipped car, shattered glass, smoke - but every driver is shown unhurt. Car bodies dent/crumple at the impact point (shape keys or a deform), pieces never pass through each other.
- No gore: the knife never touches anyone on screen; only the scarecrow, clean, with straw.

## SCENE 2B extras
- Built in code (PS1-textured, realistic shapes): the TV's animated graph screen (render the graph frames as an image sequence and put them on the TV screen as an emission texture with scanlines), garden hose, traffic cone, lamp post. City street lined with the Buildings set.

## SCENE 5 (hospital)
- Characters: recolored PSX copies - surgeon (green scrubs, cap, mask), nurse (blue scrubs), doctor (white coat), patient on the table, ward patient in a hospital gown. Each clearly different.
- Sets (owner OK): hospital interior = `assets/buildings/kidman_room/` for BOTH the operating room and the ward - dress it with `assets/props/hospital_bed/` (ward beds; a bed with a sheet as the operating table), a surgery lamp, a heart monitor, white curtains; blank all sign text. Hospital exterior = `assets/buildings/low_poly_hospital/` on a street lined with the Buildings set.
- Props built in code (realistic, PS1-textured): fork, banana, surgical cap + mask, white sheet, leg cast, ice pack, crutches, lollipop.
- No gore: no cutting, no blood; the fork and banana never touch the patient.

## SCENES 6-8 (toenail strike, trend, richest man)
- OWNER, STILLS CHECKPOINT MUST SHOW: (1) a clear human TOENAIL close-up - bare foot with a big, obvious toenail, and a curved toenail CLIPPING held between fingers; (2) an EXAMPLE of how TOE FUNGUS looks: a bare toe with a thick, yellow-brown, crumbly toenail and green frilly leafy growth coming out of it, plus a chunk of it on a fork; (3) the TOE-FUNGUS SALAD bowl (green frilly toenail chunks). Build these as detailed props in code (curved bevelled nail plates with ridges, thickened crumbly edges, leafy green frills, real-looking translucent materials, correct real-world size) - not boxes or blobs. Whenever the voice says toenail or toe fungus it must be big and unmistakable on screen. Clean cartoon style, nothing gross or bloody.
- THE RICHEST MAN (scene 8): owner upload `millionaire.zip` is only a HEAD model. Put it on a PS1 suit body (psx_male_02 or another allowed PSX body) with suit and sunglasses; align the neck to the collar with no gap and nothing going through. Check the license (CC BY / CC0 only, else STOP and tell the owner); if the head is a scan or likeness of a real person, STOP and tell the owner instead of using it. Show him in the stills.
- Extras (recolored/re-clothed PSX copies, each clearly different): protesters (5, one leader), passerby with shopping bags, man at the desk, waiter, 3 diners, muscular gym influencer, reporters/crowd, market vendor, people in the salon line, launch-pad workers, the floating guy.
- Sets: street lined with the Buildings set (`assets/buildings/elbolillo_buildings/`) for protest + salon queue + launch scene; restaurant = `assets/buildings/restaurant_interior/`; gym = `assets/props/gym_equipment/` in a plain room; stage = `assets/props/podium/` (build a simple stage platform + microphone); nail salon = `assets/buildings/beauty_salon/` (blank signs/portraits); launch pad = `assets/props/rocket_toy/` scaled up on a built launch tower.
- Props built in code (realistic, PS1-textured): blank cardboard signs, giant inflatable foot on a pole, bowl of toenail clippings, head of lettuce, phones (blank screens, no logos), tripod, spoon/fork, microphone, gold coins + stall, red planet in the dream bubble, hearts/thumbs-up icons (shapes only, no text), shoes.
- No text anywhere: no letters or numbers on signs, phones, menus or the salon.

## SCENE 9 (subscribe line)
- "You" = psx_walk_cycle_man; 4 extras = recolored PSX copies (traffic-cone-hat man, sky-stare guy, trash-can searcher, hat-lifter / sitter).
- Built in code (detailed, real materials): the big red push-button on a short pedestal (chrome ring, glossy red dome, knee height), a trash can, traffic cone. NOT a YouTube logo or lookalike; no text anywhere.

## SCENES 10-11 (money, language)
- Scene 10 set (owner OK): the grocery store = `assets/buildings/convenience_store/` (unzip source/cute_convenience_store_interior.zip). Add 2 checkout counters with registers if it has only one. BLANK all text on the packaging/sign textures (YUM BAR, Snack, hotdog, NEW EAT FOOD, chicken, shrimp, HOT, warning signs...) by repainting those areas plain - no text anywhere. Props built in code (detailed, real materials): cash registers with BLANK screens, conveyor belt, gum pack, toilet rolls, leaves, generic plain colored play-money bills (no numbers, no faces, no Monopoly branding, no copy of real money).
- Scene 11 set: street lined with the Buildings set + a sidewalk cafe (tables, chairs, tray) built from detailed props or assets; mouths must lip-move to the voice; no subtitles of the nonsense phrase.
- Extras: recolored PSX copies, each clearly different (shoppers, 2 cashiers, 5-person nodding circle, cafe pairs, a waiter, the hugging strangers).

## SCENES 12-15 (animals, lights out, night, next morning) - extra needs
- Animals: German shepherd (`assets/animals/` - NO skeleton, rig it in Blender), cow, horse (in assets/). NOW IN assets/ (CC BY): `animals/low_poly_raccoon_run` (only a run clip - animate other poses from real raccoon reference), `animals/low_poly_crow` (check rig; if static animate flap/hop). Still no dog skeleton: rig the German shepherd.
- Sets now in assets/ (CC BY): `buildings/power_plant`, `buildings/water_treatment_plant`, `buildings/air_traffic_tower`. If one has no usable interior for the shot, build the shot from its exterior/windows and show it at the stills; if it can't work, STOP and say so. Sunset/dusk sky: Poly Haven CC0 HDRI.
- Scene 13: lights going out is animated emission (street lamps, windows) switching off in a wave; the whole look goes golden -> dusk -> dark.
- Scene 14: the NIGHT look (blue moonlight + warm glow-stick/candle light, rim light behind characters); low-poly PS1 Earth with no lights for the dive-in; toe-fungus salad bowls = the stills prop. Do NOT subtitle the nonsense phrase.
- Scene 15: dawn at the start, then daylight; reuse the scene 2 bathroom + cartoon brown paste blob and "You" (psx_walk_cycle_man); the cone-hat man from scenes 8/9/11.
- Extras: recolored PSX copies, each clearly different.

## AUDIO
Voice loudest. SFX: alarm ringing, window whoosh, clock landing clatter, roommate mumbling, sink water, toilet lid, brushing, happy "mmm". Light playful music bed.
Scenes 12-15 SFX: dog whine/panting, remote gnawing, crow caws and flaps, trash-can lid, fridge door, power-down hum with a falling pitch and lights clicking off, crowd gasp, night crickets, quiet crowd murmur, shooting-star whoosh, morning birds, alarm, toothbrush scrubbing.
Scenes 10-11 SFX: supermarket ambience, register beeps and drawer, bills flapping, leaves rustling, toilet-roll thud; crowd murmur, happy nonsense chatter, high-five clap, a hug rustle.
Scene 9 SFX: street ambience, quick temple-tap, a soft button "glow" shimmer on "Hit subscribe", trash-can clatter, hat-lift boing.
Scenes 6-8 SFX: crowd chanting (nonsense syllables), crunchy chewing, camera shutter and flashes, phone pings and whoosh for hearts, gym grunt, microphone feedback squeal, coin clinking and a roof burst, rocket creak, balloon inflate and rising whoosh, crowd cheer.
Scene 5 SFX: hospital beeps, heart monitor, squeaky shoes, cast wrapping, crutch thuds, lollipop crinkle, automatic doors.
Scene 2B SFX: whoosh out the window, city ambience, TV static hum + a falling "wah-wah" beep as the graph crashes, door-frame bonk, front door opening.
Scenes 3-4 SFX: engine and traffic, honks as cars stream past, hard metal smashes, glass shattering, tire screeches, a car spinning out, the bumper skidding, steam hiss, footsteps, car hazard beeps, bank door burst, toilet roll bouncing, quick whoosh on the lunge (cut before contact), stretcher wheels, ambulance doors, bird flutter.

Commit after every stage. Use the cheapest model that can do the job.
