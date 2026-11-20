# The Woman in the Closet (Japan, 2008) - Slimey Films - instructions for Claude Code

**READ CLAUDE.md IN THE REPO ROOT FIRST AND FOLLOW ALL ITS RULES** - especially section 11 (all body movement from the mocap library), section 13 (camera playbook: a new framing every 1.2-1.6 s joined by fast clean travel moves, camera never still), and section 7 (everything said is shown as it's said; NO TEXT ON SCREEN EXCEPT SUBTITLES). Check assets/ (then Poly Haven CC0) for sets and props before building anything in code. This file only says WHAT happens.

Make a 44.6-second vertical (1080x1920) 3D animated Short timed to closet_voice.mp3 (43.1s: 42.3s of voice + a short echo tail, then 1.5s more). The voice has a room echo on purpose.
Look: realistic 3D game graphics. A small, quiet traditional Japanese house in a suburb of Fukuoka, 2008: tatami floors, sliding paper doors (shoji), wooden hallway, a small kitchen with a fridge, a bathroom with a small tub. Daytime scenes in soft daylight; the "creepy" beats in dim, cool light (curtains drawn, light coming through the paper doors). Creepy, but never cruel to the woman - she's a homeless person, show her as frightened and human, not as a monster.

## CHARACTERS - ONLY THESE MODELS
- cool_man.zip = THE HOMEOWNER: a Japanese man in his late 50s, short graying hair, glasses, white shirt and dark trousers for work, a briefcase. Same look the whole video.
- dancer-girl.zip (source/Wave Hip Hop Dance (1).fbx) = THE WOMAN: a thin Japanese woman in her late 50s, messy graying hair tied back, a plain worn cardigan and long skirt. FIRST check her license (inside the zip/FBX or assets/ASSETS.md): CC BY = OK, add the credit; NC, SA, or no license = STOP and tell me before using her. Never use her dance animation - mocap only.
- mr_man_walking.zip = TWO JAPANESE POLICE OFFICERS (navy-blue uniforms, caps, utility belts), each clearly different.
- No people built in code, no older character models.

## SETS - USE THESE MODELS FIRST, AND AS MUCH AS POSSIBLE FROM THE REPO
- "Modern apartment interior" by Katydid (CC BY, https://skfb.ly/pCV6K) = THE MAN'S HOME (kitchen, hallway, rooms) for scenes A, B, D, E, F, I, J, L, M. Find it in the repo (it may be at the repo root, in assets/, or have a different name; move a copy into assets/buildings/ and list it in assets/ASSETS.md). Give it Japanese touches so it reads as a home in Fukuoka: sliding paper shoji doors on the rooms, a tatami-mat room, and the oshiire wall closet with the high upper compartment (built to fit its walls). Keep everything else from the model.
- "Bathroom Interior" by Oguz Kaya (CC BY, https://skfb.ly/6tLK9) = THE BATHROOM in scene M (steam drifting out; she showers off-screen - show only the steam, the running water, and the door). Same: find it, copy into assets/buildings/, list it in ASSETS.md.
- If either model is NOT in the repo yet, STOP after the stills checkpoint and tell me - don't build a replacement in code.
- For everything else, use assets/ FIRST and as much as possible: the office for scene G, the neighborhood/houses for the aerial in scene C, furniture, the fridge, the table, dishes, phones, the police officers' gear - list at the stills checkpoint which asset each thing came from. Then Poly Haven CC0. Build in code only what neither has, and list what you built.

## PROPS (assets/ and Poly Haven first)
Fridge with food (a yogurt cup, a juice bottle, rice, eggs), a small dining table, a ceiling-corner security camera, a flip phone (2008) whose screen shows a grainy black-and-white camera picture (no readable text), an office desk, an oshiire closet (a wall closet with sliding doors and a high upper compartment), a thin mattress, a few plastic water bottles, a small towel.

## SCENES (times are estimates from word counts - USE WHISPER for exact word times and line every visual up with its words)
A 0.0-2.9 "His food kept disappearing... so he set up a camera."
  Opening (playbook 13.2a): start tight on his face as he opens the fridge, pull back FAST to reveal the half-empty fridge (a yogurt cup missing from a row, the juice bottle nearly empty). Whip-follow to his hands mounting a small security camera in the corner of the ceiling.
B 2.9-4.8 "And what he saw... was horrifying."
  Push-in through the camera's lens into its grainy black-and-white view of the empty hallway - a dark shape passes the far end of the frame.
C 4.8-8.5 "In two thousand eight, a man in Japan lived alone in a quiet little house."
  Crane up out of the house to a high tilted aerial of a quiet Japanese neighborhood (tiled roofs, narrow street), then dive back down to the house's front door as he comes home alone.
D 8.5-12.1 "Every day, he'd come home... and some of his food would be gone."
  Over-the-shoulder push as he opens the fridge again. Macro insert: his hand holding up the nearly empty juice bottle.
E 12.1-15.0 "At first, he thought he was just forgetting. But it kept happening."
  He scratches his head, confused (mocap). Reveal pan across the kitchen: a used bowl in the sink, a slightly open cabinet.
F 15.0-18.4 "So he set up security cameras that would send pictures straight to his phone."
  Line-follow along the camera's cable from the ceiling corner down to his flip phone in his hand; he presses buttons (thumb on the keys).
G 18.4-20.8 "The next day, at work... his phone buzzed."
  At his office desk; the flip phone on the desk vibrates and lights up. Fast push-in as he picks it up.
H 20.8-23.2 "There was someone... walking around inside his house."
  POV over his shoulder onto the phone screen: a grainy black-and-white picture of a blurry figure in his kitchen. His face goes pale (big clear expression).
I 23.2-26.4 "He called the police. They searched every room... and found nothing."
  The two officers slide open the shoji doors one after another, flashlights on; side tracking along the hallway as they check each room. The rooms are empty. Low light.
J 26.4-29.5 "Until they opened a tiny closet... high up in the wall."
  Slow creeping push-in toward the high upper compartment of the oshiire closet. An officer reaches up and slides its door open (hand on the door's handle).
K 29.5-33.4 "And inside... was a woman. Curled up on a mattress... with bottles of water."
  Through the opening (no clipping): the woman curled up on a thin mattress in the tiny space, a few plastic water bottles beside her, a towel. She looks up into the flashlight, frightened. Hold with a slow push (a big reveal - up to 3 s).
L 33.4-35.8 "She'd been living there... for a whole year."
  Time-lapse inside the closet from her view: the light through the crack of the door changes from day to night to day again, quickly, while she stays curled up.
M 35.8-44.6 "She would sneak out while he was at work... eat his food... shower in his bathroom... and climb back in before he got home."
  Fast chain of framings (one per phrase): she slides out of the closet and climbs down onto the floor (feet on the floor, hands gripping the edge); she eats a yogurt at his table with a spoon; the bathroom door with steam drifting out; she climbs back up into the closet (hands gripping, knee on the edge) and slides the door shut - just as the front door opens and he walks in, unaware. Ending move: slow push-in on the closed closet door until the last frame.

## CAPTIONS & SOUND
- Captions: white bold, black outline, 2-3 words at a time, lower-middle, word-timed to closet_voice.mp3. The ONLY text on screen.
- Sound: voice loudest; fridge hum and door (A, D), a camera beep (A, F), quiet neighborhood ambience (C), a phone vibrate buzz (G), creaking floorboards (B, I, M), sliding paper doors (I, J), a gasp (K), a clock ticking (L), a spoon tapping a cup (M), running water (M), the front door opening (M); a quiet creepy music box bed.
