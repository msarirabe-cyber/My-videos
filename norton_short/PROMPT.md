# The Emperor of the United States - instructions for Claude Code

Make a 46-second vertical (1080x1920, 9:16 Shorts) 3D animated Short timed to norton_voice.mp3 (44.3s of voice + 1.5s tail), using Blender.
Realistic 3D game look, warm 1850s-1880s San Francisco daylight. The times below come from the voice's pauses; check them with speech recognition (Whisper) if possible so every visual lands exactly on its words.

## WORKFLOW
1) Import all assets.
2) Render stills of Norton (businessman look and emperor uniform), the police officers, the shopkeeper, and the San Francisco street. Show me and WAIT for my OK.
3) Render a 6-second preview (540x960) of the opening. WAIT for my OK.
4) FRAME-BY-FRAME CHECK before the full render: render every frame at 360x640 on contact sheets (about 30 frames per sheet, frame numbers on each) and look through EVERY sheet for:
   a) floating objects, b) two things going through each other, c) wrong or awkward hand placement.
   Also run scripted checks (feet height above the ground, objects resting on their surfaces, mesh intersections). Fix everything, re-render, re-check, and tell me what you fixed.
5) Full render at 720x1280 with fast settings, then upscale to 1080x1920. Commit after every stage. Save in outputs/ and tell me the render times.

## HARD RULES (every shot)
1. FOCUS: whatever the voice mentions at that moment is the visual focus and clearly in frame.
2. HANDS: fingers wrap around anything held (newspaper, pen, banknotes, handcuffs, the sword hilt); arms swing naturally, opposite to the legs, when walking.
3. FIRST SECOND: movement from frame 1 - the funeral crowd already moving and the camera already gliding.
4. NOTHING FLOATS: everything rests on the ground or is properly attached; snap feet to the ground; delete stray floating pieces from downloaded models.
5. CAMERA - FAST BUT NOT CRAZY:
   - The camera is always moving, and moves quickly: fast push-ins, fast glides and dollies, quick tracking shots alongside characters, smooth cranes up and down, quick but smooth arcs around a subject.
   - NO whip-spins, NO barrel rolls, NO shaking, NO crash zooms. Every move is smooth and eased, like a fast camera on a rig or drone.
   - A NEW shot, new angle or new action at least every 3 seconds. Never the same move twice in a row.
   - Between locations: quick 6-frame whip-blur or a smooth match cut.
6. NO CLIPPING: nothing passes through anything else.
7. Faces neutral in calm moments, big clear expressions at the peaks (Norton's shock when he loses everything, his pride when he declares himself emperor, the city's anger, the officers saluting).

## ASSETS
- Already in the repo from earlier bundles (use whatever is there; build in code if missing):
  dave-business.zip = Joshua Norton. Give him a full beard and side whiskers. Scenes C-D: 1850s businessman suit and top hat. From scene E on: a navy-blue military-style coat with gold epaulets and brass buttons, a tall hat with a feather plume, and a ceremonial sword at his hip (all built in code, generic, no real insignia).
  Man_Player.usdz and iwi-male-character-04.zip = police officers (1860s dark blue uniforms with brass buttons and caps), the newspaper editor, crowd members.
  catherine-fun.zip = the shopkeeper and crowd members (1860s dresses).
  Old_Apartment_Building.usdz = buildings lining the street (repaint as 1860s San Francisco storefronts).
  Sky: soldier_short/evening_road_01_puresky_4k.hdr (warm), or build a bright daytime sky in code.
- Build in code: a steep 1860s San Francisco street with wooden storefronts and gas lamps (no horse or cart, per review), the waterfront with rice sacks and a ship, a stock/market board, a newspaper printing office with a printing press, an 1859 newspaper, Norton's homemade banknotes, a small shop counter, a police station, handcuffs, the San Francisco Bay, and a modern suspension bridge across the bay for the final shot. Funeral crowd: instance the characters with varied 1880s clothes (no hats on regular people, per review; only Norton and the police wear hats).

## SCENES (seconds from the voice file)
A 0.00-4.60 "Thousands of people showed up to bury the Emperor of the United States."
  1880 funeral: a long line of mourners in dark clothes filling a San Francisco street, hats in hand. Camera rises fast from street level into a high crane shot revealing the huge crowd. Pop-up "1880" briefly at ~1s, then "THE EMPEROR?" at ~3s.
B 4.60-9.30 "In 1859, Joshua Norton was a businessman in San Francisco."
  Busy 1859 street: Norton in his suit and top hat walks confidently past storefronts, tipping his hat. Camera tracks alongside him fast, then glides in front. Pop-up "1859" and "SAN FRANCISCO".
C 9.30-13.45 "One day, he made a bad bet on rice... and lost everything."
  9.3-11.3: the waterfront: Norton points proudly at a huge stack of rice sacks; a price board shows prices going up. 11.3-13.4: the board's numbers crash, the price drops; Norton's jaw drops, he grabs his head with both hands. Camera pushes in fast on his face. Pop-up "BROKE".
D 13.45-15.95 "So he did the only reasonable thing."
  Norton alone in a small rented room, staring into a mirror; he slowly straightens up with a determined look. Camera glides around him to see him in the mirror.
E 15.95-19.35 "He declared himself Emperor of the United States."
  Same mirror: match cut to him now in the full emperor uniform, plumed hat, epaulets, sword; he raises his chin proudly. Camera pulls back fast to reveal him standing tall. Pop-up "EMPEROR NORTON I" in gold.
F 19.35-22.30 "He wrote about it to a newspaper... and they printed it."
  19.4-21.2: hand close-up: he writes the proclamation with a quill, signs it with a flourish. 21.3-22.3: the printing press slams down; a newspaper flies off the press with the headline "I, NORTON I, EMPEROR OF THE UNITED STATES". Camera glides fast along the press.
G 22.30-26.65 "He wore a fancy military uniform, walked the streets inspecting the city..."
  Norton marches down the street in uniform, hands clasped behind his back, stopping to inspect a gas lamp and a crooked sign, nodding seriously. Passersby stare and smile. Camera tracks quickly alongside, then arcs smoothly around him.
H 26.65-30.50 "and printed his own money. Some shops actually accepted it."
  26.7-28.3: close-up of a stack of homemade banknotes with his face and "50 CENTS - EMPEROR NORTON". 28.6-30.5: at a shop counter he hands a note to the shopkeeper (Catherine), who shrugs and gives him his goods. Camera pushes in fast over the counter.
I 30.50-34.35 "When a police officer later arrested him, the city got mad."
  30.5-32.3: a police officer puts handcuffs on Norton on the street (hands correctly positioned); Norton looks offended. 32.3-34.3: angry townspeople and newspaper headlines "OUTRAGE!" pop up; people shaking fists. Camera cranes up quickly over the angry crowd.
J 34.35-38.55 "The police chief let him go, and officers started saluting him on the street."
  34.4-36.0: police station: the chief unlocks the handcuffs and gestures for him to go. 36.2-38.5: on the street, two officers stop, stand straight and salute as Norton passes; he returns the salute proudly. Camera tracks fast past the saluting officers.
K 38.55-41.45 "He even ordered a bridge built across the bay."
  Norton on a hill overlooking the empty bay, pointing grandly across the water, holding a written order. Dotted line pop-up showing where the bridge should go. Camera rises past him over the bay.
L 41.45-45.80 "Everyone laughed... until they built it."
  41.5-42.7: townspeople laughing and pointing at him. 43.0-45.8: smooth fast transition to the present day: the same bay with a huge modern suspension bridge across it; camera glides fast along the bridge toward the city, still moving 1.5s after the voice ends. Pop-up "1936" small.

## CAPTIONS & SOUND
- Captions: white bold, 2-3 words at a time, centered lower-middle, timed word by word to norton_voice.mp3.
- Sound: voice loudest; crowd murmur (A), street noise (B, G; no horse hooves), seagulls and harbor (C), a sad trombone on "lost everything", a printing press slam (F), a cash register ding (H), handcuffs click (I), an angry crowd (I), a crowd laughing (L), a big triumphant sting on "until they built it"; a light, playful old-timey piano music bed.
