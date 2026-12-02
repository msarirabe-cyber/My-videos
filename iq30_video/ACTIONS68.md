# Scenes 6-8 - action table (UPDATES 2026-11-29 rule 2)
Every body movement = CMU mocap (mocap/clips.csv). Allowed by hand: finger curl for grips, face texture swaps, IK only to put hands ON a held stick.

## Scene 6
| Beat (s) | Character | Action | Mocap clip (bones it drives) | Hands touch |
|---|---|---|---|---|
| 0.00-4.40 shot 1 | the guy (protest leader body, psx_high_school) | stands on the sidewalk, calm, small head moves; blinks 0.9 s, 3.5 s | idle_still 1.0-5.7 s (all bones); upright() removes sideways neck/spine lean | nothing (arms hang) |
| 2.30-4.40 | dream bubble | grows (5 f), holds, pops (4 f) | - (prop) | - |
| 4.40-7.70 shot 2 | leader | marches toward camera carrying the giant inflatable foot on a pole | walk 0.5-4.0 s (hips, legs, spine, head) + look_at_device 2.0-5.5 s (arms, re-expressed on the walking chest); arm IK puts both wrists on the pole (right low, left high) | both hands round the pole, fingers curled (hs rig has finger bones) |
| 4.40-7.70 | 4 protesters (psx_man, male_02 x2, high_school) | march with blank cardboard signs | same as leader | both hands on the sign stick (male_02 / psx_man hands have no finger bones: closed PS1 mitten hands touching the stick) |
