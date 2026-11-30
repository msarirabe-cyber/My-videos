**55 OK, 17 BROKEN (minor), 10 BROKEN** of 82 actions (all checks run on the final rig, evaluated pose, every frame).

| clip | CMU take | section (s) | frames | mocap.check | jitter scan | 10.2 joints | feet | props | status |
|---|---|---|---|---|---|---|---|---|---|
| `new_fool__walk` | 143_32 | 0.0-6.5 | 195 | 0 | pass | pass | pass |  | OK |
| `new_fool__walk_casual` | 35_01 | 0.0-3.0 | 90 | 0 | pass | pass | pass |  | OK |
| `new_fool__walk_basic` | 16_15 | 0.0-3.93 | 118 | 0 | pass | pass | pass |  | OK |
| `new_fool__walk_happy` | 104_11 | 0.0-4.5 | 135 | 0 | pass | pass | pass |  | OK |
| `new_fool__walk_excited` | 104_12 | 0.0-3.53 | 106 | 0 | pass | pass | pass |  | OK |
| `new_fool__walk_sad` | 82_10 | 0.0-4.7 | 141 | 0 | pass | pass | pass |  | OK |
| `new_fool__walk_drunk` | 91_09 | 2.0-14.0 | 361 | 0 | pass | pass | pass |  | OK |
| `new_fool__walk_drunk_2` | 137_16 | 0.0-12.77 | 383 | 0 | pass | pass | 1 fr |  | BROKEN (minor) - planted foot hovers up to 1.7 cm |
| `new_fool__walk_stumble` | 104_13 | 0.0-4.6 | 138 | 0 | pass | pass | pass |  | OK |
| `new_fool__walk_sneak` | 143_41 | 0.0-9.73 | 292 | 0 | pass | pass | pass |  | OK |
| `new_fool__walk_sneaky_2` | 142_22 | 0.0-12.0 | 361 | 0 | pass | pass | 1 fr |  | BROKEN (minor) - planted foot slides 1.06 cm (pivot/shuffle) |
| `new_fool__run` | 143_42 | 0.0-4.5 | 135 | 0 | pass | pass | 3 fr |  | BROKEN (minor) - planted foot hovers up to 3.8 cm |
| `new_fool__run_short` | 143_01 | 0.0-0.83 | 25 | 0 | pass | pass | pass |  | OK |
| `new_fool__walk_to_run` | 127_04 | 0.0-3.73 | 112 | 0 | pass | pass | pass |  | OK |
| `new_fool__run_jog` | 16_35 | 0.0-1.37 | 41 | 0 | pass | pass | pass |  | OK |
| `new_fool__run_to_stop` | 143_02 | 0.0-1.73 | 52 | 0 | pass | pass | pass |  | OK |
| `new_fool__run_start` | 143_03 | 0.0-2.0 | 60 | 0 | pass | pass | pass |  | OK |
| `new_fool__sit_down_get_up` | 143_18 | 0.0-6.27 | 188 | 0 | pass | pass | 4 fr | chair (seat) | BROKEN (minor) - planted foot hovers up to 1.3 cm; planted foot slides 1.33 cm (pivot/shuffle) |
| `new_fool__get_up_from_chair` | 111_09 | 0.0-6.57 | 197 | 0 | pass | pass | 1 fr | chair (seat) | BROKEN (minor) - planted foot slides 2.42 cm (pivot/shuffle) |
| `new_fool__sit_stool_stand_up` | 13_01 | 0.0-16.0 | 481 | 83 | pass | pass | pass | seat + rung blocks | BROKEN - body parts overlap: r_hand x r_thigh 83 fr (mesh 8.19 cm) |
| `new_fool__sit_on_stool` | 141_17 | 0.0-4.7 | 141 | 6 | 5 fr | pass | 24 fr | seat + rung blocks | BROKEN - 5 jitter frame(s) (RightFoot: buzz 0.88 mm / 2.7 deg); body parts overlap: r_forearm x torso 5 fr (mesh 13.36 cm), l_thigh x r_thigh 1 fr (mesh 18.68 cm); planted foot hovers up to 12.9 cm |
| `new_fool__climb_ladder` | 143_37 | 0.0-4.6 | 138 | 0 | pass | pass | pass | ladder | BROKEN - visual review: the fitted ladder sits under/through the body (rungs cross the torso) and the hands reach into the air instead of gripping rungs; the scan only tests the body INSIDE the thin rails/rungs |
| `new_fool__climb_ladder_2` | 13_33 | 0.0-12.5 | 375 | 0 | pass | pass | pass | ladder | BROKEN - visual review: same as climb_ladder (ladder through the torso, hands not on the rungs) |
| `new_fool__climb_stairs` | 143_17 | 0.0-5.27 | 158 | 13 | pass | pass | pass | step blocks | BROKEN - body parts overlap: r_hand x r_thigh 12 fr (mesh 7.97 cm), l_shin x r_shin 1 fr (mesh 2.87 cm) |
| `new_fool__climb_stairs_2` | 111_27 | 0.0-12.1 | 363 | 4 | pass | pass | pass | step blocks | BROKEN (minor) - visual review: the fitted step blocks form a jumbled pile, not a staircase; build real stairs from the contact heights before use |
| `new_fool__jump_forward` | 143_05 | 0.0-2.83 | 85 | 0 | pass | pass | pass |  | OK |
| `new_fool__jump_up` | 13_39 | 0.0-2.93 | 88 | 0 | pass | pass | pass |  | OK |
| `new_fool__jump_vertical` | 16_01 | 0.0-2.7 | 81 | 0 | pass | pass | pass |  | OK |
| `new_fool__fall_on_face` | 90_16 | 0.0-6.03 | 181 | 0 | pass | pass | pass |  | OK |
| `new_fool__fall_banana_slip` | 90_17 | 0.0-5.07 | 152 | 0 | pass | pass | pass |  | OK |
| `new_fool__fall_rug_pull` | 90_18 | 0.0-3.3 | 99 | 0 | pass | pass | pass |  | OK |
| `new_fool__get_up_from_floor` | 111_06 | 0.0-12.7 | 381 | 0 | pass | pass | pass |  | OK |
| `new_fool__get_up_from_floor_2` | 111_08 | 0.0-12.8 | 384 | 17 | pass | pass | pass |  | BROKEN - body parts overlap: l_thigh x r_thigh 17 fr (mesh 21.34 cm) |
| `new_fool__lay_down` | 111_12 | 0.0-13.5 | 405 | 13 | 41 fr | 19 fr | pass |  | BROKEN - body below the floor on 5 frames (max 10.2 cm); knee bends backward (mocap.check) on LeftKnee_backwards: 8 fr; CLAUDE 10.2 joint limit exceeded on 19 frames (e.g. LeftKnee 144.3 deg); 41 jitter frame(s) (LeftFoot: buzz 1074.31 mm / 168.33 deg) |
| `new_fool__wave` | 143_25 | 0.0-5.5 | 165 | 0 | pass | pass | pass |  | OK |
| `new_fool__wave_hello` | 141_16 | 0.0-2.5 | 75 | 0 | 1 fr | pass | pass |  | BROKEN (minor) - 1 jitter frame(s) (LeftFoot: buzz 0.98 mm / 2.11 deg) |
| `new_fool__shrug` | 141_21 | 0.0-2.27 | 68 | 16 | pass | pass | 1 fr |  | BROKEN - body parts overlap: l_hand x l_thigh 16 fr (mesh 6.38 cm); planted foot slides 1.59 cm (pivot/shuffle) |
| `new_fool__shrug_2` | 111_25 | 0.0-2.43 | 73 | 0 | pass | pass | pass |  | OK |
| `new_fool__point_direct_traffic` | 13_27 | 0.0-12.0 | 361 | 0 | pass | pass | 2 fr |  | BROKEN (minor) - planted foot hovers up to 2.2 cm |
| `new_fool__handshake` | 141_23 | 0.0-2.13 | 64 | 0 | pass | pass | pass |  | OK |
| `new_fool__high_five` | 141_22 | 0.0-1.67 | 50 | 0 | pass | pass | pass |  | OK |
| `new_fool__typing_laptop` | 79_85 | 0.0-8.77 | 263 | 0 | pass | pass | 1 fr |  | BROKEN (minor) - planted foot slides 1.59 cm (pivot/shuffle) |
| `new_fool__write_whiteboard` | 79_31 | 0.0-4.83 | 145 | 0 | pass | pass | pass |  | OK |
| `new_fool__phone_answer` | 79_36 | 0.0-4.33 | 130 | 0 | pass | pass | pass |  | OK |
| `new_fool__drink_coffee` | 79_41 | 0.0-9.23 | 277 | 0 | pass | pass | 2 fr |  | BROKEN (minor) - planted foot hovers up to 1.2 cm; planted foot slides 2.27 cm (pivot/shuffle) |
| `new_fool__tv_channel_surf` | 79_75 | 0.0-10.77 | 323 | 0 | pass | pass | pass |  | OK |
| `new_fool__drive` | 79_76 | 0.0-10.47 | 314 | 0 | pass | pass | pass |  | OK |
| `new_fool__pick_up_box` | 143_11 | 0.0-5.5 | 165 | 0 | pass | pass | pass |  | OK |
| `new_fool__stretch_yawn` | 143_30 | 0.0-3.1 | 93 | 0 | pass | pass | pass |  | OK |
| `new_fool__idle` | 141_20 | 0.0-6.0 | 181 | 1 | 12 fr | pass | 3 fr |  | BROKEN - 12 jitter frame(s) (LeftFoot: buzz 237.0 mm / 39.55 deg); body parts overlap: l_shin x r_shin 1 fr (mesh 4.22 cm); planted foot hovers up to 7.3 cm |
| `new_fool__idle_pacing` | 143_29 | 0.0-9.0 | 270 | 0 | pass | pass | pass |  | OK |
| `new_fool__idle_standing` | 111_28 | 7.0-15.9 | 267 | 0 | pass | pass | pass |  | OK |
| `new_fool__look_around` | 139_01 | 0.0-9.1 | 273 | 0 | pass | pass | pass |  | OK |
| `new_fool__laugh` | 79_70 | 0.0-6.37 | 191 | 0 | pass | pass | pass |  | OK |
| `new_fool__cry` | 79_72 | 0.0-7.97 | 239 | 4 | pass | pass | pass |  | BROKEN (minor) - body parts overlap: r_hand x torso 4 fr (mesh 8.58 cm) |
| `new_fool__argue` | 80_48 | 0.0-9.6 | 288 | 0 | pass | pass | 1 fr |  | BROKEN (minor) - planted foot slides 3.38 cm (pivot/shuffle) |
| `new_fool__sad` | 142_15 | 0.0-12.0 | 361 | 0 | pass | pass | pass |  | OK |
| `new_fool__joy` | 142_09 | 0.0-12.0 | 361 | 0 | pass | pass | 1 fr |  | BROKEN (minor) - planted foot slides 1.87 cm (pivot/shuffle) |
| `new_fool__scared` | 142_16 | 0.0-12.0 | 361 | 0 | pass | pass | pass |  | OK |
| `new_fool__idle_still` | 113_21 | 0.0-11.4 | 342 | 0 | pass | pass | pass |  | OK |
| `new_fool__cheer` | 79_69 | 2.5-6.83 | 130 | 0 | pass | pass | pass |  | OK |
| `new_fool__walk_frustrated` | 17_01 | 0.0-12.0 | 361 | 0 | pass | pass | pass |  | OK |
| `new_fool__walk_frustrated_2` | 17_02 | 0.0-12.0 | 361 | 0 | pass | pass | pass |  | OK |
| `new_fool__buy_handover` | 79_16 | 0.0-6.0 | 180 | 0 | pass | pass | 5 fr |  | BROKEN (minor) - planted foot hovers up to 1.8 cm; planted foot slides 1.99 cm (pivot/shuffle) |
| `new_fool__pay_handover` | 80_06 | 0.0-8.03 | 241 | 0 | pass | pass | pass |  | OK |
| `new_fool__pass_object` | 22_13 | 0.0-7.67 | 230 | 0 | pass | pass | pass |  | OK |
| `new_fool__binoculars` | 79_78 | 0.0-10.6 | 318 | 0 | pass | pass | pass |  | OK |
| `new_fool__look_at_device` | 79_80 | 0.0-8.23 | 247 | 0 | pass | pass | pass |  | OK |
| `new_fool__two_hand_work` | 80_17 | 0.0-12.0 | 360 | 0 | pass | pass | pass |  | OK |
| `new_fool__point` | 80_14 | 0.0-14.47 | 434 | 0 | pass | pass | 1 fr |  | BROKEN (minor) - planted foot slides 1.81 cm (pivot/shuffle) |
| `new_fool__quarrel` | 18_10 | 0.0-15.07 | 452 | 0 | pass | pass | pass |  | OK |
| `new_fool__jockey_ride` | 111_15 | 0.0-2.27 | 68 | 0 | pass | pass | pass |  | OK |
| `new_fool__kneel` | 23_03 | 0.0-6.77 | 203 | 0 | pass | pass | 44 fr |  | BROKEN (minor) - planted foot hovers up to 1.2 cm |
| `new_fool__place_object` | 69_72 | 0.0-9.47 | 284 | 5 | pass | pass | 51 fr |  | BROKEN - body below the floor on 5 frames (max 2.2 cm); planted foot hovers up to 1.6 cm; planted foot slides 2.59 cm (pivot/shuffle) |
| `new_fool__drag_heavy` | 81_07 | 4.0-10.0 | 181 | 0 | pass | pass | pass |  | OK |
| `new_fool__sit_ground` | 82_05 | 0.0-14.0 | 421 | 0 | pass | pass | pass |  | OK |
| `new_fool__surprised` | 120_15 | 3.0-6.5 | 106 | 0 | pass | pass | pass |  | OK |
| `new_fool__laugh_2` | 80_44 | 0.0-7.77 | 233 | 0 | pass | pass | pass |  | OK |
| `new_fool__dig` | 79_04 | 0.0-7.6 | 228 | 0 | pass | pass | pass |  | OK |
| `new_fool__dig_hole` | 80_05 | 0.0-9.67 | 290 | 0 | 1 fr | pass | 1 fr |  | BROKEN (minor) - 1 jitter frame(s) (LeftFoot: buzz 2.08 mm / 0.31 deg); planted foot slides 1.66 cm (pivot/shuffle) |
| `new_fool__idle_stand` | 113_21 (idle_still, 0.85x) | 0.5-11.0 | 372 | 0 | pass | pass | pass |  | OK |
| `new_fool__idle_sit` | 111_09 (seated start, 0.55x, ping-pong) | 0.0-1.5 | 165 | 0 | pass | pass | pass | chair (seat) | OK |
