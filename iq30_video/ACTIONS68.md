# Scenes 6-8 - action table (UPDATES 2026-11-29 rule 2)
Every body movement = CMU mocap (mocap/clips.csv). Allowed by hand: finger curl for grips, face texture swaps, IK only to put hands ON a held stick.

## Scene 6
| Beat (s) | Character | Action | Mocap clip (bones it drives) | Hands touch |
|---|---|---|---|---|
| 0.00-4.40 shot 1 | the guy (protest leader body, psx_high_school) | stands on the sidewalk, calm, small head moves; blinks 0.9 s, 3.5 s | idle_still 1.0-5.7 s (all bones); upright() removes sideways neck/spine lean | nothing (arms hang) |
| 2.30-4.40 | dream bubble | grows (5 f), holds, pops (4 f) | - (prop) | - |
| 4.40-7.70 shot 2 | leader | marches toward camera carrying the giant inflatable foot on a pole | walk 0.5-4.0 s (hips, legs, spine, head) + look_at_device 2.0-5.5 s (arms, re-expressed on the walking chest); arm IK puts both wrists on the pole (right low, left high) | both hands round the pole, fingers curled (hs rig has finger bones) |
| 4.40-7.70 | 4 protesters (psx_man, male_02 x2, high_school) | march with blank cardboard signs | same as leader | both hands on the sign stick (male_02 / psx_man hands have no finger bones: closed PS1 mitten hands touching the stick) |
| 7.70-10.70 shots 3a/3b | eater (high_school, blue) | holds the bowl palm-up in his left hand, picks a clipping and eats it | idle_still (body), look_at_device (left arm, forearm twisted palm-up within 85 deg), drink_coffee (right arm) + eased wrist IK to the mouth 8.85-9.55 s | bowl ON the left palm (Child Of hand); clipping between right fingers 8.25-9.3 s |
| 9.70-10.70 shot 3b | macro hand (psx_rigged_hand) | holds one curved clipping up to the lens | none - static pinch pose (finger curl only) | clipping between thumb and index pads |
| 10.70-12.70 shot 4 | passerby (male_02, brown) | looks at the crowd, small confused shrug | idle_still -> shrug_2 -> idle_still | two paper bags hang from his hands (follow the hand position, hang straight) |
| 12.70-14.00 shot 5 | leader | looks at his sign (head turn), flips it 180 deg, sheepish shrug | idle_still body, look_at_device right arm (holds the stick), shrug (left arm lets go) | right hand on the stick the whole time |
| 14.00-16.50 shot 6 | 5 protesters | chant with fists/signs up, chewing | cheer 3.0-4.5 s slowed x0.65 (arms up), signs ride in the right fist | right hand on the stick |
All motion: Gaussian-smoothed (no jitter), knees never backwards (fix_knees), feet grounded (fix_floor), sideways neck/spine lean removed (upright).
Known limit: psx_male_02 / psx_man hands have no finger bones -> PS1 mitten hands placed with the palm on the stick (6-7 cm wrist-to-stick axis, measured every frame).
