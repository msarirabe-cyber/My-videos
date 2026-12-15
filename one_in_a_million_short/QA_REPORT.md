# One in a million - QA report

## Every-frame scan (scripts/om_scan.py, all 494 frames; result in scan_every_frame.json)
First scan (Dec 14): 2253 flags
- near people and the woman floating 3-20 cm (clip blends)
- her left knee bent backwards while on the phone (look_at_device legs)
- the camera within 5 cm of her at the tap
- 63 small jitters on Jake's head/hands and her index finger

Fixes:
- om_fix.ground puts the feet on the floor every frame (lowers floats, lifts sinks).
- Her legs and hips come from standing idles; only her upper body uses look_at_device (MixSeq UPPER).
- Light smoothing (sigma 1 frame) on Jake's and her motion.

Second scan: **0 flags**
- lowest points -1..+8 mm
- no people touching
- left fingers on the phone, index tip on the button at the tap
- no jitter
- crowd spots never closer than 40 cm

## Independent review (fresh reviewer that did not make the animation; key stills of every beat)
Found and fixed:
- far skyline model stuck out of the Earth in the space shot and showed as a broken panel in the sky -> skyline removed
- dive back down looked like a set on a plate -> town of 245 building copies round the square, sitting on the Earth's curve, dark town ground texture near the square
- Jake's eyes too wide in the tongue shot -> Eye_Wide 0.5 -> 0.12
- tongue shot off-centre -> extra camera key at 5.1 s

Kept as is (owner's own choices or minor):
- the sneeze and elbow-kiss body motion are the owner's phone recordings
- the twisted sleeve is the owner's "impossible arm" joke and the red X lands on it
- Jake's glossy trousers

## Final checks (Dec 15)
- Helper review of the split render found two faults, both fixed in code and re-rendered:
  - Jake's open collar showed a black hole (the chest under the shirt was hidden). The chest near the collar now stays. Frames 1-32 and 97-150 re-rendered.
  - Dancer-girl extras had skin-coloured back hair and ponytails. Head faces behind the ears and on the crown now get hair colour. Frames 186-230 re-rendered (the closest crowd).
- style/compare_reference.py on the final: OUT OF RANGE 4 (whole video), 5 (first 4 s). The fast swings at 1.21 s and 1.97 s (Jake's face up to the sun and back) read as hard cuts, and the sideways speed in the first 4 s is too high. Fix if wanted: a slower opening camera move and a re-render of about the first 100 frames.

## v3 (Dec 15): new sneeze, arm over the middle of his face, sun in view, tongue out of the mouth, hearts
- Changed frames 1-153 re-rendered at full quality (720x1280, 16 samples); glow masks 59-87 redone; hearts drawn on 401-456 in the edit.
- Frame check found the first arm version crossing his eyes on the breath in (fr 14-16); the arm now follows a path up his front (chest, chin, level in front of his mouth, then sleeve over nose and mouth on the snap) and frames 9-37 were re-rendered.
- Every-frame scan: no people touching, no self-intersection, no joint limits, feet on the floor (lowest +8 mm). 6 jitter flags: frames 17-18 are the sneeze snap itself (head and hands jerk forward, intended); frames 10 and 35 are his left hand while it is out of frame.
- Style check (style/compare_reference.py) on one_in_a_million_final_v3.mp4: OUT OF RANGE 4 (full) / 5 (first 4 s), vs 3 / 6 for v2. Detected cuts in the first 4 s down from 2 to 1: the 1.0 s "cut" is the background sweeping as the camera circles close around his head (no jump; he stays in frame every frame). Sideways speed in the first 4 s is still above the reference.
- Loudness -9.3 LUFS integrated (same as v1 and v2).
