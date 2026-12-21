# Bokito video - round 6 (Solo's notes on full_preview_v2, Dec 21 morning)

Same rules as before (BEATS.md "Scans and rules added Dec 21", TAKES.md, RENDER.md PREVIEW). Stop at low-quality
stills (one per changed take, wip/seg<X>_<take>_*.jpg) for Solo's OK, then render the changed preview frames into
frames_preview/<X>/ (delete the old ones of that range first). Run the motion scan and write the real-life list.

## A (Berlin, frames 1-441)
- A1/A2 "a baby gorilla was born ... his name was Bokito": show ONLY the baby, no mother in frame.
- The man in the background by the enclosure (A3-A5): he moves with purpose, using Solo's Mixamo clips
  (mx_idle, mx_thinking: rubs chin, looks at the gorillas), never random moves.

## B (album + road, frames 442-942)
- Album cover reads "I LOVE BOKITO" with hearts (Solo asked for this text; it is on the album, not a pop-up).
- B5 truck: not top-down. Camera behind the truck, a little above, looking down slightly as it drives.
- B6 car: light her face so it reads clearly through the windshield (a soft fill inside the car on her face).

## C (Rotterdam glass, frames 943-1872)
- Brighter, clearer zoo daylight (faces and Bokito read; no murky shade).
- Her husband stands close beside her, the way a couple stands (shoulders ~25-35 cm apart, turned a little to her).

## D (attack, frames 1873-2532)
- D2 "finished their visit": a visitor in the background disappears from one frame to the next - keep everyone in.
- D2 they walk away TOGETHER, side by side.
- The visitors react at once to the splash (turn/flinch on the splash frame, run within ~0.3 s).
- Bokito must not pass through the gate / window frame.
- The husband does not stand still: he runs away too (Running_Away), looking back.
- D8 "he bit her again and again": Bokito brings his head down to her body and up again, again and again (bite
  motion, non-graphic, no blood). Mixamo clip for this: see "Mixamo" below. His Neck/Head can't turn (it tears the
  skull), so the dip comes from the spine/chest bending down and up.
- Same as before: nothing passes through anything (his body vs her legs in the grab).

## E (hospital + ending, main thread, frames 2533-3166)
- E1 "over a hundred bite wounds": no bandaged arm. Her face, close: scratches and some blood (not gory), then the
  camera moves to her cast.
- E2 "a broken wrist, a broken arm, and a crushed hand": no X-ray. A normal, full plaster cast (hand to above the
  elbow), the camera glides along it wrist -> arm -> hand.
- E3 window: the camera goes straight through the middle of a pane, never into the window pole. Remove the stray
  red/black bits on the floor.
- E4/E5 hospital bed: same wounds as E1 (face scratches, cast); she moves and talks, looking at the reporter who asks.
  Before the photo she is talking to the people (Mixamo "Sitting Talking" on the upper body).

## Mixamo (Solo downloads, same settings as before: FBX Binary, With Skin, 30 fps, Keyframe Reduction none, In Place ticked if shown)
1. Bokito biting: search "zombie eating" -> pick **Zombie Eating** (kneels, head down to the ground and up, again and
   again). Backup: **Zombie Biting**.
2. Yvonne talking in the hospital bed: search "sitting talking" -> pick **Sitting Talking**. We use its upper body
   on her bed pose. Backup: **Talking** (we already have it as mx_talking, upper body only).
