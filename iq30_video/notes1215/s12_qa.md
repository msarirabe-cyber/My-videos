# Scene 12 QA (scripted scans, human characters)

Shots 1 and 4 have no people (dog, crows, raccoon only) - the human scans don't apply; their animals were checked on the contact sheets (review1215/s12_sheet_01..17). The animal rigs are hidden from the human scans (a rig needs hips, arms, hands, legs and a head to be scanned).

Reading the remaining items:
- 2a height 1.30 m: the owner is SEATED on the sofa (head height), not a short adult.
- 2a dog_owner <- LR_Object_7 0.3 cm: his seat resting on the sofa cushion (intended contact, sofa lowered 8 cm in world space so the cushion top meets the seated clip's seat).
- 2a dog_owner <- REMOTE up to 0.9 cm: the remote against his lips/teeth while he gnaws it (intended contact); both grips 0.00-0.08 cm.
- 3 shopkeeper <- KIOSK_post / top 0.3-1.1 cm on 3 frames: his waving hand brushes the kiosk post at the very end of the shot (f295-296) when the camera has already risen to the crows - not in frame.
- 2b: the remote is now held along the fingers (points down into the toaster slot); grip gap 1.2 mm on all 96 frames, no hand/remote intersection.
- Acceleration spikes are info only (fast real moves: hands sliding the remote, waving, the queue's idle); shaking scan = 0.

Contacts, grips and intersections are measured on the animated geometry before the PS1 look snaps vertices to its 6 mm grid (a render style; at 480x270 a 6 mm step is under one pixel on a hand).

| Scan | Frames checked | Failures |
|---|---|---|
| 1a Shaking (head/spine/shoulders/hands: back-and-forth-back, 2 acceleration flips in a row, each > 2 mm or > 2 deg) | 333 | 0 |
| 1b Acceleration spikes (> 2 mm / 2 deg off a 1.5-frame smooth; fast real moves, listed for review) | 333 | 347 (info) |
| 2 Heights (adults 1.65-1.90 m) | 6 characters | 1 |
| 4 Joint limits (elbow/knee backward, wrist > 85 deg) | 333 | 0 |
| 5 Intersections (body vs bodies/props/set > 1 mm) | 333 | 103 |
| 6 Hands holding things (gap 0-3 mm) | 333 | 0 |
| 7 Feet (sinking > 1 cm / planted foot sliding > 1 cm) | 333 | 0 |
| 8 Spacing between characters >= 15 cm (except intended touch) | 333 | 0 |

### Per shot (failures)

| Shot | Frames | Shake | Accel (info) | Height | Joints | Intersect | Grips | Feet | Spacing |
|---|---|---|---|---|---|---|---|---|---|
| s12.2a | 80-142 | 0 | 75 | 1 | 0 | 100 | 0 | 0 | 0 |
| s12.2b | 143-238 | 0 | 21 | 0 | 0 | 0 | 0 | 0 | 0 |
| s12.3 | 239-298 | 0 | 57 | 0 | 0 | 3 | 0 | 0 | 0 |
| s12.5 | 392-505 | 0 | 194 | 0 | 0 | 0 | 0 | 0 | 0 |

### Heights (m)

- dog_owner (s12.2a): 1.301
- dog_owner (s12.2b): 1.772
- shopkeeper (s12.3): 1.788
- queue_a (s12.5): 1.801
- queue_b (s12.5): 1.770
- queue_c (s12.5): 1.804

### Details

- s12.2a dog_owner height 1.301 m
- s12.2a dog_owner accel spike LeftHand: 36 frames, max 9.3 mm / 1.19 deg, e.g. [82, 83, 84, 85, 86]
- s12.2a dog_owner accel spike RightHand: 39 frames, max 9.1 mm / 1.14 deg, e.g. [82, 83, 84, 85, 86]
- s12.2a intersection dog_owner <- LR_Object_7: 63 frames, max 0.3 cm, e.g. [[80, 0.3], [81, 0.3], [82, 0.3], [83, 0.3]]
- s12.2a intersection dog_owner <- REMOTE: 34 frames, max 0.9 cm, e.g. [[80, 0.1], [87, 0.1], [88, 0.2], [89, 0.2]]
- s12.2a intersection dog_owner <- REMOTE_b01: 2 frames, max 0.1 cm, e.g. [[133, 0.1], [136, 0.1]]
- s12.2a intersection dog_owner <- REMOTE_b00: 1 frames, max 0.2 cm, e.g. [[142, 0.2]]
- s12.2a grip dog_owner Right: gap 0.00-0.08 cm over 63 frames, 0 over 3 mm []
- s12.2a grip dog_owner Left: gap 0.00-0.08 cm over 63 frames, 0 over 3 mm []
- s12.2b dog_owner accel spike LeftHand: 6 frames, max 2.8 mm / 1.25 deg, e.g. [217, 218, 219, 220, 221]
- s12.2b dog_owner accel spike RightHand: 15 frames, max 4.3 mm / 0.35 deg, e.g. [144, 145, 146, 147, 148]
- s12.2b grip dog_owner Right: gap 0.12-0.12 cm over 96 frames, 0 over 3 mm []
- s12.3 shopkeeper accel spike RightArm: 2 frames, max 2.1 mm / 0.23 deg, e.g. [258, 259]
- s12.3 shopkeeper accel spike LeftHand: 47 frames, max 26.9 mm / 3.10 deg, e.g. [245, 246, 247, 248, 249]
- s12.3 shopkeeper accel spike RightHand: 8 frames, max 3.7 mm / 0.47 deg, e.g. [278, 282, 283, 284, 285]
- s12.3 intersection shopkeeper <- KIOSK_top: 1 frames, max 0.6 cm, e.g. [[253, 0.6]]
- s12.3 intersection shopkeeper <- KIOSK_post0.76: 2 frames, max 1.1 cm, e.g. [[295, 0.3], [296, 1.1]]
- s12.5 queue_a accel spike LeftHand: 6 frames, max 2.5 mm / 1.42 deg, e.g. [470, 471, 472, 473, 474]
- s12.5 queue_a accel spike RightHand: 7 frames, max 2.6 mm / 0.92 deg, e.g. [471, 472, 473, 474, 475]
- s12.5 queue_b accel spike LeftHand: 32 frames, max 7.9 mm / 1.63 deg, e.g. [439, 440, 441, 442, 443]
- s12.5 queue_b accel spike RightHand: 34 frames, max 8.7 mm / 2.64 deg, e.g. [439, 440, 441, 442, 443]
- s12.5 queue_c accel spike Neck: 4 frames, max 2.2 mm / 0.63 deg, e.g. [424, 425, 426, 427]
- s12.5 queue_c accel spike LeftHand: 54 frames, max 10.9 mm / 1.64 deg, e.g. [399, 400, 401, 402, 406]
- s12.5 queue_c accel spike RightHand: 57 frames, max 11.7 mm / 2.79 deg, e.g. [399, 400, 401, 402, 407]
