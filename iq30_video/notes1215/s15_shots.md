# Scene 15 "The next morning" (the end): shot list

- Voice: scene15_morning_voice.mp3, 26.51 s. Speech ends at 26.32 s; the scene is 27.30 s (656 frames at 24 fps). Hard cuts.
- Whisper is blocked here. The phrase times below come from silence detection on the voice and are checked against the plan:
  - 0-3.93 "At 6 AM ... smart again"
  - 4.52-5.28 "They look around,"
  - 5.83-7.11 "cars on sidewalks,"
  - 7.48-9.12 "a man wearing a traffic cone,"
  - 9.65-12.02 "a bowl of toe fungus on every table."
  - 12.61-14.39 "And everyone has the same thought:"
  - 15.14-16.50 "What did I do yesterday?"
  - 17.22-18.45 "Everyone's back to normal,"
  - 18.94-19.84 "except one guy."
  - 20.39-22.84 "He's still brushing ... brown paste,"
  - 23.34-26.32 "because for him, yesterday was a normal day."
- The raccoon-chef and bank-teller lines are not in the recording, so they are not shown.

| # | Time | FOCUS | Move (inside the shot) | Start -> end framing |
|---|---|---|---|---|
| 1a | 0.00-1.60 | the town waking (night -> dawn light comes up) | slow crane up | low street level, dark blue -> raised view of the street in warm dawn light |
| 1b | 1.60-4.20 | the man waking up: sits up in bed, stretches, opens clear eyes (~3.55) | slow push-in to his face | medium on the bed -> close on his face |
| 2 | 4.20-5.80 | what he sees: his head turns to the window (eyes, then head) | reveal pan from his face out of the window down to the street | close on his face -> the street below |
| 3a | 5.80-7.25 | the cars: one nose-deep in a hedge, others up on the sidewalk | slow pull-back | medium on the car in the hedge -> wide on the sidewalk cars |
| 3b | 7.25-9.40 | the cone man strolling; a man at a shop front stares at him, then pats his own head | side tracking, level with him | medium profile, holds pace with him |
| 4 | 9.40-12.60 | the toe-fungus bowls on every cafe table; diners pull their heads back in disgust | diagonal push along the tables | medium-wide on the tables -> close on one bowl |
| 5 | 12.60-17.00 | the realisation: hands go to heads; on "yesterday" (~15.8) the whole street stands frozen | close on one face, then pull back + crane up | close face -> high wide of the street |
| 6 | 17.00-19.80 | the one guy: commuters walk off to work; the camera lands on "You" grinning in his bathroom window (~19.2) | reveal pan + rise across the commuters | street-level medium wide -> his window, longer lens |
| 7a | 19.80-23.30 | the toothbrush: he dips it into the brown paste in the toilet, then brushes | slow side slide, rising with him | toilet bowl + brush -> his face brushing |
| 7b | 23.30-27.30 | his face: brushing, brown foam, a proud grin into the lens (~25.5) | slow push-in to the last frame | medium-close -> close |

- The moves alternate: crane / push / pan / pull / track / push-diagonal / pull+crane / pan+rise / slide / push.
- 7a slide -> 7b push. There is never the same move twice in a row.

## Revisions after the STEP-8 test sheets (2026-12-03)
- 2: orbit from his profile round behind his shoulder, then the eye follows his look OUT of the window to the
  buildings opposite (was: dived down to the floor / fire escape). His gaze target raised to window height.
- 3a: hedge car turned round (nose buried in the hedge, rear to camera) and moved 0.6 m deeper; hedge now has
  box-projected UVs + stronger leaf noise + bigger displacement (no flat green box).
- 6: the old window was hidden behind the shop awnings and the bathroom sat OUTSIDE the facade. Now: window on the
  upper floor (floor 6.2), hole cut with a boolean through the facade (outer face x 10.27) and through the
  building's fake interior, bevelled white window frame, bathroom 'You' room right behind it (window-side wall
  faces cut, a stray plant-pot piece of the bath kit hidden), 1 stray giant street-kit triangle pruned.
  Camera: low among the commuters looking at the shop fronts -> crane up + pan to the window, landing ~19.2 s,
  'You' grinning chest-up in the window with the toothbrush.
- Debug aid: env S15_DBGCAM="px,py,pz,lx,ly,lz,lens" fixes the camera (tests only, s15lib.make_cam).
- 2nd pass: 7b opens with the brush already at his mouth (continues 7a); feet pinned in 7a/7b (s15lib.pin_feet);
  6 crane look climbs the facade; s15lib patches ps1.wobble for negative-scale meshes (bathroom kit exploded).
