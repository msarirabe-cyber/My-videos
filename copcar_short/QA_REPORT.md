# copcar_short - QA report (UPDATES 2026-11-29 mandatory scans)

Scene = commit d75af23 (what the final was rendered from). Every frame 1-498 unless noted.

| Scan | Frames checked | Failures | Result | Detail |
|---|---|---|---|---|
| 1 Shaking / jitter (head, spine, shoulders, hands, camera) | 498 | 269 | FAIL | after Gaussian smoothing of all mocap; worst Officer.RightHand: 14.88 mm/f2, 9.59 deg/f2 max |
| 2 Heights (1.75-1.82 m, within 10 cm) | 2 | 0 | PASS | Idiot 1.78 m, Officer 1.78 m |
| 3 Seat: head >= 5 cm from roof/frame, pelvis on seat 0-3 mm | 120 | 19 | FAIL | min head clearance 0.0 cm, pelvis-to-seat 0.5..85.8 mm; fails at frames 194-276 (getting up) |
| 4 Joint limits (elbow 150, knee 145, wrist 80 deg) | 498 | 170 | FAIL | Idiot.LeftElbow max 155.8 (4 f); Idiot.RightElbow max 151.0 (2 f); Idiot.RightWrist max 93.2 (52 f); Officer.LeftWrist max 86.1 (112 f) |
| 5 Intersections: idiot x sedan | 498 | 21 | FAIL | worst 77 triangle pairs |
| 5 Intersections: idiot body x own clothes | 498 | 498 | FAIL | worst 532 triangle pairs |
| 5 Intersections: idiot x door | 498 | 16 | FAIL | worst 720 triangle pairs |
| 5 Intersections: officer x interior | 498 | 152 | FAIL | worst 378 triangle pairs |
| 5 Intersections: officer body x own clothes | 498 | 344 | FAIL | worst 548 triangle pairs |
| 5 Intersections: officer x car body | 498 | 30 | FAIL | worst 295 triangle pairs |
| 5 Intersections: officer x door | 498 | 9 | FAIL | worst 745 triangle pairs |
| 5 Intersections: idiot x car body | 498 | 7 | FAIL | worst 61 triangle pairs |
| 5 Intersections: idiot x officer | 498 | 44 | FAIL | worst 989 triangle pairs |
| 6 Hand contact: idiot R hand on the sedan handle (0-3 mm) | 25 | 4 | FAIL | largest gap 9.8 mm |
| 6 Hand contact: idiot R hand on the grey car handle (0-3 mm) | 12 | 3 | FAIL | largest gap 58.8 mm |
| 6 Hand contact: idiot R hand on the open door top (0-3 mm) | 97 | 97 | FAIL | largest gap 216.9 mm |
| 6 Hand contact: officer L hand gripping the wrists (0-3 mm) | 156 | 119 | FAIL | largest gap 125.9 mm |
| 6 Hand contact: officer R hand on the cuffs / upper arm (0-3 mm) | 151 | 117 | FAIL | largest gap 105.9 mm |
| 8 Face: idiot disappointed at 1.4 s | 1 | 0 | PASS | mouthFrownLeft 0.55, browInnerUp 0.6 |
| 8 Face: idiot grin at 3.7 s | 1 | 0 | PASS | mouthSmileLeft 0.5 |
| 8 Face: idiot shock at 6.5 s | 1 | 0 | PASS | eyeWideLeft 0.5, jawOpen 0.22 |
| 8 Face: idiot defeated at 12.0 s | 1 | 0 | PASS | mouthFrownLeft 0.5 |
| 8 Face: officer warm smile at 6.8 s | 1 | 0 | PASS | mouthSmileLeft 0.85, cheekSquintLeft 0.55 |
| 7 Feet: not below the street (> 1 cm) | 498 | 21 | FAIL | Idiot lowest -5.47 cm; Officer lowest 19.5 cm |

**18 scan(s) FAIL** - see notes.

Notes:
- Officer wave = CMU mocap 141_16 (wave_hello) on the right shoulder/arm/forearm/wrist only; the rest of his body stays on the seated clip.
- Wave check (frames 155-262, per body part): the waving arm/hand has NO contact with the roof, headrest, door frame or wheel. The officer-x-interior hits in those frames are the trouser thigh pressing a few mm into the seat cushion (hidden below frame); later hits are the legs/shoes while he climbs out.
- Jitter on feet/forearms during walking steps is normal stepping acceleration, not shake; only head/spine/shoulders/hands/camera are scored.
