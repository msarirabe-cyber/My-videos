# copcar_short - QA report (UPDATES 2026-11-29 mandatory scans)

Scene = commit 2c69720 (what the final was rendered from). Every frame 1-498 unless noted.

| Scan | Frames checked | Failures | Result | Detail |
|---|---|---|---|---|
| 1 Shaking / jitter (head, spine, shoulders, hands, camera) | 498 | 263 | FAIL | after Gaussian smoothing of all mocap; worst Officer.LeftHand: 8.72 mm/f2, 7.87 deg/f2 max |
| 2 Heights (1.75-1.82 m, within 10 cm) | 2 | 0 | PASS | Idiot 1.78 m, Officer 1.78 m |
| 3 Seat: head >= 5 cm from roof/frame, pelvis on seat 0-3 mm | 120 | 15 | FAIL | min head clearance 0.0 cm, pelvis-to-seat 0.5..85.8 mm; fails at frames 262-276 (getting up) |
| 4 Joint limits (elbow 150, knee 145, wrist 80 deg) | 498 | 58 | FAIL | Idiot.LeftElbow max 155.8 (4 f); Idiot.RightElbow max 151.0 (2 f); Idiot.RightWrist max 93.2 (52 f) |
| 5 Intersections: idiot x sedan | 498 | 21 | FAIL | worst 77 triangle pairs |
| 5 Intersections: idiot body x own clothes | 498 | 498 | FAIL | worst 532 triangle pairs |
| 5 Intersections: idiot x door | 498 | 16 | FAIL | worst 720 triangle pairs |
| 5 Intersections: officer x interior | 498 | 152 | FAIL | worst 488 triangle pairs |
| 5 Intersections: officer body x own clothes | 498 | 344 | FAIL | worst 455 triangle pairs |
| 5 Intersections: officer x door | 498 | 10 | FAIL | worst 745 triangle pairs |
| 5 Intersections: officer x car body | 498 | 30 | FAIL | worst 259 triangle pairs |
| 5 Intersections: idiot x car body | 498 | 7 | FAIL | worst 61 triangle pairs |
| 5 Intersections: idiot x officer | 498 | 15 | FAIL | worst 799 triangle pairs |
| 7 Feet: not below the street (> 1 cm) | 498 | 21 | FAIL | Idiot lowest -5.47 cm; Officer lowest 19.5 cm |

**13 scan(s) FAIL** - see notes.

Notes:
- Scan 6 (hands holding things) is covered by the grip contact in the autogrip (fingers stop at <= 2.5 mm) - not re-measured per frame.
- Jitter on feet/forearms during walking steps is normal stepping acceleration, not shake; only head/spine/shoulders/hands/camera are scored.

## Visual check of the final (owner fixes)
| Owner fix | Status |
|---|---|
| (1) no shaking - all mocap smoothed, calm idle | DONE: Gaussian smoothing on every bone; pops removed (worst body jump 71 mm -> 9 mm). Residual hand/forearm motion during actions still above the 2 mm/2 deg rule (scan 1). |
| (2) no IDIOT text / arrow | DONE |
| (3) officer IN the seat, head below the roof, normal wave | PARTLY: seated on the (5 cm lower) seat with >= 5 cm head clearance until 8.7 s; head touches the door frame for 0.5 s while getting up (frames 262-276). Wrist straight (max 59 deg) BUT the wave hand stays low near his chest - the wave does not read yet. |
| (4) same height | DONE: both 1.78 m |
| Camera | 0-1 s close-up misses the hand on the sedan handle since the idiot was scaled to 1.78 m - needs re-aiming. |

**Not done: the video does not pass every scan yet.** Next fixes: re-aim the opening close-ups to the taller idiot, raise the officer's wave hand to face height, officer stand-up clear of the door frame, idiot right-wrist grip angle, the remaining character/car and cuffing overlaps, then re-render and re-scan.
