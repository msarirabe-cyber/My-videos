# ACTIONS - every beat, every character (all body motion = CMU mocap, mocap/clips.csv)

| Beat (s) | Character | Action | Mocap clip (section) | Bones driven | Hands touch |
|---|---|---|---|---|---|
| 0-3.1 | Jake | seated at the date, calm | get_up_from_chair (CMU 111_09, 0.35-1.75 s, 0.45x) | whole body | right hand forward over the table, by the glass |
| 0.22, 1.46 | Jake | hiccup jolts | surprised (CMU 120_15) startle, additive | torso, neck, head, shoulders | - |
| 2.0-2.5 | Jake | reaches and grabs the glass | drink_coffee (CMU 79_41) 1.56-1.62 | right arm (replace) | fingers wrap the glass (auto-grip) |
| 2.5-3.6 | Jake | lifts glass, feet back, turns 65 deg to the open floor, stands up | drink_coffee + get_up_from_chair (2.7-3.8, 1.3x, turn) | whole body / right arm | glass in right hand |
| 3.6-4.6 | Jake | bends over, upside down | bend_over (CMU 14_20, 1.3-1.8) | whole body | glass in right hand |
| 4.4-10.4 | Jake | holds the bend, drinks from the far rim | bend_over (held 1.8-1.95), drink_coffee sips 2.15-7.3 | whole body / right arm + IK contact fix (rim on lips) | glass |
| 10.4-11.2 | Jake | straightens up | bend_over 1.95-2.5 | whole body | glass |
| 11.2-14.5 | Jake | stands, relieved, looks at MJ | idle_standing (CMU 111_28) + drink_coffee 8.3 (glass held at chest) | whole body / right arm | glass |
| 0-14.5 | MJ | seated at the table, watches him | get_up_from_chair seated section (0-1.2 s at 0.085x) | whole body | hands on her lap/thighs |

Allowed extras on top (CLAUDE 11): faces (shape keys + jaw), head turns toward the other person (yaw only, no tilt), eye targets,
finger curl for the grip, the glass attached to the hand, arm IK contact correction for the drink (like mocap.fix_hands).
Faces: Jake jolt (0.22, 1.46) -> embarrassed -> focused -> gulp (drinking) -> grin (11.05). MJ amused -> surprised (1.6) -> amused
-> confused (bend) -> amused -> laugh (11.35). No blinks (owner).
