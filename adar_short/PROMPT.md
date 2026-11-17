# The Younger Boy Who Turned 13 First - instructions for Claude Code

Make a 43-second vertical (1080x1920, 9:16 Shorts) 3D animated Short timed to adar_voice.mp3 (41.3s of voice + 1.6s tail), using Blender.
Realistic 3D game look, warm and friendly lighting. The times below come from the voice's pauses; check them with speech recognition (Whisper) if possible so every visual lands exactly on its words.

## WORKFLOW
1) Import all assets.
2) Render stills of Boy 1 and Boy 2 (as babies and at 13), the giant calendar pages, and the bar mitzvah shul. Show me and WAIT for my OK.
3) Render a 6-second preview (540x960) of the opening. WAIT for my OK.
4) FRAME-BY-FRAME CHECK before the full render: render every frame at 360x640 on contact sheets (about 30 frames per sheet, frame numbers on each) and look through EVERY sheet for:
   a) floating objects, b) two things going through each other, c) wrong or awkward hand placement.
   Also run scripted checks (feet height above the ground, objects resting on their surfaces, mesh intersections). Fix everything, re-render, re-check, and tell me what you fixed.
5) Full render at 720x1280 with fast settings, then upscale to 1080x1920. Commit after every stage. Save in outputs/ and tell me the render times.

## HARD RULES (every shot)
1. FOCUS: whatever the voice mentions at that moment is the visual focus and clearly in frame.
2. HANDS: fingers wrap around anything held (the tallit, the siddur, a calendar page); arms swing naturally, opposite to the legs, when walking or running.
3. FIRST SECOND: movement from frame 1 - the two boys already running and the camera already moving.
4. NOTHING FLOATS: everything rests on the ground or is properly attached; snap feet to the ground; the calendar pages stand on the floor like giant boards.
5. CAMERA - FAST BUT NOT CRAZY: always moving, quick smooth pushes, glides, tracking shots and cranes; no whip-spins, no shaking, no crash zooms. A new shot, angle or action at least every 3 seconds. Never the same move twice in a row.
6. NO CLIPPING: nothing passes through anything else.
7. RESPECTFUL: modest, traditional Jewish look; nothing mocking.
8. COLOR CODE: Boy 1 always wears BLUE, Boy 2 always wears ORANGE, and every calendar mark/label for each boy uses his color, so viewers can follow who is who.

## ASSETS
- Already in the repo from earlier bundles (use whatever is there; build in code if missing):
  3d-character-young-boy.zip (rigged) = Boy 1 and Boy 2 at 13 (same model, different colors and hair: Boy 1 blue shirt, Boy 2 orange shirt; both with a kippah).
  baby.zip (rigged) = both boys as newborns (blue blanket for Boy 1, orange blanket for Boy 2).
  Man_Player.usdz, dave-business.zip, catherine-fun.zip = people in the shul and the families (modest clothes).
- Build in code: giant standing calendar pages ("ADAR I" in gold, "ADAR II" in white, later one single "ADAR"), month blocks for SHEVAT / ADAR / NISAN, day squares with numbers, a "13" finish-line banner, a small shul interior (bimah, wooden benches, aron kodesh with a curtain, tall windows), a tallit, a siddur, a red SUBSCRIBE button.

## SCENES (seconds from the voice file)
A 0.00-3.45 "The younger boy turned thirteen..."
  Two 13-year-old boys race toward a big "13" finish-line banner in a bright open space. Boy 2 (orange, younger) crosses first; Boy 1 (blue, older) is right behind. Camera tracks fast alongside them. Labels "OLDER" over Boy 1, "YOUNGER" over Boy 2.
B 3.45-7.45 "...before the older boy did. You see, a Jewish leap year adds an extra month before Adar."
  3.5-4.6: Boy 1 stops short, confused, as Boy 2 celebrates. 4.6-7.4: camera glides to a row of giant month blocks: SHEVAT - ADAR - NISAN. ADAR and NISAN slide apart and a new gold block "ADAR I" drops in between SHEVAT and ADAR; ADAR becomes "ADAR II". Pop-up "LEAP YEAR" and "+1 MONTH".
C 7.45-10.60 "It's called Adar Rishon, the first Adar."
  Camera pushes in on the gold "ADAR I" block; a sign under it reads "RISHON = FIRST". Push continues smoothly toward it.
D 10.60-14.00 "Boy one was born on the twenty-first of Adar One."
  The ADAR I block opens into a giant calendar page standing on the floor. Day 21 lights up BLUE, and baby Boy 1 in a blue blanket appears in a little bassinet in front of it. Pop-up "BOY 1 BORN".
E 14.00-18.25 "Eleven days later, boy two was born on the second of Adar Two."
  Camera glides right from ADAR I to the next giant page, ADAR II, while a dotted line counts "+11 DAYS". Day 2 of ADAR II lights up ORANGE and baby Boy 2 in an orange blanket appears in his bassinet (~16.6s). Pop-up "BOY 2 BORN".
F 18.25-21.05 "So boy one is older. Simple, right?"
  Both babies side by side; a big "OLDER" arrow points to Boy 1. Camera rises slowly. Pop-up "SIMPLE, RIGHT?" at ~20.0s.
G 21.05-21.85 "No."
  A big red "NO." slams onto the screen; both calendar pages wobble.
H 21.85-27.60 "Because in a regular year, there's only one Adar... so both birthdays land in the same month."
  Pop-up "REGULAR YEAR". The two giant pages ADAR I and ADAR II slide together and merge into ONE page: "ADAR" (~22.6-24.0s). Pop-up "ONLY ONE ADAR". At ~25.1s both marks land on the same page: day 2 ORANGE and day 21 BLUE. Pop-up "SAME MONTH". Camera pulls back to show the whole page.
I 27.60-31.55 "Boy two's is on the second. Boy one's is on the twenty-first."
  27.8: camera pushes in on day 2 (ORANGE, "BOY 2"); then glides down the page to day 21 (BLUE, "BOY 1") at ~29.6s. Big pop-ups "2ND" then "21ST".
J 31.55-37.75 "So when they turn thirteen, which is when a Jewish boy becomes a man... the younger one becomes a man first."
  31.6-34.9: two "age" bars fill toward 13 side by side; Boy 2's (orange) reaches 13 first. 34.9-37.7: a warm shul: Boy 2 (orange shirt) at the bimah, wearing a tallit, holding a siddur, family smiling and throwing soft candies; Boy 1 (blue) sits in the bench, waiting, with a small pop-up "19 DAYS TO GO". Pop-up "BAR MITZVAH!" and "YOUNGER = FIRST".
K 37.75-42.90 "If you followed that... you're smart enough to subscribe."
  Boy 1 and Boy 2 standing together, looking at the camera; Boy 1 shrugs. A red SUBSCRIBE button pops up at ~39.5s with "YOU'RE SMART ENOUGH". Camera slowly pushes in, still moving after the voice ends.

## CAPTIONS & SOUND
- Captions: white bold, 2-3 words at a time, centered lower-middle, timed word by word to adar_voice.mp3.
- Sound: voice loudest; running footsteps and a finish-line cheer (A), a "clunk" as the new month block drops in (B), soft baby coos (D, E), a ticking count for "+11 DAYS", a record-scratch on "No." (G), a whoosh as the pages merge (H), a happy simcha-style clap and candy patter in the shul (J), a pop on the SUBSCRIBE button; a light, playful music bed.
