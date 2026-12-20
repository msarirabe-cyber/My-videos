# Reference opening: "How To Escape A Gorilla Exhibit" (repo root, commit 022e6a1)

Video: 720x1280, 29.97 fps, 31.4 s, 940 frames. The fall + get-up is frames 0-79 (0.00-2.64 s).
Camera numbers come from optical-flow tracking of the background (camera_motion_per_frame.txt:
scale %/frame = push(+)/pull(-), rot = camera roll deg/frame, dx/dy = slide in % of frame per frame).
Key frames: key_frames/ (named by frame and time). Every frame: contact_sheets/.

Captions in the reference: "If you fall" (f2-27), "into a gorilla exhibit" (f28-71), "you might try to" (f72-104).
So the fall covers ~0.9 s of voice and the lying + get-up covers ~1.5 s.

## Phase A - the drop (f0-11, 0.00-0.37 s)
- Body: already falling at frame 0 (no build-up). Falling BACK first, body nearly upright and tilted
  back ~20 deg, face up toward the camera, mouth open in shock. Both arms thrown straight up over the
  head, hands open, fingers spread. Legs hang straight, slightly apart, feet below.
- f3-11: arms flail outward (left arm swings out to the side to ~90 deg, right stays up),
  right knee starts lifting, body rotates a little to his left as he drops.
- Camera: ABOVE him, looking down along his body, falling with him (he stays big in frame).
  Background (enclosure wall on the right, moat/water and grass far below) grows +4-5 %/frame (f3-5),
  so the camera dives with him. Camera ROLLS clockwise ~3 deg/frame for f1-5 (~18 deg total), then the
  roll eases out by f8. Wall slides out of frame left-to-right.
- Motion blur on the ground (we keep motion blur OFF).

## Phase B - impact and flailing on the back (f12-27, 0.40-0.90 s)
- ~f12: he hits the grassy slope on his BACK/butt. Legs up: right knee bent high toward the chest,
  left leg straight out; arms spread wide.
- f13-27: on his back, legs "bicycling" (knees alternately pulled up), right arm reaching straight up,
  left arm out to the side, head lifted slightly looking up toward camera, shocked face.
- Camera: f9-14 PULLS BACK/up (-3 %/frame) so he shrinks to ~1/3 of frame height (top-down, slight
  angle; rocks at the top of frame). f15-21 a counter-roll the other way (-3 deg/frame easing to -1)
  plus a slide. f22-28 accelerates back DOWN toward him (+2 -> +10 %/frame) = dive-in.

## Phase C - transition (f28-33, 0.93-1.10 s)
- Fast spin/zoom-blur whip (camera rolls and dives) from the top-down view to ground level behind his
  head. 6 frames. (Our rules: no blur - use a clean eased glide instead: dive down and swing round to
  behind his head in ~0.6 s, or a foreground wipe through the grass.)

## Phase D - lying, low behind his head (f34-42, 1.13-1.40 s)
- Body: flat on his back, head nearest the camera, arms spread out to the sides (right hand open on
  the grass), legs toward the gorillas. Small head lift.
- Camera: on the ground right behind/above his head, lens ~30 cm high, looking past him at 3 gorillas
  ~6-8 m away by the fence. Almost still (0-0.2 %/frame) - only 0.3 s.
- Focus: on his head, gorillas soft; focus racks to the gorillas over f44-58 (they're sharp by f55).

## Phase E - the get-up (f43-79, 1.43-2.64 s)
- f43-50: SIT-UP. He curls straight up from his back (a crunch, not a roll), right shoulder leading a
  little; the torso rises into the bottom of frame and fills it (shirt blurred close to lens). Right
  hand pushes on the grass beside his hip.
- f50-62: torso upright, sitting/crouched on his heels, head comes into the lower third, back to camera,
  shoulders hunched, arms slightly out from the body.
- f62-71: on his feet in a low crouch, head rising, facing the gorillas.
- f72-79: stands up fully (knees straighten), arms a little out from the sides, hands open.
- Camera: slow creep forward and up (+0.3-0.8 %/frame push, slight rise) f43-72 while racking focus to
  the gorillas; f72-78 cranes up fast with him as he stands (dy -1 -> -6 %/frame, eased in), ending in
  an over-shoulder view of him + gorillas (f79).
- f80-89: whip-orbit round to the front of his face (shock close-up). This is past the opening.

## Gorillas in the opening
- 3 gorillas in a loose line by the fence (left one crouched on knuckles, middle one big silverback
  side-on walking, right one standing upright facing camera). They stay mostly still / slow.

## Lighting
- Drop (A/B): softer, warmer, shaded light (he's in the shade of the enclosure wall), green-brown
  grass, dark rocks.
- Ground level (D/E): bright clear daylight, blue sky, sun high from front-right, soft shadows, a
  hanging tree branch frames the top of the shot. One base look (daylight).

## Timing summary
| phase | frames | seconds | what |
|---|---|---|---|
| A drop | 0-11 | 0.00-0.37 | falling back, arms up, camera dives with him + rolls |
| B land + flail | 12-27 | 0.40-0.90 | on his back, legs kicking, camera pulls up then dives |
| C transition | 28-33 | 0.93-1.10 | spin to ground level (we: clean glide) |
| D lying | 34-42 | 1.13-1.40 | low behind his head, gorillas ahead |
| E get-up | 43-79 | 1.43-2.64 | sit-up -> crouch -> stand, camera creeps then cranes up |

## How to recreate it in our pipeline (proposal)
- Drop + landing: repo clip `fall_rug_pull` (CMU 90_18: falls backward onto his back, arms fly up,
  0.5-1.2 s) with a gravity drop (~2 m) added to the root so he starts in the air off the railing,
  then lands on his back on the grass. Leg kicks after landing: tail of the same clip; add a short
  CMU flail if it's too still. Must be tested at the stills/preview stage.
- Get-up: CMU 140_09 "Get Up From Ground Laying on Back" (not yet in the repo; downloaded here as
  mocap_candidates/140_09_30.bvh, 30 fps). It does the same sit-up -> crouch -> stand as the
  reference. Lying 0-1.4 s, sit-up 1.4-2.4 s, crouch 2.4-4.2 s, standing 4.7 s. The reference gets up
  in ~1.3 s, the clip in ~3.2 s, so play it ~1.7x (panicked scramble) and give the beat ~1.9 s.
  140_08 is a backup (same move, slightly slower). Add the chosen one to mocap/clips + clips.csv.
- Repo get_up_from_floor_2 (111_08) is too slow (10 s, rolls onto hands and knees) - not a match.
