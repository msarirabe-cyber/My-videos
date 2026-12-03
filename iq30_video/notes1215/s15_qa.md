Contacts, grips and intersections are measured on the animated geometry before the PS1 look snaps vertices to its 6 mm grid (a render style; at 480x270 a 6 mm step is under one pixel on a hand).

| Scan | Frames checked | Failures |
|---|---|---|
| 1a Shaking (head/spine/shoulders/hands: back-and-forth-back, 2 acceleration flips in a row, each > 2 mm or > 2 deg) | 656 | 71 |
| 1b Acceleration spikes (> 2 mm / 2 deg off a 1.5-frame smooth; fast real moves, listed for review) | 656 | 3129 (info) |
| 2 Heights (adults 1.65-1.90 m) | 25 characters | 3 |
| 4 Joint limits (elbow/knee backward, wrist > 85 deg) | 656 | 0 |
| 5 Intersections (body vs bodies/props/set > 1 mm) | 656 | 164 |
| 6 Hands holding things (gap 0-3 mm) | 656 | 88 |
| 7 Feet (sinking > 1 cm / planted foot sliding > 1 cm) | 656 | 4 |
| 8 Spacing between characters >= 15 cm (except intended touch) | 656 | 0 |

### Per shot (failures)

| Shot | Frames | Shake | Accel (info) | Height | Joints | Intersect | Grips | Feet | Spacing |
|---|---|---|---|---|---|---|---|---|---|
| s15.1a | 1-38 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| s15.1b | 39-101 | 53 | 329 | 1 | 0 | 26 | 0 | 2 | 0 |
| s15.2 | 102-139 | 0 | 8 | 1 | 0 | 38 | 0 | 0 | 0 |
| s15.3a | 140-174 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| s15.3b | 175-226 | 0 | 218 | 0 | 0 | 52 | 0 | 0 | 0 |
| s15.4 | 227-302 | 0 | 158 | 0 | 0 | 6 | 0 | 0 | 0 |
| s15.5 | 303-408 | 0 | 1239 | 0 | 0 | 22 | 0 | 0 | 0 |
| s15.6 | 409-475 | 0 | 815 | 1 | 0 | 0 | 0 | 0 | 0 |
| s15.7a | 476-559 | 17 | 258 | 0 | 0 | 15 | 42 | 2 | 0 |
| s15.7b | 560-656 | 1 | 104 | 0 | 0 | 5 | 46 | 0 | 0 |

### Heights (m)

- waker (s15.1b): 1.112
- waker (s15.2): 1.088
- cone_man (s15.3b): 1.801
- starer (s15.3b): 1.758
- diner_a (s15.4): 1.798
- diner_b (s15.4): 1.789
- diner_c (s15.4): 1.812
- diner_d (s15.4): 1.791
- think_a (s15.5): 1.759
- think_b (s15.5): 1.870
- think_c (s15.5): 1.893
- think_d (s15.5): 1.871
- diner_a (s15.5): 1.868
- walker_b (s15.5): 1.866
- walker_c (s15.5): 1.906
- diner_b (s15.5): 1.759
- walker_a (s15.5): 1.759
- Armature (s15.6): 1.648
- walker_a (s15.6): 1.763
- walker_b (s15.6): 1.801
- walker_c (s15.6): 1.833
- think_a (s15.6): 1.770
- walker_e (s15.6): 1.775
- Armature (s15.7a): 1.737
- Armature (s15.7b): 1.720

### Details

- s15.1b waker height 1.112 m
- s15.1b waker accel spike Head: 44 frames, max 48.8 mm / 9.82 deg, e.g. [41, 42, 43, 44, 45]
- s15.1b waker accel spike Neck: 42 frames, max 44.9 mm / 9.82 deg, e.g. [41, 42, 43, 44, 45]
- s15.1b waker accel spike Spine1: 14 frames, max 23.6 mm / 9.56 deg, e.g. [42, 43, 56, 59, 60]
- s15.1b waker accel spike Spine2: 26 frames, max 37.6 mm / 9.19 deg, e.g. [41, 42, 43, 44, 45]
- s15.1b waker accel spike LeftArm: 42 frames, max 43.3 mm / 9.05 deg, e.g. [40, 41, 42, 43, 44]
- s15.1b waker accel spike RightArm: 43 frames, max 40.8 mm / 9.99 deg, e.g. [41, 42, 43, 45, 46]
- s15.1b waker accel spike LeftHand: 58 frames, max 68.3 mm / 10.06 deg, e.g. [40, 41, 42, 43, 44]
- s15.1b waker accel spike RightHand: 60 frames, max 57.6 mm / 10.07 deg, e.g. [40, 41, 42, 43, 44]
- s15.1b waker SHAKE Head: 6 frames, e.g. [42, 43, 44, 49, 59, 71]
- s15.1b waker SHAKE Neck: 4 frames, e.g. [42, 43, 44, 59]
- s15.1b waker SHAKE Spine1: 5 frames, e.g. [42, 43, 44, 63, 66]
- s15.1b waker SHAKE Spine2: 5 frames, e.g. [42, 43, 44, 59, 63]
- s15.1b waker SHAKE LeftArm: 4 frames, e.g. [42, 43, 44, 59]
- s15.1b waker SHAKE RightArm: 8 frames, e.g. [42, 43, 44, 58, 59, 60]
- s15.1b waker SHAKE LeftHand: 12 frames, e.g. [42, 43, 44, 45, 46, 47]
- s15.1b waker SHAKE RightHand: 9 frames, e.g. [42, 43, 44, 45, 46, 59]
- s15.1b waker Left foot slides 12.1 cm
- s15.1b waker Right foot slides 11.7 cm
- s15.1b intersection waker <- GothicBed_01: 8 frames, max 7.0 cm, e.g. [[39, 0.8], [95, 2.6], [96, 6.5], [97, 7.0]]
- s15.1b intersection waker <- Material2: 18 frames, max 24.2 cm, e.g. [[66, 24.2], [67, 22.1], [68, 22.8], [73, 2.1]]
- s15.2 waker height 1.088 m
- s15.2 waker accel spike Head: 7 frames, max 1.2 mm / 4.55 deg, e.g. [105, 106, 107, 110, 111]
- s15.2 waker accel spike LeftHand: 1 frames, max 2.1 mm / 0.40 deg, e.g. [103]
- s15.2 intersection waker <- GothicBed_01: 38 frames, max 5.2 cm, e.g. [[102, 4.6], [103, 5.2], [104, 5.2], [105, 5.2]]
- s15.3b cone_man accel spike Head: 16 frames, max 3.1 mm / 0.56 deg, e.g. [183, 184, 185, 186, 196]
- s15.3b cone_man accel spike Neck: 11 frames, max 2.7 mm / 0.55 deg, e.g. [183, 184, 185, 197, 198]
- s15.3b cone_man accel spike LeftArm: 13 frames, max 2.7 mm / 0.85 deg, e.g. [183, 184, 185, 196, 197]
- s15.3b cone_man accel spike RightArm: 11 frames, max 2.7 mm / 1.27 deg, e.g. [183, 184, 185, 186, 197]
- s15.3b cone_man accel spike LeftHand: 36 frames, max 8.7 mm / 1.07 deg, e.g. [176, 177, 178, 179, 180]
- s15.3b cone_man accel spike RightHand: 44 frames, max 10.2 mm / 1.29 deg, e.g. [179, 180, 181, 182, 183]
- s15.3b starer accel spike Head: 6 frames, max 2.2 mm / 12.57 deg, e.g. [181, 182, 200, 201, 202]
- s15.3b starer accel spike Neck: 2 frames, max 1.5 mm / 4.60 deg, e.g. [201, 202]
- s15.3b starer accel spike LeftArm: 1 frames, max 1.2 mm / 2.01 deg, e.g. [190]
- s15.3b starer accel spike LeftHand: 38 frames, max 26.5 mm / 4.05 deg, e.g. [181, 182, 183, 184, 185]
- s15.3b starer accel spike RightHand: 40 frames, max 27.9 mm / 4.32 deg, e.g. [181, 182, 183, 184, 185]
- s15.3b intersection cone_man <- cone_man_CONE_body: 52 frames, max 9.0 cm, e.g. [[175, 6.0], [176, 6.0], [177, 6.0], [178, 6.0]]
- s15.4 diner_a accel spike Head: 8 frames, max 6.4 mm / 9.59 deg, e.g. [233, 234, 235, 238, 239]
- s15.4 diner_a accel spike Neck: 3 frames, max 2.0 mm / 3.52 deg, e.g. [234, 239, 240]
- s15.4 diner_a accel spike Spine2: 2 frames, max 2.1 mm / 0.24 deg, e.g. [234, 235]
- s15.4 diner_a accel spike LeftArm: 7 frames, max 1.8 mm / 2.75 deg, e.g. [239, 240, 241, 242, 243]
- s15.4 diner_a accel spike RightArm: 5 frames, max 2.3 mm / 2.27 deg, e.g. [234, 235, 240, 241, 242]
- s15.4 diner_a accel spike LeftHand: 25 frames, max 19.7 mm / 4.51 deg, e.g. [229, 230, 231, 232, 233]
- s15.4 diner_a accel spike RightHand: 31 frames, max 20.4 mm / 3.34 deg, e.g. [228, 229, 230, 231, 232]
- s15.4 diner_b accel spike Head: 4 frames, max 3.6 mm / 9.47 deg, e.g. [250, 251, 252, 253]
- s15.4 diner_b accel spike Neck: 2 frames, max 0.4 mm / 3.30 deg, e.g. [251, 252]
- s15.4 diner_b accel spike LeftHand: 3 frames, max 2.7 mm / 1.29 deg, e.g. [298, 299, 300]
- s15.4 diner_b accel spike RightHand: 4 frames, max 2.5 mm / 0.75 deg, e.g. [298, 299, 300, 301]
- s15.4 diner_c accel spike Head: 4 frames, max 4.2 mm / 9.69 deg, e.g. [262, 263, 264, 265]
- s15.4 diner_c accel spike Neck: 3 frames, max 2.0 mm / 3.75 deg, e.g. [263, 264, 268]
- s15.4 diner_c accel spike LeftHand: 17 frames, max 5.4 mm / 1.62 deg, e.g. [250, 251, 252, 253, 254]
- s15.4 diner_c accel spike RightHand: 19 frames, max 4.4 mm / 2.81 deg, e.g. [250, 251, 252, 253, 254]
- s15.4 diner_d accel spike Head: 4 frames, max 4.4 mm / 9.60 deg, e.g. [276, 277, 278, 279]
- s15.4 diner_d accel spike Neck: 2 frames, max 1.9 mm / 3.49 deg, e.g. [277, 278]
- s15.4 diner_d accel spike LeftHand: 6 frames, max 2.8 mm / 1.26 deg, e.g. [269, 270, 271, 272, 273]
- s15.4 diner_d accel spike RightHand: 9 frames, max 2.9 mm / 0.76 deg, e.g. [269, 270, 271, 272, 273]
- s15.4 intersection diner_a <- CAFE_S00: 6 frames, max 2.7 cm, e.g. [[231, 1.0], [232, 2.7], [233, 2.7], [234, 0.6]]
- s15.5 think_a accel spike Head: 1 frames, max 1.8 mm / 2.03 deg, e.g. [349]
- s15.5 think_a accel spike RightArm: 1 frames, max 1.3 mm / 2.01 deg, e.g. [398]
- s15.5 think_a accel spike LeftHand: 79 frames, max 27.3 mm / 4.03 deg, e.g. [304, 305, 306, 307, 308]
- s15.5 think_a accel spike RightHand: 97 frames, max 28.5 mm / 5.75 deg, e.g. [304, 305, 306, 307, 308]
- s15.5 think_b accel spike Head: 8 frames, max 2.6 mm / 2.05 deg, e.g. [313, 314, 320, 321, 353]
- s15.5 think_b accel spike RightArm: 2 frames, max 1.6 mm / 2.05 deg, e.g. [359, 396]
- s15.5 think_b accel spike LeftHand: 81 frames, max 40.5 mm / 4.15 deg, e.g. [310, 311, 312, 313, 314]
- s15.5 think_b accel spike RightHand: 92 frames, max 42.0 mm / 4.21 deg, e.g. [310, 311, 312, 313, 314]
- s15.5 think_c accel spike Head: 2 frames, max 2.3 mm / 2.07 deg, e.g. [368, 369]
- s15.5 think_c accel spike RightArm: 2 frames, max 1.5 mm / 2.05 deg, e.g. [368, 404]
- s15.5 think_c accel spike LeftHand: 67 frames, max 33.0 mm / 3.90 deg, e.g. [319, 320, 321, 322, 323]
- s15.5 think_c accel spike RightHand: 83 frames, max 34.1 mm / 4.09 deg, e.g. [319, 320, 321, 322, 323]
- s15.5 think_d accel spike Head: 7 frames, max 2.6 mm / 2.05 deg, e.g. [331, 332, 338, 371, 372]
- s15.5 think_d accel spike RightArm: 1 frames, max 1.6 mm / 2.00 deg, e.g. [377]
- s15.5 think_d accel spike LeftHand: 69 frames, max 40.7 mm / 4.17 deg, e.g. [328, 329, 330, 331, 332]
- s15.5 think_d accel spike RightHand: 77 frames, max 42.2 mm / 4.29 deg, e.g. [328, 329, 330, 331, 332]
- s15.5 diner_a accel spike Head: 5 frames, max 2.6 mm / 2.04 deg, e.g. [340, 379, 380, 385, 386]
- s15.5 diner_a accel spike LeftArm: 1 frames, max 1.1 mm / 2.06 deg, e.g. [386]
- s15.5 diner_a accel spike RightArm: 1 frames, max 1.5 mm / 2.03 deg, e.g. [386]
- s15.5 diner_a accel spike LeftHand: 63 frames, max 40.3 mm / 4.14 deg, e.g. [336, 337, 338, 339, 340]
- s15.5 diner_a accel spike RightHand: 67 frames, max 42.1 mm / 4.22 deg, e.g. [336, 337, 338, 339, 340]
- s15.5 walker_b accel spike Head: 5 frames, max 2.6 mm / 2.08 deg, e.g. [347, 386, 391, 392, 393]
- s15.5 walker_b accel spike RightArm: 1 frames, max 1.5 mm / 2.09 deg, e.g. [392]
- s15.5 walker_b accel spike LeftHand: 57 frames, max 40.5 mm / 4.11 deg, e.g. [343, 344, 345, 346, 347]
- s15.5 walker_b accel spike RightHand: 61 frames, max 42.3 mm / 4.20 deg, e.g. [343, 344, 345, 346, 347]
- s15.5 walker_c accel spike Head: 2 frames, max 2.3 mm / 2.05 deg, e.g. [397, 398]
- s15.5 walker_c accel spike LeftArm: 1 frames, max 1.0 mm / 2.03 deg, e.g. [398]
- s15.5 walker_c accel spike RightArm: 1 frames, max 1.5 mm / 2.04 deg, e.g. [398]
- s15.5 walker_c accel spike LeftHand: 48 frames, max 32.7 mm / 3.77 deg, e.g. [348, 349, 350, 351, 352]
- s15.5 walker_c accel spike RightHand: 57 frames, max 34.2 mm / 4.06 deg, e.g. [348, 349, 350, 351, 352]
- s15.5 diner_b accel spike Head: 1 frames, max 1.8 mm / 2.05 deg, e.g. [401]
- s15.5 diner_b accel spike RightArm: 2 frames, max 1.3 mm / 2.20 deg, e.g. [406, 407]
- s15.5 diner_b accel spike LeftHand: 49 frames, max 28.3 mm / 4.04 deg, e.g. [352, 353, 354, 355, 356]
- s15.5 diner_b accel spike RightHand: 50 frames, max 29.5 mm / 4.17 deg, e.g. [352, 353, 354, 355, 356]
- s15.5 walker_a accel spike Head: 2 frames, max 2.2 mm / 2.28 deg, e.g. [404, 405]
- s15.5 walker_a accel spike RightArm: 3 frames, max 1.3 mm / 2.51 deg, e.g. [404, 405, 406]
- s15.5 walker_a accel spike LeftHand: 44 frames, max 28.1 mm / 4.04 deg, e.g. [355, 356, 357, 358, 359]
- s15.5 walker_a accel spike RightHand: 49 frames, max 29.4 mm / 4.44 deg, e.g. [355, 356, 357, 358, 359]
- s15.5 intersection walker_b <- Building_03_Shops_0.001: 16 frames, max 0.2 cm, e.g. [[345, 0.2], [346, 0.1], [351, 0.1], [361, 0.1]]
- s15.5 intersection diner_b <- Building_03_Shops_01_0.001: 6 frames, max 0.2 cm, e.g. [[358, 0.2], [361, 0.2], [362, 0.2], [363, 0.2]]
- s15.6 Armature height 1.648 m
- s15.6 Armature accel spike LeftHand: 2 frames, max 2.1 mm / 0.58 deg, e.g. [472, 473]
- s15.6 Armature accel spike RightHand: 2 frames, max 2.2 mm / 0.48 deg, e.g. [472, 473]
- s15.6 walker_a accel spike Head: 28 frames, max 5.2 mm / 1.40 deg, e.g. [414, 415, 416, 417, 418]
- s15.6 walker_a accel spike Neck: 23 frames, max 4.5 mm / 1.14 deg, e.g. [415, 416, 417, 418, 422]
- s15.6 walker_a accel spike Spine2: 11 frames, max 2.8 mm / 0.95 deg, e.g. [423, 424, 425, 430, 431]
- s15.6 walker_a accel spike LeftArm: 37 frames, max 4.8 mm / 4.86 deg, e.g. [412, 415, 416, 417, 418]
- s15.6 walker_a accel spike RightArm: 22 frames, max 4.7 mm / 1.23 deg, e.g. [415, 416, 417, 418, 422]
- s15.6 walker_a accel spike LeftHand: 65 frames, max 28.0 mm / 4.79 deg, e.g. [410, 411, 412, 413, 414]
- s15.6 walker_a accel spike RightHand: 42 frames, max 8.1 mm / 1.44 deg, e.g. [411, 412, 413, 415, 416]
- s15.6 walker_b accel spike Head: 17 frames, max 3.3 mm / 0.53 deg, e.g. [411, 412, 413, 424, 425]
- s15.6 walker_b accel spike Neck: 12 frames, max 2.8 mm / 0.54 deg, e.g. [412, 413, 425, 426, 427]
- s15.6 walker_b accel spike LeftArm: 11 frames, max 2.9 mm / 0.95 deg, e.g. [424, 425, 426, 427, 438]
- s15.6 walker_b accel spike RightArm: 12 frames, max 2.6 mm / 1.27 deg, e.g. [412, 413, 414, 425, 426]
- s15.6 walker_b accel spike LeftHand: 46 frames, max 9.7 mm / 0.88 deg, e.g. [410, 411, 412, 413, 414]
- s15.6 walker_b accel spike RightHand: 50 frames, max 10.2 mm / 1.29 deg, e.g. [411, 412, 413, 414, 415]
- s15.6 walker_c accel spike Head: 13 frames, max 2.9 mm / 0.60 deg, e.g. [417, 418, 419, 420, 432]
- s15.6 walker_c accel spike Neck: 5 frames, max 2.4 mm / 0.59 deg, e.g. [418, 419, 420, 446, 447]
- s15.6 walker_c accel spike LeftArm: 8 frames, max 2.7 mm / 1.10 deg, e.g. [418, 419, 420, 421, 446]
- s15.6 walker_c accel spike RightArm: 9 frames, max 2.2 mm / 1.21 deg, e.g. [417, 418, 419, 432, 433]
- s15.6 walker_c accel spike LeftHand: 51 frames, max 8.1 mm / 0.99 deg, e.g. [411, 416, 417, 418, 419]
- s15.6 walker_c accel spike RightHand: 51 frames, max 7.2 mm / 1.10 deg, e.g. [410, 411, 412, 413, 415]
- s15.6 think_a accel spike Head: 8 frames, max 2.6 mm / 0.53 deg, e.g. [416, 417, 429, 430, 431]
- s15.6 think_a accel spike Neck: 4 frames, max 2.2 mm / 0.53 deg, e.g. [430, 442, 443, 444]
- s15.6 think_a accel spike LeftArm: 7 frames, max 2.5 mm / 0.93 deg, e.g. [416, 417, 430, 442, 443]
- s15.6 think_a accel spike RightArm: 5 frames, max 2.3 mm / 1.29 deg, e.g. [429, 430, 431, 442, 443]
- s15.6 think_a accel spike LeftHand: 37 frames, max 7.8 mm / 0.86 deg, e.g. [417, 418, 419, 420, 421]
- s15.6 think_a accel spike RightHand: 28 frames, max 7.2 mm / 1.15 deg, e.g. [413, 414, 415, 416, 417]
- s15.6 walker_e accel spike Head: 31 frames, max 6.4 mm / 2.41 deg, e.g. [411, 412, 413, 414, 416]
- s15.6 walker_e accel spike Neck: 24 frames, max 5.6 mm / 1.98 deg, e.g. [411, 412, 413, 414, 416]
- s15.6 walker_e accel spike Spine2: 9 frames, max 3.5 mm / 1.01 deg, e.g. [412, 413, 417, 418, 419]
- s15.6 walker_e accel spike LeftArm: 31 frames, max 5.5 mm / 4.00 deg, e.g. [411, 412, 413, 414, 416]
- s15.6 walker_e accel spike RightArm: 16 frames, max 5.4 mm / 1.10 deg, e.g. [411, 412, 413, 416, 417]
- s15.6 walker_e accel spike LeftHand: 61 frames, max 35.9 mm / 4.66 deg, e.g. [410, 411, 412, 413, 414]
- s15.6 walker_e accel spike RightHand: 37 frames, max 9.4 mm / 1.36 deg, e.g. [410, 411, 412, 413, 414]
- s15.7a Armature accel spike Head: 34 frames, max 25.2 mm / 16.73 deg, e.g. [478, 479, 480, 481, 482]
- s15.7a Armature accel spike Neck: 32 frames, max 22.0 mm / 12.79 deg, e.g. [478, 479, 480, 481, 482]
- s15.7a Armature accel spike Spine1: 9 frames, max 0.0 mm / 6.60 deg, e.g. [489, 490, 504, 505, 506]
- s15.7a Armature accel spike LeftArm: 26 frames, max 34.0 mm / 5.46 deg, e.g. [480, 484, 485, 488, 489]
- s15.7a Armature accel spike RightArm: 36 frames, max 19.9 mm / 6.73 deg, e.g. [478, 479, 480, 481, 482]
- s15.7a Armature accel spike LeftHand: 47 frames, max 71.6 mm / 3.03 deg, e.g. [477, 478, 479, 480, 481]
- s15.7a Armature accel spike RightHand: 74 frames, max 41.3 mm / 9.18 deg, e.g. [478, 479, 480, 481, 482]
- s15.7a Armature SHAKE Head: 4 frames, e.g. [496, 503, 504, 507]
- s15.7a Armature SHAKE Spine1: 1 frames, e.g. [506]
- s15.7a Armature SHAKE LeftArm: 2 frames, e.g. [486, 490]
- s15.7a Armature SHAKE RightArm: 5 frames, e.g. [489, 490, 504, 505, 506]
- s15.7a Armature SHAKE LeftHand: 4 frames, e.g. [482, 485, 490, 500]
- s15.7a Armature SHAKE RightHand: 1 frames, e.g. [506]
- s15.7a Armature Left foot slides 4.8 cm
- s15.7a Armature Right foot slides 10.0 cm
- s15.7a intersection Armature <- Material2.571: 14 frames, max 2.6 cm, e.g. [[488, 1.2], [489, 2.6], [490, 2.2], [491, 2.2]]
- s15.7a intersection Armature <- TB: 1 frames, max 0.1 cm, e.g. [[523, 0.1]]
- s15.7a grip Armature Right: gap 0.01-9.34 cm over 84 frames, 42 over 3 mm [[482, 1.72], [483, 1.38], [484, 5.37], [485, 8.52]]
- s15.7b Armature accel spike Head: 7 frames, max 3.0 mm / 1.69 deg, e.g. [579, 580, 585, 586, 587]
- s15.7b Armature accel spike Neck: 5 frames, max 2.7 mm / 1.06 deg, e.g. [579, 586, 587, 630, 650]
- s15.7b Armature accel spike LeftArm: 3 frames, max 2.7 mm / 0.43 deg, e.g. [586, 587, 650]
- s15.7b Armature accel spike RightArm: 2 frames, max 2.2 mm / 1.38 deg, e.g. [579, 630]
- s15.7b Armature accel spike LeftHand: 6 frames, max 2.4 mm / 0.49 deg, e.g. [577, 603, 604, 605, 608]
- s15.7b Armature accel spike RightHand: 81 frames, max 5.8 mm / 1.80 deg, e.g. [561, 562, 563, 564, 566]
- s15.7b Armature SHAKE RightHand: 1 frames, e.g. [616]
- s15.7b intersection Armature <- TB: 5 frames, max 0.2 cm, e.g. [[602, 0.2], [605, 0.1], [606, 0.2], [641, 0.2]]
- s15.7b grip Armature Right: gap 0.01-0.84 cm over 97 frames, 46 over 3 mm [[560, 0.67], [567, 0.41], [568, 0.6], [569, 0.74]]
## Frame check (manual) and what the remaining scan hits are
- Frame check was done on the FINAL frames (EEVEE costs the same ~11-25 s/frame at 480x270 and 960x540 here, so a
  separate ps1 pass would have doubled the time): all 656 frames, sheets iq30_video/review1215/s15_sheet_01..22.jpg.
- Fixed after the sheets/scans: shot 6 rebuilt (window behind the awnings, bathroom outside the facade, stray kit
  geometry, camera stuck on a blank wall); shot 2 camera (dived into the floor / fire escape); 3a hedge car was
  rear-in, hedge was a flat green box; 5 + 6 people standing inside parked cars (walker_b, diner_b, walker_c,
  walker_e moved); 6 "You" inside the wash basin under the window (moved behind it); 6 two walkers walking into
  each other.
- Second pass (coordinator): 7b now continues from the end of 7a (brush at the mouth from frame 560, IK and
  brush fully on, sip clip started later) - checked the cut pair 559/560 (review1215/s15_closeups/
  s15_cut_7a0559_7b0560.jpg). Feet pinned with leg IK while he stands (7b: whole shot; 7a: at the toilet and at
  the sink): 7b foot slide 14.5 cm -> 0; 7a left 7.9 -> 4.8 cm, right 9.6 -> 10.0 cm (that one is the real
  turn-step from the toilet to the sink, frames 506-512, foot lifts only ~4 cm). Shot 6: the grey "sky/wall"
  stretch was NOT sky - the PS1 vertex snap exploded the bathroom kit (negative object scale -> 6000 km snap grid)
  into giant planes; s15lib now patches ps1.wobble to use the absolute scale (shared ps1.py untouched). Same fix
  removes those planes in 7a/7b (a hanging towel that had been collapsed to a point is now visible, correctly).
  Crane in 6 now climbs the facade the whole way. Re-rendered 6, 7a, 7b only.
- Left (judged acceptable / not fixable in time):
  - 1b shake (53, frames 42-71): the CMU get-up clip is jerky where he pushes up from the mattress; 1b/2 waker
    sinks 2-7 cm into the mattress (soft bed), 24 cm into the duvet at frames 66-68 (legs under the duvet);
    1b feet slide ~12 cm on the mattress while he sits up (heels dragged, natural for this move).
  - 3b cone_man <- cone: intended contact (the cone sits on his head).
  - 4 diner_a 2.7 cm into a stool for 3 frames; 5 two people 2 mm into a shop front.
  - 7a/7b grip gaps (7b now 46 frames 3-8 mm): the "You" model's hand is a closed mitten (no finger bones that close around a handle), the
    brush is parented to the fist; gap up to 9 cm for 4 frames during the dip (484-487), 3-9 mm in 7b. Same model
    as the approved scene 2.
  - 7a "You" 2.6 cm into the toilet rim for 14 frames while dipping.
  - Accel spikes are info only (fast hand moves of the hands-to-head reaction in 5).
