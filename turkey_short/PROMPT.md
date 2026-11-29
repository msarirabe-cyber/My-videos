# Frozen Turkey - "idiot" video (based on a real fire: Minerva, Ohio, Thanksgiving 2024 - a turkey fryer caught fire in a home's garage; nobody hurt. "Frozen turkey" is the narrator's explanation.)
Voice: turkey_voice.mp3 (19.3 s, English - NOT Russian). Render 0-20.3 s. Plan: PLAN.txt.

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE** - especially 2026-11-29 STOP REPEATING THE SAME MISTAKES (ACTIONS.md first, mocap only, independent review), MANDATORY SCANS + QA_REPORT.md, HOW TO MAKE HANDS ACTUALLY HOLD THINGS, REAL-LIFE STAGING. Don't stop for OKs; send the final with QA_REPORT.md.

## Style
- Bright daytime suburban look, warm orange fire light on faces in the fire shots. NO text, NO IDIOT pop-up, NO subtitles, NO music (the owner's chat adds captions + the ending).
- Sound effects: oil sizzle, propane burner hiss, violent bubbling, big fire WHOOSH, crackling flames, smoke alarm beeping, footsteps running.
- Fire and smoke must look real (Blender fire/smoke simulation), never cartoon blobs. No injuries.

## Characters
- Use the new cast in assets/characters/cast/ if it is ready (lead_man = the idiot; woman, kid, old_woman = the family). If it is not ready yet: idiot = Cool Man (assets/characters/cool_man); family = Dancer girl (wife), Young Boy (3d-character-young-boy.zip, kid), and a re-clothed Dancer girl copy aged with grey hair (grandma). Never The Fool, never Mr Man Walking.
- Idiot: t-shirt + jeans + apron. Family: holiday clothes.

## Set / props
- House + garage: assets/buildings/suburban_house (its garage, door open).
- Built in code, must look real (bevelled, real materials, correct size): turkey fryer pot (~30 L steel pot), propane burner + tank, raw turkey (~6 kg) with frost, fryer lifting rod/hook, oil, garage contents (shelves, tools), smoke alarm.

## Hands
- Carrying the turkey: both hands under/around it, fingers wrapped, touching every frame.
- Lifting rod: both hands wrapped around the handle.
- Family: arms crossed (forearms resting on each other, not through), hands on hips (hands ON the hips), kid holding grandma's hand.

## EFFECTS - HOW TO MAKE THEM LOOK REAL (Blender, no cartoon shortcuts)
Test each effect alone first, render a 2 s test at final framing, look at it, and include the stills in QA_REPORT.md.
- **FIRE + SMOKE:** Mantaflow Gas simulation (Fire + Smoke), domain only as big as needed, resolution high enough that the flames have detail (start ~128, raise for close shots), noise/upres on. Principled Volume shader: blackbody flame colour from temperature, dark grey smoke with density falloff. Fire must flicker and rise, smoke must roll and curl. The fire LIGHTS the scene: add flickering orange point/area lights at the flames so faces, walls and the driveway get warm moving light. Garage fire: flames out of the door top and roof edge, smoke pouring up. Cycles volumes; denoise.
- **FROST / ICE on the turkey:** a frost layer = white, rough, slightly translucent coat (subsurface + noise-driven roughness and bump), tiny ice-crystal displacement, small clear ice chunks in the cavity; a thin cold mist (light smoke sim or a soft volume) drifting DOWN off it.
- **OIL:** golden, slightly transparent, glossy liquid (IOR ~1.47, light amber absorption). Calm oil shimmering before. When the turkey goes in: violent boiling = Mantaflow Liquid (FLIP) in a small domain around the pot, or an animated displaced surface + many bubble particles if the sim is too slow - must look like real boiling, foaming up. STEAM = white smoke sim bursting up at the moment of contact (8.64-9.18).
- **OVERFLOW -> FIREBALL:** the foaming oil spills over the rim and runs down the pot side onto the burner (liquid sim or animated mesh); at contact a fast fireball (fire sim, high initial temperature, quick expansion) bursts upward at 10.10.
- No motion blur. Keep every effect sharp and readable on a phone.

## FAMILY STAGING (beat 7, 13.90-17.10) - exactly how they look and stand
- WHERE: on the front lawn ~5 m from the driveway, all facing the idiot and the smoking garage, standing in a loose line with ~50-70 cm between them: grandma on the left, the wife in the middle, the kid on the right next to the wife. The idiot stands ~2 m in front of them on the driveway edge, facing them, back half-turned to the garage.
- WHAT THEY WEAR: holiday clothes - wife in a sweater dress or blouse + skirt and flats; grandma in a cardigan, long skirt, glasses, hair in a bun; kid in a collared shirt/sweater and khakis. Plain colours, no text.
- POSES (calm, real, all upright, heads level):
  - WIFE: arms crossed (forearms resting on each other, hands tucked, nothing through), weight on one leg, a slow disappointed head shake (one small left-right), mouth flat, brows down.
  - GRANDMA: one hand holding the kid's hand (palms together, fingers wrapped), the other hand on her chest; disappointed look, tight lips, a slow "tsk" small head shake.
  - KID: holding grandma's hand, looking up at the smoke then at his dad, eyes wide, mouth slightly open.
  - IDIOT: stops in front of them, shoulders drop, head lowers (not hanging), hands hang by his sides (still wearing the apron).
- MOTION: only breathing, blinks, the head shakes and the kid's look - no swaying, no fidgeting. Mocap: idle_still / sad (sections), smoothed; head shakes = small head turns; the arms-crossed pose is a fixed pose blended in over 0.4 s (not animated waving).
- They react a beat (~0.2 s) after the idiot arrives. Smoke rises behind the idiot in the background, softly lighting them orange from that side.
