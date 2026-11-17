# Jerome of Sandy Cove - instructions for Claude Code

Make a 45-second vertical (1080x1920, 9:16 Shorts) 3D animated Short timed to jerome_voice.mp3 (43.3s of voice + 1.5s tail), using Blender.
Realistic 3D game look. Grey, misty 1860s Nova Scotia coast at dawn for the beach; warm lamplight indoors. The times below come from the voice's pauses; check them with speech recognition (Whisper) if possible so every visual lands exactly on its words.

## WORKFLOW
1) Import all assets.
2) Render stills of Jerome (on the beach and indoors), the little boy, the families, and the beach. Show me and WAIT for my OK.
3) Render a 6-second preview (540x960) of the opening. WAIT for my OK.
4) FRAME-BY-FRAME CHECK before the full render: render every frame at 360x640 on contact sheets (about 30 frames per sheet, frame numbers on each) and look through EVERY sheet for:
   a) floating objects, b) two things going through each other, c) wrong or awkward hand placement.
   Also run scripted checks (feet/body height above the ground, objects resting on their surfaces, mesh intersections). Fix everything, re-render, re-check, and tell me what you fixed.
5) Full render at 720x1280 with fast settings, then upscale to 1080x1920. Commit after every stage. Save in outputs/ and tell me the render times.

## HARD RULES (every shot)
1. FOCUS: whatever the voice mentions at that moment is the visual focus and clearly in frame.
2. HANDS: fingers wrap around anything held (the boy's stick, a lantern, coins, a spoon, a blanket edge); arms swing naturally, opposite to the legs, when walking or running.
3. FIRST SECOND: movement from frame 1 - waves already rolling in and the camera already moving.
4. NOTHING FLOATS: everything rests on the ground or is properly attached. Jerome SITS firmly on the rocks / chair / bed - his body must touch the surface, never hovering.
5. CAMERA - FAST, HIGH ENERGY:
   - The camera moves FAST the whole video: quick pushes and pull-backs, fast glides and swoops, fast orbits around Jerome and the boy, quick rises and dives, fast tracking shots alongside anyone moving.
   - A new angle, move or action every 1.5-2 seconds. Change direction often (left-right, up-down). Never the same move twice in a row.
   - Quick 4-6 frame whip-pans (in the direction the camera is already moving) between shots and locations, with motion blur on the fast moves.
   - Speed ramps on the big beats: fast motion that snaps into a short slow-motion moment on the reveal of his legs (A), the boy's shocked face (B) and "Jerome" (E), then snaps back to fast.
   - No random shaking. Whatever the voice mentions stays clearly in frame for at least 0.5s, and captions stay readable.
6. NO CLIPPING: nothing passes through anything else.
7. RESPECTFUL, NO GORE: Jerome was a real person. His legs end just above the knees in clean white bandages, mostly covered by a grey wool blanket. No blood, no open wounds, no bone.

## ASSETS
- Rock_Cliff.usdz and Cliff_Face.usdz (in this folder) = the rocky shoreline at Sandy Cove.
- Already in the repo from earlier bundles (use whatever is there; build in code if missing):
  iwi-male-character-04.zip = Jerome: a man in his late 20s/30s, dark messy hair and stubble, pale and weak, plain torn white shirt and dark coat. Remove/hide the lower legs: cut the legs just above the knee, cap with white bandages, cover with a blanket where possible.
  3d-character-young-boy.zip = the little boy (scale down to a 8-year-old; 1860s clothes: cap, suspenders, short trousers).
  catherine-fun.zip, Man_Player.usdz, dave-business.zip = the families, the government official, and paying visitors (1860s-1900s clothes).
  Skies: soldier_short/evening_road_01_puresky_4k.hdr (dawn) and qwantani_night_puresky_4k.hdr if needed.
- Build in code: the sea and waves, sand and pebbles, a tiny 1860s wooden fishing village with a white church steeple, a cozy wooden farmhouse kitchen with a fireplace and a rocking chair, a wooden bed, a handwritten government document and coins, a sign "SEE JEROME - 5 CENTS", a simple wooden grave cross with "JEROME - 1912", a ship far out at sea in the fog.

## SCENES (seconds from the voice file)
A 0.00-3.95 "They found a man sitting on the beach... with both of his legs cut off."
  Foggy dawn beach, waves rolling in. Camera glides fast low over the pebbles toward a lone man sitting on the rocks, then rises and arcs to reveal him: a blanket over his lap, his legs ending at the knees in white bandages (~2.8s). Pop-up "NO LEGS".
B 3.95-11.40 "In 1863, in a tiny village in Nova Scotia, a little boy spotted a legless stranger on the rocks by the water."
  4.0-7.5: aerial glide over the tiny fishing village on the coast, church steeple, boats; pop-ups "1863" then "NOVA SCOTIA". 7.7-11.4: the little boy runs along the beach with a stick, stops dead, his jaw drops as he sees the man on the rocks; camera over the boy's shoulder pushing toward Jerome.
C 11.40-15.40 "His legs had been cut off above the knees, by a skilled surgeon."
  Close-up: the blanket slides aside a little to show neat bandaged stumps just above the knees (clean, no blood). Pop-up of a small surgeon's saw icon and "SKILLED SURGEON". Camera pushes in slowly and smoothly.
D 15.40-18.45 "His wounds were still healing, and still bandaged."
  Macro close-up of the clean bandages with a few neat stitches visible at the edge of the cloth; Jerome's hand rests on the blanket. Camera glides along the bandage to his tired face.
E 18.45-22.55 "When they asked his name, he mumbled one word: 'Jerome.'"
  Villagers (2-3) crouch around him on the beach; one asks him something with an open-hand gesture. At ~21.7s Jerome looks up and mumbles; a pop-up speech bubble "JEROME". Camera arcs around the group to his face.
F 22.55-24.75 "That was almost all he ever said."
  Jerome stares out to sea in silence; the villagers look at each other. Camera pulls back slowly. Pop-up "..." speech bubble.
G 24.75-29.15 "He didn't respond in English, French, Latin, Italian or Spanish."
  In a farmhouse, different visitors lean in and try talking to him; flags/words pop up one by one and get a red X each: ENGLISH, FRENCH, LATIN, ITALIAN, SPANISH (one about every 0.8s). Jerome just stares blankly. Camera glides past each visitor.
H 29.15-33.80 "So the government paid families to take care of him... for nearly fifty years."
  An official hands coins and a document to a family at their door; then Jerome by the fireplace in a rocking chair as the seasons change outside the window and a counter runs "1863 -> 1912"; pop-up "$2 A WEEK". Camera pushes in toward the fireplace.
I 33.80-36.95 "And one family even charged people to come see him."
  A sign by the door "SEE JEROME - 5 CENTS"; curious visitors drop coins in a tin and peek inside. Camera tracks along the line of visitors.
J 36.95-39.05 "Jerome died in 1912..."
  A simple wooden grave cross "JEROME - 1912" on a hill above the sea in the fog. Camera cranes down slowly to it. Pop-up "1912".
K 39.05-44.80 "and no one ever found out who he was, or who left him on that beach."
  Back to the empty foggy beach at dawn where he was found; the camera glides along the rocks; far out at sea, a ghostly ship slowly disappears into the fog. Pop-up "WHO WAS HE?" Camera keeps moving 1.5s after the voice ends.

## CAPTIONS & SOUND
- Captions: white bold, 2-3 words at a time, centered lower-middle, timed word by word to jerome_voice.mp3.
- Sound: voice loudest; waves and seagulls (A, B, F, K), running footsteps (B), a low mumble on "Jerome" (E), a buzzer on each red X (G), crackling fireplace and coins clinking (H, I), wind on the hill (J), a ship's distant horn fading (K); a mysterious, fast-moving music bed.
