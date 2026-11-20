# Buy the Whole Race (Index Funds) - finance channel - instructions for Claude Code

**READ CLAUDE.md IN THE REPO ROOT FIRST AND FOLLOW ALL ITS RULES** (workflow, checkpoints, characters, human body reference, hands, no clipping, camera, no motion blur, frame-by-frame check). This file only says WHAT happens.

Make a 28.8-second vertical (1080x1920) 3D animated Short timed to index_voice.mp3 (27.3s of voice + 1.5s tail), using Blender.
This is a FINANCE channel that explains money concepts with a mashal (a parable). The look: realistic 3D game graphics, bright sunny daytime at a fancy horse racetrack (green grass, white rails, grandstands, a big scoreboard). Clean and premium: gold, green, and white. The times below come from the voice's pauses; CHECK THEM WITH WHISPER and line every visual up with its words.

## CHARACTERS & MODELS - ONLY THESE
- cool_man.zip = THE SMART GUY (hero): navy suit, no tie, white sneakers, calm and confident. Stays the same look the whole video so viewers recognize him.
- mr_man_walking.zip = THE RICH DUDES (3-4 copies, each clearly different): expensive suits in different colors, sunglasses, one with a top hat, one with a cigar (unlit, no smoke). They hold betting tickets and binoculars.
- horse.zip (in this folder) = ALL THE HORSES. "Horse Rigged(Game Ready)" by abhayexe, CC BY 4.0 (credit is in CREDITS.md). It's source/horse.glb + a texture: rigged (41 bones), with one animation called "Take 001". FIRST check what "Take 001" is: if it's a real gallop, use it; if it's a walk/idle/other, keep it for standing horses and make a proper gallop on the rig (see HORSE MOVEMENT below). Duplicate it into many horses with different coat colors (brown, black, white, gray, chestnut) and add simple jockeys in different silk colors (a jockey = another small copy of mr_man_walking in a riding pose, crouched forward over the horse's neck, hands on the reins, feet in the stirrups - sitting ON the saddle, not inside the horse). Offset each horse's animation timing so they don't move in sync. Use instancing for the big pack.

## HORSE MOVEMENT (how a real racehorse moves)
- A gallop is a 4-beat gait: one hind leg, the other hind leg, the front leg on the same side, the other front leg - then a moment with all four hooves off the ground.
- About 2.2 strides per second at racing speed; each stride covers about 6-7 meters. Hooves never slide on the dirt.
- Head and neck pump forward and back with each stride; the back stays fairly level; the tail streams back.
- FRONT legs: the knee bends so the hoof folds BACK and up toward the chest. HIND legs: the hock bends so the hoof folds back and up under the belly. Horse legs never bend the opposite way and never pass through each other.
- Horses in a pack keep about a body-length apart and never go through each other or the rails.

- No people built in code, no older models from the repo.

## SET (build in code)
A racetrack with a dirt oval, white rails, a starting gate, grandstands with a betting window, a finish line, a big scoreboard. Betting tickets (paper slips). A pie chart and simple company icons built from basic shapes: generic made-up company signs like "TECH CO", "BURGER CO", "CAR CO", "BANK CO", "SODA CO" - NO real company names or logos.

## SCENES (seconds from the voice file - verify with Whisper)
A 0.00-4.37 "Five hundred horses are racing... and the rich dudes are betting on which one will win."
  0.0-1.5: camera already flying FAST low over the track, right beside a huge pack of galloping horses (hooves kicking up dirt); pop-up "500 HORSES". 1.5-2.9: fast rise up and over the pack to a wide aerial view showing how many there are. 2.9-4.37: swoop to the grandstands: the rich dudes in suits, each holding a betting ticket, pointing at different horses and arguing.
B 4.63-8.15 "But because it's SO hard to guess, many walk away frustrated."
  4.6-6.3: horses cross the finish line in a blur of colors (no motion blur - just fast); one rich dude looks at his ticket, then at the scoreboard, and his face drops; pop-up "WRONG HORSE". 6.3-8.15: two rich dudes tear up their tickets (hands gripping the paper) and toss them; one walks away shaking his head, hands in his pockets. Pop-up "FRUSTRATED".
C 8.44-12.41 "Until one guy decides that he will buy a SMALL piece of EVERY horse."
  8.4-10.3: the SMART GUY steps up to the betting window, calm, and slides money across; pop-up "ONE GUY". 10.3-12.4: the clerk hands him a HUGE stack of tiny tickets (both hands holding the stack); a pop-up "1 PIECE OF EVERY HORSE"; quick cut to the horses in the stalls, each one gets a tiny gold tag with his face on it, one after another (fast).
D 12.76-15.26 "That way, whichever horse wins... he wins too."
  12.8-14.3: race finish: a random horse wins - the camera whips to its gold tag. 14.5-15.26: the smart guy calmly nods and gives a small smile; pop-up "HE WINS TOO". The rich dudes stare at him.
E 15.73-17.06 "That's an index fund."
  Big title moment: camera pulls back fast from the smart guy holding the stack of tickets; the stack turns into a gold folder labeled "INDEX FUND"; pop-up "INDEX FUND" in big gold letters.
F 17.43-19.05 "Instead of betting on one company,"
  One single horse with a generic company sign on its side ("TECH CO"); a rich dude bets everything on it (pushes a pile of cash across the window). Pop-up "1 COMPANY" with a red X.
G 19.21-21.55 "you own a tiny piece of hundreds of them,"
  The pack of horses - each now carries a different generic company sign ("BURGER CO", "CAR CO", "BANK CO", "SODA CO"...); the camera flies fast along the line of them; pop-up "HUNDREDS". A pie chart with many tiny slices assembles in the sky above the track.
H 21.79-23.96 "like the five hundred biggest companies in America."
  Aerial: the track transforms into a map of the USA with a giant glowing "500" in the middle and hundreds of little company icons around it; pop-up "500 BIGGEST US COMPANIES".
I 24.40-28.80 "So if you can't pick the winner... just buy the whole race."
  24.4-25.7: a rich dude squints at the horses through binoculars, totally confused; pop-up "CAN'T PICK?". 25.9-28.8: the smart guy stands at the finish line with the whole pack of horses running past behind him, holding his giant stack of tickets; pop-up "BUY THE WHOLE RACE" in gold. Camera keeps moving (slow arc) until the end.

## CAPTIONS & SOUND
- Captions: white bold, black outline, 2-3 words at a time, lower-middle, word-timed to index_voice.mp3. Key money words in gold.
- Sound: voice loudest; galloping hooves and a crowd cheering (A, B, D, I), a race bugle at the start (A), paper tearing (B), a cash register "cha-ching" (C, E), a whoosh on the title (E), a soft "ding" on each pop-up; an upbeat, confident music bed.
- Add a small "Not financial advice" text in the bottom corner for the last 2 seconds.
