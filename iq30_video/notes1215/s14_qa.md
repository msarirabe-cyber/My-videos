# Scene 14 "night" - QA scans

Scans: `scripts/qa34.py` on every frame of every shot with people (1b, 2, 3, 4a, 4b = frames 56-409; 1a is the planet only, no people).
Table: `scripts1215/s14_qa_report.py` (a copy of `scripts1011/qa_report1011.py` that reads the s14 folders).
Heights under 1.2 m were measured while the person sits, so they are skipped (every standing adult in 4a is 1.65-1.90 m).

## Fixed after the first scan

- Shot 2: the talking pairs were 3-6 cm apart and red's body went into blue's (2 cm). The pairs now sit 1.74 m apart, facing each other (headings -140 / -40).
- Shot 2: the bites hung 1.7-4 cm off the fingers. Now a pinch pose places the bite, `snug()` slides it onto the finger pads, and the fingers re-close on it every frame for the first 12 frames. Gap now 1.5 mm, with 2 frames at 4-5 mm.
- Shot 2: the picking hand touching its own bowl (3 mm) is now an allowed contact.
- 4a: the friends were behind the pair and overlapping. They now stand beside the pair, facing the handshake.
  - The hand-on-shoulder direction is mirrored to match.
  - The wrist went past 85 deg (159 deg) before; it is now inside the limits.
  - The hand now sits 0-2 mm on the shoulder, measured as a grip.
- 4b: the sitters were 5-13 cm apart and overlapped by 2-3 cm. They are now spaced 0.9 m apart.
  - The camera now ends wider, so no head is cut off.

## Current results

| Scan | Frames checked | Failures |
|---|---|---|
| 1a Shaking (head/spine/shoulders/hands: back-and-forth-back, 2 acceleration flips in a row, each > 2 mm or > 2 deg) | 354 | 0 |
| 1b Acceleration spikes (> 2 mm / 2 deg off a 1.5-frame smooth; fast real moves, listed for review) | 354 | 526 (info) |
| 2 Heights (adults 1.65-1.90 m) | 27 characters | 0 |
| 4 Joint limits (elbow/knee backward, wrist > 85 deg) | 354 | 0 |
| 5 Intersections (body vs bodies/props/set > 1 mm) | 354 | 0 |
| 6 Hands holding things (gap 0-3 mm) | 354 | 2 |
| 7 Feet (sinking > 1 cm / planted foot sliding > 1 cm) | 354 | 1 |
| 8 Spacing between characters >= 15 cm (except intended touch) | 354 | 0 |

Still open (small):
- Shot 2, night_purple: one frame (96) where a foot sinks just over 1 cm while he leans to the bowl.
- Shot 2, night_purple: the bite is 4-5 mm off the fingers on frames 108-109. Both are under one pixel at 960x540.

### Per shot (failures)

| Shot | Frames | Shake | Accel (info) | Height | Joints | Intersect | Grips | Feet | Spacing |
|---|---|---|---|---|---|---|---|---|---|
| s14.1b | 56-82 | 0 | 23 | 0 | 0 | 0 | 0 | 0 | 0 |
| s14.2 | 83-182 | 0 | 207 | 0 | 0 | 0 | 2 | 1 | 0 |
| s14.3 | 183-264 | 0 | 26 | 0 | 0 | 0 | 0 | 0 | 0 |
| s14.4a | 265-334 | 0 | 244 | 0 | 0 | 0 | 0 | 0 | 0 |
| s14.4b | 335-409 | 0 | 26 | 0 | 0 | 0 | 0 | 0 | 0 |

### Heights (m)

- night_purple (s14.1b): 0.771
- night_black (s14.1b): 0.839
- night_red (s14.1b): 0.788
- night_blue (s14.1b): 0.899
- night_green (s14.1b): 0.925
- night_navy (s14.1b): 0.789
- night_dark (s14.1b): 0.821
- night_teal (s14.1b): 0.787
- night_purple (s14.2): 0.793
- night_black (s14.2): 0.845
- night_red (s14.2): 0.788
- night_blue (s14.2): 0.906
- night_green (s14.2): 0.925
- night_navy (s14.2): 0.774
- night_dark (s14.2): 0.838
- night_teal (s14.2): 0.787
- night_red (s14.3): 0.774
- night_green (s14.3): 0.938
- night_navy (s14.3): 0.777
- night_dark (s14.3): 0.843
- argue_a (s14.4a): 1.815
- argue_b (s14.4a): 1.791
- friend_b (s14.4a): 1.820
- friend_a (s14.4a): 1.821
- night_purple (s14.4b): 0.787
- night_red (s14.4b): 0.770
- night_green (s14.4b): 0.900

### Details

- s14.1b night_purple accel spike RightHand: 11 frames, max 4.8 mm / 0.73 deg, e.g. [71, 72, 73, 74, 75]
- s14.1b night_black accel spike RightHand: 12 frames, max 6.2 mm / 0.80 deg, e.g. [70, 71, 72, 73, 74]
- s14.2 night_purple accel spike RightArm: 7 frames, max 0.7 mm / 2.34 deg, e.g. [92, 93, 94, 96, 97]
- s14.2 night_purple accel spike RightHand: 56 frames, max 20.1 mm / 1.53 deg, e.g. [88, 89, 90, 91, 92]
- s14.2 night_purple sinks > 1 cm on frames [96]
- s14.2 night_black accel spike RightArm: 5 frames, max 0.7 mm / 2.22 deg, e.g. [95, 96, 99, 100, 101]
- s14.2 night_black accel spike RightHand: 52 frames, max 20.9 mm / 1.20 deg, e.g. [91, 92, 93, 94, 95]
- s14.2 night_blue accel spike RightHand: 20 frames, max 10.4 mm / 0.81 deg, e.g. [162, 163, 164, 165, 166]
- s14.2 night_green accel spike RightHand: 8 frames, max 5.9 mm / 0.61 deg, e.g. [174, 175, 176, 177, 178]
- s14.2 night_navy accel spike RightHand: 30 frames, max 7.7 mm / 1.10 deg, e.g. [139, 140, 141, 142, 143]
- s14.2 night_dark accel spike RightHand: 29 frames, max 8.0 mm / 0.94 deg, e.g. [151, 152, 153, 154, 155]
- s14.2 grip night_purple Right: gap 0.14-0.54 cm over 28 frames, 2 over 3 mm [[108, 0.44], [109, 0.54]]
- s14.2 grip night_black Right: gap 0.15-0.15 cm over 39 frames, 0 over 3 mm []
- s14.3 night_navy accel spike RightHand: 3 frames, max 3.1 mm / 0.29 deg, e.g. [261, 262, 263]
- s14.3 night_dark accel spike RightHand: 23 frames, max 7.9 mm / 0.83 deg, e.g. [241, 242, 243, 244, 245]
- s14.4a argue_a accel spike RightArm: 2 frames, max 2.2 mm / 1.99 deg, e.g. [316, 317]
- s14.4a argue_a accel spike LeftHand: 35 frames, max 15.8 mm / 1.90 deg, e.g. [271, 272, 273, 278, 279]
- s14.4a argue_a accel spike RightHand: 34 frames, max 19.8 mm / 4.97 deg, e.g. [279, 280, 281, 282, 283]
- s14.4a argue_b accel spike Head: 1 frames, max 1.4 mm / 2.03 deg, e.g. [285]
- s14.4a argue_b accel spike LeftArm: 6 frames, max 2.9 mm / 2.35 deg, e.g. [273, 274, 283, 284, 285]
- s14.4a argue_b accel spike RightArm: 21 frames, max 3.3 mm / 5.49 deg, e.g. [268, 269, 270, 271, 272]
- s14.4a argue_b accel spike LeftHand: 39 frames, max 12.3 mm / 2.00 deg, e.g. [266, 267, 268, 269, 270]
- s14.4a argue_b accel spike RightHand: 45 frames, max 40.8 mm / 5.47 deg, e.g. [266, 267, 268, 269, 270]
- s14.4a friend_b accel spike LeftHand: 10 frames, max 4.2 mm / 1.57 deg, e.g. [320, 321, 322, 323, 327]
- s14.4a friend_b accel spike RightHand: 11 frames, max 4.4 mm / 1.03 deg, e.g. [319, 320, 321, 322, 323]
- s14.4a friend_a accel spike Neck: 2 frames, max 2.0 mm / 0.63 deg, e.g. [298, 299]
- s14.4a friend_a accel spike LeftArm: 3 frames, max 1.7 mm / 2.38 deg, e.g. [268, 269, 270]
- s14.4a friend_a accel spike LeftHand: 14 frames, max 28.4 mm / 2.88 deg, e.g. [266, 267, 268, 269, 270]
- s14.4a friend_a accel spike RightHand: 21 frames, max 4.7 mm / 2.78 deg, e.g. [281, 282, 283, 284, 285]
- s14.4a grip friend_a Left: gap 0.00-0.22 cm over 60 frames, 0 over 3 mm []
- s14.4b night_green accel spike RightHand: 26 frames, max 10.4 mm / 1.15 deg, e.g. [383, 384, 385, 386, 387]

## Final render (EEVEE, MODE final 960x540, then nearest-neighbour scale to 1920x1080, crf 18, yuv420p, 24 fps)
- Time per shot: 1a 695 s, 1b 393 s, 2 2080 s, 3 1824 s, 4a 1092 s, 4b 963 s. Total 7047 s (about 1 h 57 min, about 17 s per frame).
- Cycles at 12 samples was 16.9 s per frame against EEVEE's 20.3 s, but it came out darker, so EEVEE was kept (`ENGINE14=CYCLES` switches to Cycles).
- Contact sheets `review1215/s14_sheet_01..14.jpg` show every final frame. Close-ups are in `review1215/s14_closeups/`: the eater's hand at the bowl, the handshake, and the hand on the shoulder.
- Output: `outputs/scene14_final_1080p.mp4`, 17.04 s, 409 frames, with the voice, sound effects and music from `audio/make_scene14_audio.py`.
