Contacts, grips and intersections are measured on the animated geometry before the PS1 look snaps vertices to its 6 mm grid (a render style; at 480x270 a 6 mm step is under one pixel on a hand).

| Scan | Frames checked | Failures |
|---|---|---|
| 1a Shaking (head/spine/shoulders/hands: back-and-forth-back, 2 acceleration flips in a row, each > 2 mm or > 2 deg) | 787 | 0 |
| 1b Acceleration spikes (> 2 mm / 2 deg off a 1.5-frame smooth; fast real moves, listed for review) | 787 | 2547 (info) |
| 2 Heights (adults 1.65-1.90 m) | 31 characters | 0 |
| 4 Joint limits (elbow/knee backward, wrist > 85 deg) | 787 | 0 |
| 5 Intersections (body vs bodies/props/set > 1 mm) | 787 | 0 |
| 6 Hands holding things (gap 0-3 mm) | 787 | 0 |
| 7 Feet (sinking > 1 cm / planted foot sliding > 1 cm) | 787 | 0 |
| 8 Spacing between characters >= 15 cm (except intended touch) | 787 | 0 |

### Per shot (failures)

| Shot | Frames | Shake | Accel (info) | Height | Joints | Intersect | Grips | Feet | Spacing |
|---|---|---|---|---|---|---|---|---|---|
| s10.1 | 1-62 | 0 | 43 | 0 | 0 | 0 | 0 | 0 | 0 |
| s10.2 | 63-166 | 0 | 367 | 0 | 0 | 0 | 0 | 0 | 0 |
| s10.3 | 167-259 | 0 | 462 | 0 | 0 | 0 | 0 | 0 | 0 |
| s10.4a | 260-305 | 0 | 69 | 0 | 0 | 0 | 0 | 0 | 0 |
| s10.4b | 306-368 | 0 | 61 | 0 | 0 | 0 | 0 | 0 | 0 |
| s11.1 | 1-94 | 0 | 294 | 0 | 0 | 0 | 0 | 0 | 0 |
| s11.2a | 95-158 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| s11.2b | 159-182 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| s11.3 | 183-240 | 0 | 404 | 0 | 0 | 0 | 0 | 0 | 0 |
| s11.4 | 241-329 | 0 | 601 | 0 | 0 | 0 | 0 | 0 | 0 |
| s11.5 | 330-419 | 0 | 246 | 0 | 0 | 0 | 0 | 0 | 0 |

### Heights (m)

- shopper_yellow (s10.1): 1.763
- shopper_blue (s10.1): 1.765
- shopper_dark (s10.1): 1.817
- gum_customer (s10.2): 1.766
- cashier_a (s10.2): 1.775
- payer_leaves (s10.3): 1.797
- payer_bills (s10.3): 1.769
- payer_roll (s10.3): 1.818
- cashier_a (s10.3): 1.775
- cashier_b (s10.3): 1.805
- cashier_a (s10.4a): 1.767
- cashier_b (s10.4a): 1.754
- cashier_b (s10.4b): 1.804
- talker_red (s11.1): 1.770
- talker_green (s11.1): 1.870
- talker_red (s11.2a): 1.785
- talker_green (s11.2a): 1.796
- talker_red (s11.2b): 1.759
- talker_green (s11.2b): 1.764
- talker_red (s11.3): 1.789
- circle_blue (s11.3): 1.802
- talker_green (s11.3): 1.790
- circle_dark (s11.3): 1.813
- circle_yellow (s11.3): 1.780
- cafe_brown (s11.4): 1.803
- cafe_teal (s11.4): 1.776
- cafe_maroon (s11.4): 1.792
- cafe_purple (s11.4): 1.782
- waiter (s11.4): 1.792
- stranger_grey (s11.5): 1.798
- stranger_navy (s11.5): 1.793

### Details

- s10.1 shopper_yellow accel spike RightHand: 19 frames, max 5.1 mm / 1.02 deg, e.g. [4, 5, 6, 7, 8]
- s10.1 shopper_blue accel spike RightHand: 23 frames, max 3.6 mm / 4.64 deg, e.g. [3, 4, 5, 6, 7]
- s10.1 shopper_dark accel spike RightHand: 1 frames, max 2.1 mm / 0.98 deg, e.g. [18]
- s10.1 grip shopper_dark Right: gap 0.00-0.21 cm over 62 frames, 0 over 3 mm []
- s10.2 gum_customer accel spike Head: 26 frames, max 5.1 mm / 2.30 deg, e.g. [78, 79, 80, 81, 86]
- s10.2 gum_customer accel spike Neck: 18 frames, max 4.9 mm / 1.89 deg, e.g. [86, 87, 88, 89, 90]
- s10.2 gum_customer accel spike Spine2: 7 frames, max 3.0 mm / 0.81 deg, e.g. [87, 88, 89, 90, 123]
- s10.2 gum_customer accel spike LeftArm: 8 frames, max 3.2 mm / 0.61 deg, e.g. [87, 88, 89, 90, 91]
- s10.2 gum_customer accel spike RightArm: 24 frames, max 5.2 mm / 1.89 deg, e.g. [77, 78, 79, 80, 85]
- s10.2 gum_customer accel spike LeftHand: 5 frames, max 2.3 mm / 1.68 deg, e.g. [98, 99, 123, 124, 125]
- s10.2 gum_customer accel spike RightHand: 78 frames, max 14.6 mm / 3.32 deg, e.g. [65, 66, 69, 70, 71]
- s10.2 cashier_a accel spike Head: 5 frames, max 2.1 mm / 2.14 deg, e.g. [69, 70, 71, 145, 146]
- s10.2 cashier_a accel spike Neck: 5 frames, max 2.4 mm / 1.89 deg, e.g. [145, 146, 147, 153, 154]
- s10.2 cashier_a accel spike LeftArm: 22 frames, max 3.5 mm / 3.42 deg, e.g. [67, 68, 69, 70, 71]
- s10.2 cashier_a accel spike RightArm: 15 frames, max 3.1 mm / 1.80 deg, e.g. [67, 68, 69, 70, 71]
- s10.2 cashier_a accel spike LeftHand: 59 frames, max 20.5 mm / 3.55 deg, e.g. [65, 66, 67, 68, 69]
- s10.2 cashier_a accel spike RightHand: 95 frames, max 13.0 mm / 2.22 deg, e.g. [64, 65, 66, 67, 68]
- s10.2 grip gum_customer Right: gap 0.00-0.29 cm over 60 frames, 0 over 3 mm []
- s10.2 grip cashier_a Left: gap 0.00-0.00 cm over 51 frames, 0 over 3 mm []
- s10.2 grip cashier_a Right: gap 0.00-0.19 cm over 38 frames, 0 over 3 mm []
- s10.3 payer_leaves accel spike Head: 15 frames, max 4.4 mm / 0.53 deg, e.g. [187, 193, 194, 195, 196]
- s10.3 payer_leaves accel spike Neck: 13 frames, max 4.2 mm / 0.30 deg, e.g. [193, 194, 195, 196, 197]
- s10.3 payer_leaves accel spike Spine2: 3 frames, max 2.5 mm / 0.79 deg, e.g. [194, 195, 196]
- s10.3 payer_leaves accel spike LeftArm: 3 frames, max 2.4 mm / 1.03 deg, e.g. [194, 195, 196]
- s10.3 payer_leaves accel spike RightArm: 11 frames, max 4.4 mm / 1.82 deg, e.g. [185, 186, 192, 193, 194]
- s10.3 payer_leaves accel spike LeftHand: 33 frames, max 6.1 mm / 4.87 deg, e.g. [173, 200, 201, 202, 205]
- s10.3 payer_leaves accel spike RightHand: 60 frames, max 15.1 mm / 5.04 deg, e.g. [172, 173, 174, 177, 178]
- s10.3 payer_bills accel spike LeftArm: 5 frames, max 2.5 mm / 0.70 deg, e.g. [238, 239, 244, 245, 246]
- s10.3 payer_bills accel spike RightArm: 14 frames, max 2.5 mm / 4.43 deg, e.g. [206, 207, 208, 212, 213]
- s10.3 payer_bills accel spike LeftHand: 21 frames, max 4.5 mm / 2.42 deg, e.g. [227, 228, 229, 232, 233]
- s10.3 payer_bills accel spike RightHand: 73 frames, max 17.8 mm / 3.73 deg, e.g. [168, 169, 170, 171, 172]
- s10.3 payer_roll accel spike LeftHand: 47 frames, max 19.7 mm / 2.89 deg, e.g. [212, 213, 214, 215, 216]
- s10.3 payer_roll accel spike RightHand: 18 frames, max 8.8 mm / 1.26 deg, e.g. [212, 213, 214, 215, 216]
- s10.3 cashier_a accel spike Head: 4 frames, max 1.5 mm / 2.18 deg, e.g. [176, 177, 178, 179]
- s10.3 cashier_a accel spike LeftArm: 9 frames, max 3.4 mm / 1.71 deg, e.g. [175, 176, 177, 178, 179]
- s10.3 cashier_a accel spike RightArm: 13 frames, max 3.4 mm / 2.31 deg, e.g. [175, 176, 177, 178, 179]
- s10.3 cashier_a accel spike LeftHand: 27 frames, max 10.6 mm / 1.79 deg, e.g. [169, 170, 171, 172, 173]
- s10.3 cashier_a accel spike RightHand: 68 frames, max 14.1 mm / 2.41 deg, e.g. [168, 169, 170, 171, 172]
- s10.3 cashier_b accel spike LeftHand: 13 frames, max 6.9 mm / 2.52 deg, e.g. [244, 245, 246, 247, 248]
- s10.3 cashier_b accel spike RightHand: 12 frames, max 6.3 mm / 1.74 deg, e.g. [245, 246, 247, 248, 249]
- s10.3 grip payer_leaves Right: gap 0.00-0.07 cm over 27 frames, 0 over 3 mm []
- s10.3 grip payer_bills Right: gap 0.00-0.09 cm over 93 frames, 0 over 3 mm []
- s10.3 grip payer_roll Left: gap 0.02-0.16 cm over 93 frames, 0 over 3 mm []
- s10.3 grip cashier_a Right: gap 0.00-0.15 cm over 27 frames, 0 over 3 mm []
- s10.4a cashier_a accel spike Head: 7 frames, max 3.0 mm / 0.56 deg, e.g. [289, 290, 291, 292, 293]
- s10.4a cashier_a accel spike Neck: 5 frames, max 2.8 mm / 0.33 deg, e.g. [289, 290, 291, 292, 293]
- s10.4a cashier_a accel spike LeftArm: 1 frames, max 2.0 mm / 0.55 deg, e.g. [284]
- s10.4a cashier_a accel spike RightArm: 14 frames, max 3.4 mm / 1.55 deg, e.g. [280, 281, 282, 287, 288]
- s10.4a cashier_a accel spike LeftHand: 13 frames, max 4.8 mm / 0.84 deg, e.g. [273, 274, 275, 276, 277]
- s10.4a cashier_a accel spike RightHand: 29 frames, max 10.9 mm / 1.18 deg, e.g. [275, 276, 277, 278, 279]
- s10.4a grip cashier_a Left: gap 0.12-0.12 cm over 46 frames, 0 over 3 mm []
- s10.4b cashier_b accel spike LeftArm: 1 frames, max 1.8 mm / 2.03 deg, e.g. [352]
- s10.4b cashier_b accel spike LeftHand: 60 frames, max 17.6 mm / 3.67 deg, e.g. [307, 308, 309, 310, 311]
- s10.4b grip cashier_b Right: gap 0.12-0.12 cm over 63 frames, 0 over 3 mm []
- s11.1 talker_red accel spike LeftArm: 12 frames, max 1.0 mm / 2.68 deg, e.g. [39, 40, 46, 47, 48]
- s11.1 talker_red accel spike RightArm: 10 frames, max 1.4 mm / 3.85 deg, e.g. [46, 47, 48, 49, 50]
- s11.1 talker_red accel spike LeftHand: 63 frames, max 28.3 mm / 4.34 deg, e.g. [2, 3, 4, 5, 6]
- s11.1 talker_red accel spike RightHand: 68 frames, max 26.9 mm / 3.99 deg, e.g. [2, 3, 4, 5, 6]
- s11.1 talker_green accel spike Head: 4 frames, max 2.6 mm / 2.04 deg, e.g. [42, 43, 48, 49]
- s11.1 talker_green accel spike LeftArm: 1 frames, max 1.1 mm / 2.08 deg, e.g. [49]
- s11.1 talker_green accel spike RightArm: 1 frames, max 0.6 mm / 2.02 deg, e.g. [49]
- s11.1 talker_green accel spike LeftHand: 66 frames, max 35.8 mm / 3.95 deg, e.g. [2, 3, 4, 5, 6]
- s11.1 talker_green accel spike RightHand: 69 frames, max 36.6 mm / 3.97 deg, e.g. [2, 3, 4, 5, 6]
- s11.3 talker_red accel spike Head: 4 frames, max 2.9 mm / 1.26 deg, e.g. [203, 204, 205, 206]
- s11.3 talker_red accel spike Neck: 3 frames, max 2.6 mm / 0.97 deg, e.g. [204, 205, 206]
- s11.3 talker_red accel spike Spine2: 4 frames, max 2.8 mm / 0.87 deg, e.g. [203, 204, 205, 206]
- s11.3 talker_red accel spike LeftArm: 10 frames, max 4.0 mm / 1.72 deg, e.g. [202, 203, 204, 205, 206]
- s11.3 talker_red accel spike RightArm: 20 frames, max 3.0 mm / 5.33 deg, e.g. [198, 200, 201, 202, 203]
- s11.3 talker_red accel spike LeftHand: 21 frames, max 6.8 mm / 1.87 deg, e.g. [198, 199, 200, 201, 204]
- s11.3 talker_red accel spike RightHand: 30 frames, max 35.1 mm / 4.01 deg, e.g. [193, 194, 195, 196, 197]
- s11.3 circle_blue accel spike Head: 8 frames, max 3.8 mm / 1.26 deg, e.g. [196, 197, 198, 202, 203]
- s11.3 circle_blue accel spike Neck: 4 frames, max 3.4 mm / 0.97 deg, e.g. [203, 204, 205, 206]
- s11.3 circle_blue accel spike Spine2: 6 frames, max 3.5 mm / 0.84 deg, e.g. [197, 203, 204, 205, 206]
- s11.3 circle_blue accel spike LeftArm: 9 frames, max 4.5 mm / 1.76 deg, e.g. [202, 203, 204, 205, 206]
- s11.3 circle_blue accel spike RightArm: 18 frames, max 2.5 mm / 4.46 deg, e.g. [197, 198, 201, 202, 203]
- s11.3 circle_blue accel spike LeftHand: 25 frames, max 11.4 mm / 1.93 deg, e.g. [197, 198, 199, 200, 201]
- s11.3 circle_blue accel spike RightHand: 30 frames, max 36.8 mm / 4.36 deg, e.g. [193, 194, 195, 196, 197]
- s11.3 talker_green accel spike Head: 15 frames, max 4.9 mm / 1.46 deg, e.g. [187, 188, 204, 205, 206]
- s11.3 talker_green accel spike Neck: 14 frames, max 3.9 mm / 0.76 deg, e.g. [203, 204, 205, 206, 207]
- s11.3 talker_green accel spike Spine2: 7 frames, max 2.4 mm / 0.66 deg, e.g. [205, 206, 207, 208, 209]
- s11.3 talker_green accel spike LeftArm: 7 frames, max 2.4 mm / 0.38 deg, e.g. [205, 206, 207, 208, 209]
- s11.3 talker_green accel spike RightArm: 14 frames, max 4.3 mm / 1.63 deg, e.g. [203, 204, 205, 206, 207]
- s11.3 talker_green accel spike LeftHand: 23 frames, max 12.0 mm / 1.86 deg, e.g. [184, 185, 186, 187, 188]
- s11.3 talker_green accel spike RightHand: 38 frames, max 14.1 mm / 4.41 deg, e.g. [184, 185, 186, 187, 188]
- s11.3 circle_dark accel spike Head: 11 frames, max 4.4 mm / 1.51 deg, e.g. [204, 205, 206, 207, 208]
- s11.3 circle_dark accel spike Neck: 12 frames, max 3.3 mm / 0.79 deg, e.g. [204, 205, 206, 207, 208]
- s11.3 circle_dark accel spike Spine2: 3 frames, max 2.1 mm / 0.66 deg, e.g. [206, 207, 208]
- s11.3 circle_dark accel spike RightArm: 14 frames, max 3.8 mm / 1.63 deg, e.g. [203, 204, 205, 206, 207]
- s11.3 circle_dark accel spike LeftHand: 16 frames, max 9.4 mm / 1.78 deg, e.g. [184, 185, 186, 187, 188]
- s11.3 circle_dark accel spike RightHand: 38 frames, max 10.9 mm / 3.35 deg, e.g. [184, 185, 186, 187, 188]
- s11.4 cafe_brown accel spike LeftHand: 5 frames, max 2.3 mm / 0.20 deg, e.g. [253, 254, 255, 256, 279]
- s11.4 cafe_brown accel spike RightHand: 7 frames, max 2.8 mm / 0.49 deg, e.g. [245, 254, 255, 256, 257]
- s11.4 cafe_teal accel spike Head: 1 frames, max 0.7 mm / 2.00 deg, e.g. [322]
- s11.4 cafe_teal accel spike LeftArm: 3 frames, max 2.2 mm / 1.67 deg, e.g. [269, 270, 271]
- s11.4 cafe_teal accel spike RightArm: 11 frames, max 2.4 mm / 2.31 deg, e.g. [265, 266, 267, 268, 269]
- s11.4 cafe_teal accel spike LeftHand: 86 frames, max 14.0 mm / 2.31 deg, e.g. [242, 243, 244, 245, 246]
- s11.4 cafe_teal accel spike RightHand: 77 frames, max 13.3 mm / 2.53 deg, e.g. [242, 243, 244, 245, 246]
- s11.4 cafe_maroon accel spike LeftArm: 5 frames, max 2.1 mm / 2.20 deg, e.g. [293, 294, 295, 301, 302]
- s11.4 cafe_maroon accel spike LeftHand: 77 frames, max 16.0 mm / 2.91 deg, e.g. [246, 247, 248, 249, 250]
- s11.4 cafe_maroon accel spike RightHand: 78 frames, max 14.9 mm / 1.87 deg, e.g. [245, 246, 247, 248, 249]
- s11.4 cafe_purple accel spike LeftHand: 11 frames, max 3.0 mm / 0.48 deg, e.g. [315, 316, 317, 318, 319]
- s11.4 waiter accel spike Head: 13 frames, max 5.3 mm / 1.42 deg, e.g. [246, 247, 248, 249, 250]
- s11.4 waiter accel spike Neck: 12 frames, max 4.6 mm / 1.13 deg, e.g. [246, 247, 248, 249, 250]
- s11.4 waiter accel spike Spine2: 4 frames, max 2.9 mm / 0.94 deg, e.g. [247, 248, 249, 254]
- s11.4 waiter accel spike LeftArm: 28 frames, max 4.9 mm / 4.17 deg, e.g. [243, 246, 247, 248, 249]
- s11.4 waiter accel spike RightArm: 19 frames, max 4.6 mm / 2.85 deg, e.g. [246, 247, 248, 249, 250]
- s11.4 waiter accel spike LeftHand: 83 frames, max 28.5 mm / 4.91 deg, e.g. [242, 243, 244, 245, 246]
- s11.4 waiter accel spike RightHand: 81 frames, max 15.2 mm / 2.76 deg, e.g. [243, 246, 247, 248, 249]
- s11.4 grip waiter Left: gap 0.00-0.13 cm over 89 frames, 0 over 3 mm []
- s11.5 stranger_grey accel spike Head: 4 frames, max 2.4 mm / 0.74 deg, e.g. [376, 377, 378, 379]
- s11.5 stranger_grey accel spike Neck: 1 frames, max 2.1 mm / 0.59 deg, e.g. [378]
- s11.5 stranger_grey accel spike LeftArm: 9 frames, max 1.3 mm / 5.43 deg, e.g. [378, 379, 380, 381, 382]
- s11.5 stranger_grey accel spike RightArm: 16 frames, max 1.8 mm / 5.51 deg, e.g. [371, 372, 373, 374, 377]
- s11.5 stranger_grey accel spike LeftHand: 45 frames, max 29.1 mm / 4.06 deg, e.g. [331, 332, 333, 334, 335]
- s11.5 stranger_grey accel spike RightHand: 46 frames, max 18.3 mm / 2.64 deg, e.g. [332, 333, 334, 335, 336]
- s11.5 stranger_navy accel spike LeftArm: 19 frames, max 0.9 mm / 4.08 deg, e.g. [364, 365, 366, 370, 371]
- s11.5 stranger_navy accel spike RightArm: 14 frames, max 1.3 mm / 4.61 deg, e.g. [372, 373, 374, 375, 376]
- s11.5 stranger_navy accel spike LeftHand: 49 frames, max 14.6 mm / 3.60 deg, e.g. [331, 332, 333, 334, 335]
- s11.5 stranger_navy accel spike RightHand: 43 frames, max 27.9 mm / 4.19 deg, e.g. [332, 333, 334, 335, 336]
- s11.5 grip stranger_grey Right: gap 0.07-0.25 cm over 47 frames, 0 over 3 mm []
- s11.5 grip stranger_navy Left: gap 0.11-0.14 cm over 50 frames, 0 over 3 mm []
