# Scene 13 - QA scans (scripts/qa34.py on every frame of every shot, aggregated by scripts1215/qa_report13.py)
Every shot was saved in MODE blend (scripts1215/scene13.py) and scanned frame by frame. Fixes made after the first scan:
- 1a/1d: the operator stood 2-3 cm into the console desk edge (all frames) -> moved him 6 cm back.
- 4: man 2's magnifier arm touched man 1 from f343 (up to 5 cm) -> man 2 moved 9 cm away.
- 4: fingertip 3.8 cm short of the switch (the end bone overshoots the mesh tip) -> target corrected; mesh tip now 0.6 cm from the toggle face (measured on the evaluated mesh).

- 4 (coordinator note): the ending camera cut man 1's head off -> pulled back/raised (end at 0.95,-0.42,1.5 looking at the switch-head midpoint, lens 22); pointing thumb curled 30 -> 65 deg so it rests on the middle finger. Shot 4 re-rendered (ps1 + final) and re-scanned: no new failures.

Remaining items and why they are accepted:
- 1c DONUT vs controller (0.8-1.1 cm, f64-65, f86-87): the donut at his mouth during the bite (intended contact).
- 1d CONSOLE desk/top (0.9-1.0 cm, f99-100): his hand brushes onto the desk top for 2 frames as the clip starts.
- 1d DIV_T3_16_PERRONE_01 (24.8 cm, f110-113): FALSE POSITIVE. That object is the whole power-plant building mesh; the "depth" equals the gap between his raised hand (top vertex z 6.056) and the single-sided booth ceiling (6.297, raycast). A nearest-surface check finds 0 body vertices behind any face of it.
- Acceleration spikes are info only (fast real hand moves of the mocap: banana mashing, head scratch, hands on hips); the shake scan (the real jitter test) is 0.

Contacts, grips and intersections are measured on the animated geometry before the PS1 look snaps vertices to its 6 mm grid (a render style; at 480x270 a 6 mm step is under one pixel on a hand).

| Scan | Frames checked | Failures |
|---|---|---|
| 1a Shaking (head/spine/shoulders/hands: back-and-forth-back, 2 acceleration flips in a row, each > 2 mm or > 2 deg) | 493 | 0 |
| 1b Acceleration spikes (> 2 mm / 2 deg off a 1.5-frame smooth; fast real moves, listed for review) | 493 | 851 (info) |
| 2 Heights (adults 1.65-1.90 m) | 12 characters | 0 |
| 4 Joint limits (elbow/knee backward, wrist > 85 deg) | 493 | 0 |
| 5 Intersections (body vs bodies/props/set > 1 mm) | 493 | 18 |
| 6 Hands holding things (gap 0-3 mm) | 493 | 0 |
| 7 Feet (sinking > 1 cm / planted foot sliding > 1 cm) | 493 | 0 |
| 8 Spacing between characters >= 15 cm (except intended touch) | 493 | 0 |

### Per shot (failures)

| Shot | Frames | Shake | Accel (info) | Height | Joints | Intersect | Grips | Feet | Spacing |
|---|---|---|---|---|---|---|---|---|---|
| s13.1a | 1-31 | 0 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| s13.1b | 32-53 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| s13.1c | 54-87 | 0 | 34 | 0 | 0 | 4 | 0 | 0 | 0 |
| s13.1d | 88-157 | 0 | 126 | 0 | 0 | 14 | 0 | 0 | 0 |
| s13.2 | 158-231 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| s13.3 | 232-269 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| s13.4 | 270-372 | 0 | 105 | 0 | 0 | 0 | 0 | 0 | 0 |
| s13.5 | 373-493 | 0 | 576 | 0 | 0 | 0 | 0 | 0 | 0 |

### Heights (m)

- operator (s13.1a): 1.768
- water_worker (s13.1b): 1.755
- controller (s13.1c): 1.742
- operator (s13.1d): 1.839
- switch_1 (s13.4): 1.771
- switch_2 (s13.4): 1.832
- switch_3 (s13.4): 1.804
- sun_a (s13.5): 1.777
- sun_b (s13.5): 1.810
- sun_reach (s13.5): 1.762
- sun_c (s13.5): 1.809
- argue_b (s13.5): 1.760

### Details

- s13.1a operator accel spike LeftHand: 10 frames, max 3.7 mm / 0.02 deg, e.g. [3, 4, 5, 6, 9]
- s13.1a grip operator Left: gap 0.12-0.12 cm over 31 frames, 0 over 3 mm []
- s13.1b grip water_worker Right: gap 0.12-0.12 cm over 22 frames, 0 over 3 mm []
- s13.1c controller accel spike LeftHand: 27 frames, max 11.9 mm / 2.75 deg, e.g. [57, 58, 59, 60, 61]
- s13.1c controller accel spike RightHand: 7 frames, max 3.9 mm / 0.89 deg, e.g. [79, 80, 81, 82, 83]
- s13.1c intersection controller <- DONUT: 4 frames, max 1.1 cm, e.g. [[64, 0.8], [65, 0.8], [86, 1.1], [87, 1.1]]
- s13.1c grip controller Left: gap 0.00-0.17 cm over 33 frames, 0 over 3 mm []
- s13.1d operator accel spike Head: 8 frames, max 2.2 mm / 2.25 deg, e.g. [99, 138, 139, 144, 145]
- s13.1d operator accel spike RightArm: 5 frames, max 1.5 mm / 2.68 deg, e.g. [148, 149, 150, 151, 154]
- s13.1d operator accel spike LeftHand: 55 frames, max 41.0 mm / 4.11 deg, e.g. [95, 96, 97, 98, 99]
- s13.1d operator accel spike RightHand: 58 frames, max 43.1 mm / 4.90 deg, e.g. [95, 96, 97, 98, 99]
- s13.1d intersection operator <- CONSOLE_desk: 1 frames, max 0.9 cm, e.g. [[99, 0.9]]
- s13.1d intersection operator <- CONSOLE_top: 1 frames, max 1.0 cm, e.g. [[100, 1.0]]
- s13.1d intersection operator <- DIV_T3_16_PERRONE_01: 12 frames, max 24.8 cm, e.g. [[110, 24.8], [111, 24.5], [112, 24.5], [113, 24.8]]
- s13.4 switch_1 accel spike LeftHand: 7 frames, max 2.7 mm / 1.23 deg, e.g. [348, 349, 350, 351, 352]
- s13.4 switch_1 accel spike RightHand: 2 frames, max 2.1 mm / 0.22 deg, e.g. [366, 367]
- s13.4 switch_2 accel spike LeftArm: 10 frames, max 1.7 mm / 2.57 deg, e.g. [307, 308, 309, 313, 314]
- s13.4 switch_2 accel spike RightHand: 29 frames, max 9.0 mm / 2.82 deg, e.g. [310, 311, 312, 313, 314]
- s13.4 switch_3 accel spike Neck: 3 frames, max 2.2 mm / 0.62 deg, e.g. [303, 304, 305]
- s13.4 switch_3 accel spike LeftHand: 54 frames, max 10.8 mm / 1.61 deg, e.g. [277, 278, 279, 280, 284]
- s13.4 grip switch_2 Left: gap 0.01-0.15 cm over 103 frames, 0 over 3 mm []
- s13.4 grip switch_3 Right: gap 0.12-0.12 cm over 103 frames, 0 over 3 mm []
- s13.5 sun_a accel spike Head: 3 frames, max 2.3 mm / 2.27 deg, e.g. [455, 456, 457]
- s13.5 sun_a accel spike Neck: 3 frames, max 2.4 mm / 1.76 deg, e.g. [455, 456, 457]
- s13.5 sun_a accel spike LeftArm: 6 frames, max 4.2 mm / 1.86 deg, e.g. [451, 456, 457, 458, 459]
- s13.5 sun_a accel spike RightArm: 8 frames, max 2.8 mm / 2.10 deg, e.g. [449, 452, 453, 454, 455]
- s13.5 sun_a accel spike LeftHand: 28 frames, max 23.8 mm / 3.61 deg, e.g. [446, 447, 448, 449, 450]
- s13.5 sun_a accel spike RightHand: 24 frames, max 20.3 mm / 3.78 deg, e.g. [444, 445, 446, 447, 448]
- s13.5 sun_b accel spike Head: 13 frames, max 2.5 mm / 3.34 deg, e.g. [449, 450, 451, 452, 453]
- s13.5 sun_b accel spike Neck: 10 frames, max 3.3 mm / 2.66 deg, e.g. [448, 449, 450, 451, 452]
- s13.5 sun_b accel spike Spine2: 2 frames, max 2.0 mm / 0.96 deg, e.g. [450, 451]
- s13.5 sun_b accel spike LeftArm: 9 frames, max 3.5 mm / 2.71 deg, e.g. [452, 453, 456, 457, 458]
- s13.5 sun_b accel spike RightArm: 11 frames, max 4.3 mm / 2.58 deg, e.g. [448, 449, 450, 451, 452]
- s13.5 sun_b accel spike LeftHand: 53 frames, max 30.1 mm / 3.69 deg, e.g. [426, 427, 428, 429, 433]
- s13.5 sun_b accel spike RightHand: 48 frames, max 25.7 mm / 4.20 deg, e.g. [425, 426, 427, 428, 429]
- s13.5 sun_reach accel spike Head: 4 frames, max 1.6 mm / 3.06 deg, e.g. [458, 459, 460, 461]
- s13.5 sun_reach accel spike Neck: 3 frames, max 1.8 mm / 2.34 deg, e.g. [459, 460, 461]
- s13.5 sun_reach accel spike LeftArm: 9 frames, max 4.0 mm / 2.44 deg, e.g. [455, 456, 458, 459, 460]
- s13.5 sun_reach accel spike RightArm: 15 frames, max 2.5 mm / 4.91 deg, e.g. [449, 450, 451, 452, 453]
- s13.5 sun_reach accel spike LeftHand: 35 frames, max 24.5 mm / 3.69 deg, e.g. [418, 419, 420, 421, 422]
- s13.5 sun_reach accel spike RightHand: 34 frames, max 44.5 mm / 6.92 deg, e.g. [418, 419, 420, 421, 422]
- s13.5 sun_c accel spike Head: 8 frames, max 2.6 mm / 3.40 deg, e.g. [454, 455, 456, 460, 461]
- s13.5 sun_c accel spike Neck: 5 frames, max 2.7 mm / 2.58 deg, e.g. [460, 461, 462, 463, 464]
- s13.5 sun_c accel spike LeftArm: 9 frames, max 4.3 mm / 1.65 deg, e.g. [455, 456, 457, 458, 462]
- s13.5 sun_c accel spike RightArm: 4 frames, max 2.4 mm / 1.69 deg, e.g. [460, 465, 466, 467]
- s13.5 sun_c accel spike LeftHand: 44 frames, max 24.4 mm / 3.38 deg, e.g. [401, 402, 403, 404, 405]
- s13.5 sun_c accel spike RightHand: 40 frames, max 18.2 mm / 2.45 deg, e.g. [401, 402, 403, 404, 405]
- s13.5 argue_b accel spike Head: 5 frames, max 3.1 mm / 2.44 deg, e.g. [462, 463, 464, 465, 466]
- s13.5 argue_b accel spike Neck: 5 frames, max 3.1 mm / 1.92 deg, e.g. [462, 463, 464, 465, 466]
- s13.5 argue_b accel spike Spine2: 1 frames, max 2.1 mm / 0.93 deg, e.g. [464]
- s13.5 argue_b accel spike LeftArm: 9 frames, max 4.5 mm / 1.85 deg, e.g. [457, 458, 459, 463, 464]
- s13.5 argue_b accel spike RightArm: 7 frames, max 3.0 mm / 1.64 deg, e.g. [460, 461, 462, 463, 467]
- s13.5 argue_b accel spike LeftHand: 63 frames, max 23.4 mm / 3.74 deg, e.g. [384, 385, 386, 387, 388]
- s13.5 argue_b accel spike RightHand: 58 frames, max 23.4 mm / 4.27 deg, e.g. [384, 385, 386, 387, 388]
