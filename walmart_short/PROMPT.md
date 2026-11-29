# Shop With a Cop - "idiot" video (true story, Chester, Virginia, Dec 1, 2024)
A man tried to leave a Walmart with a cart of stolen goods during the store's "Shop With a Cop" day - about 50 officers were inside shopping with kids. Officers caught him on the spot. ("The cops showed the kids..." is the narrator's joke.)

Voice: walmart_voice.mp3 (17.9 s, normal English narrator - NOT Russian). Render 0-18.9 s. Plan: PLAN.txt (word times from Whisper).

**READ `UPDATES.md` AND `CLAUDE.md` FIRST AND FOLLOW EVERY RULE** (stills -> STOP for OK; preview + frame check sent and you keep going; split the final render; every step checked with style/compare_reference.py, full video AND first 4 s).

## Style
- Reference style (style/REFERENCE_STYLE.md 7-9): one continuous camera, smooth eased glides between beats, no hard cuts, no motion blur.
- NO subtitles and NO music - the owner's chat adds captions and the ending. Voice + sound effects (cart wheels, store ambience, radio crackle, knuckle crack, kids' chatter, handcuff click, footsteps).
- "IDIOT" pop-up with a red arrow at him in the first ~1.2 s.
- Look: bright daylight store, clean overhead lights, rim light on the characters.
- Whisper works here: `pip install --break-system-packages faster-whisper`, model `small.en` (downloads from Hugging Face). Decode the mp3 to 16 kHz wav first and pass a numpy array.

## Characters (only these; made-up people - nothing should look like the real man)
- THE IDIOT: Cool Man (assets/characters/cool_man), grey hoodie + jeans.
- COPS: NOT The Fool (never use The Fool in this video). First look for a free CC BY 4.0 / CC0 rigged police officer model and add it to assets/ with its credit line; mix it with Teen boy (assets/characters/teen_boy, made to look adult: taller build, short hair) and Dancer girl (assets/characters/dancer_girl), all in dark-blue police uniforms, generic badge shapes with NO text; make clearly different copies (hair, skin tone, build, hats on/off) for the crowd. Background cops stay calm.
- KIDS: "3D Character Young Boy" - in the repo root: 3d-character-young-boy.zip. Credit: "3D Character Young Boy" (https://skfb.ly/opAP6) by Sunny is licensed under Creative Commons Attribution (http://creativecommons.org/licenses/by/4.0/). Make several clearly different copies (clothes colours, hair, skin). Real child proportions - never a scaled-down adult.
- Never Mr Man Walking.

## Sets and props
- BIG-BOX STORE INTERIOR (tall shelves, wide aisles, checkout area, glass exit doors): NOT in assets/. If the owner hasn't uploaded one into walmart_short/, find a CC BY 4.0 or CC0 supermarket / store interior you can download yourself, check the licence, add it to assets/ with its credit line. Generic look - blue/yellow colours are fine but NO Walmart logo, NO readable text on signs, shelves or boxes. If you truly can't, STOP at the stills and tell the owner what to upload.
- SHOPPING CART: a real model (CC BY / CC0). If none, STOP at the stills and ask.
- Built in code (must look real): big TV box (no text), toy boxes, handcuffs.

## MINIMIZE HOLDING
- Idiot: both hands wrapped around the cart handle (fingers around the bar, thumbs underneath), arms bent, leaning into it when he pushes. Cuffed: wrists together behind his back, cuffs ON the wrists, never through.
- Cops: hands at rest, one palm raised (stop), one pointing (index straight, others curled), two gently holding his upper arms (hand ON the sleeve). One cop lifts one toy box with both hands in shot 5.
- Kids: hands at their sides, holding a cop's hand (palms together, fingers wrapped), waving, or both hands on a cart handle.
- Close-up stills of the cart grip and the cuffs at the stills checkpoint.

## REDO FIXES (owner review of the first final - fix ALL, then re-render)
Follow UPDATES.md 2026-11-28 REAL-LIFE STAGING.
1. Shots 3-4 Shop With a Cop: every cop is WITH a kid, interacting, close together in the aisles by the shelves: a cop kneels at eye level and hands a kid a toy box, a cop and kid push a cart together, a kid holds a cop's hand pointing at a shelf, a kid rides in a cart a cop pushes. No one stands alone on empty floor. The high view shows these pairs at shelves.
2. Shot 6 the stop: two cops step into his path from the side; one puts a flat hand on the front of the cart and the cart stops (no sliding), the other raises a palm; the idiot freezes, lets go of the cart and slowly raises his hands. A kid stands next to each cop, watching.
3. Shot 7 the arrest: a cop stands BEHIND the idiot facing his back, the idiot's hands behind his back; the cop holds his wrists and closes the cuffs AROUND both wrists (nothing through the hands or sleeves - check the cuff rings frame by frame); a second cop at his side holds his other arm at the bicep.
4. Shot 8 walking out: cops beside/behind him, one hand each on his arms; NO head or body touching (the female cop's head went through his head in the first version).
5. No cop ever walks through another cop or anyone else - plan the paths, run the 15 cm body-gap check on every frame.
6. Boxes rest ON the cart (no floating), cart wheels on the floor.
7. Before sending: the "looks like real life?" line for every beat, plus the full intersection scan.
