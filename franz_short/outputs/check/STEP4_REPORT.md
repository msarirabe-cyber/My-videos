# Step 4: frame-by-frame check

All 1,221 frames (40.7 s at 30 fps) were rendered at 360x640 and put on 41 contact sheets (30 frames each, with frame numbers and shot labels). The sheets are in `sheets/`.

## Scripted checks (every 2nd or 3rd frame, plus key frames)
- **Feet:** the lowest sole point must be 0-2 cm above its support (platform floor 57.00 m, rail 58.10 m, foot rail, treadle, cobbles, ground).
- **Intersections:** triangle-level overlap between bodies, clothes, props, railing and set. Hands only count as contact where they are meant to grip or rest on something.
- **Joints:** knees must bend forward (shin rotating backward), and elbows must not hyperextend.
- **Scene extras:** soles on the treadle, broken dummy pieces resting on the ground, Franz still well above the ground at the white-flash cut, and the ground meeting his body at the hole with no gap.

**Result: 503 checked frames, 0 failing**

| Scene | checked | failing |
|---|---|---|
| A | 57 | 0 |
| B | 64 | 0 |
| C-D | 97 | 0 |
| E-F | 69 | 0 |
| G-H | 68 | 0 |
| I | 75 | 0 |
| J-K | 73 | 0 |

## What was fixed
**A (opening)**
- Franz leaned backward in the crouch before the leap. He now leans forward and keeps pitching head-first as he falls.
- His soles sank 2-6 cm into the rail during the crouch. They are now re-solved every frame.

**B (tailor shop)**
- His coat tails went through the chair, so he now sits on a backless tailor's stool.
- His soles sank into the treadle. His feet now tilt with the treadle plate.
- His arm passed through the held-up suit, so he now holds it up on a wooden hanger.

**C-D (courtyard)**
- His hands clipped the dummy's head and chest. He now grips it by the shoulders from behind.
- The 2nd dummy's feet hit the balcony rail. It is now lifted straight up first.
- A dummy tumbled back into the building and landed upright. Both now fall forward and land flat.
- Broken pieces froze in mid-air or on their tips. They now settle and lie flat on the cobbles.
- Scene D was too dark and the wreckage was out of frame.

**E-F**
- The tower was missing from the handshake and walk-up shots, so the cast was turned around.
- The policeman's double-take didn't turn his head.

**G-H (camera, climb, jump)**
- His fist sat inside the camera body, so the crank shaft was lengthened.
- His knee could not pass the railing's vertical bars, so the railing is now an open 1912 style: posts, a foot rail and a flat top rail.
- The climb clipped the top rail and over-bent a knee. It was rebuilt in stages: foot rail, then each knee lifts above the top rail before that foot steps onto it.
- The leap followed the wrong "jumped" (the first one, in the opening line). It now follows "Then he jumped".
- The policeman blocked the film camera's view, and later the opening camera move.

**I (fall)**
- The silk passed through his arms and coat. It now winds onto him progressively and never enters his body.
- The 187 FT shot was hidden behind a tower leg.
- The look-down shot was buried in girders, and he was too small to see.
- The camera glided into the next shot at cuts. It now holds still up to the cut frame.

**J-K**
- The camera started inside an onlooker. It now shoots through a gap in the crowd.
- The frost patch was a perfect disc. It is now a ragged rim.
- The hats flew into the sky. Each hat now stays on the head until the hand reaches the brim, then travels in the hand to the chest.

## Known limits
- Paris is built from repeated blocks.
- The platform pavilions are the model's modern glass ones, kept dark.
- All sound is synthesized.
