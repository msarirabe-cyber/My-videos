# iq30 scene 2B "30 IQ" - ACTION TABLE (UPDATES 2026-11-29 rule 2)
Whisper word times: scene2b_words.json. 24 fps, 13.40 s, hard cuts at 3.60 / 5.80 / 8.20. All body motion = CMU mocap via mocap.apply; sideways lean removed (upright()).

| Shot | Time | Character | Action | Mocap clip (bones) | Hands touch | Face |
|---|---|---|---|---|---|---|
| 1 | 0.00-3.60 | You | brushing his teeth at the open bathroom window, grinning | drink_coffee 1.0-4.4 s (+0.6 s hold), full body; right forearm IK holds the brush at the mouth (same as scene 2 shot 7) | right fist around the toothbrush handle | big grin, blink 1.4 s |
| 1 | 0.00-3.60 | Lamp-post walker (psx_high_school, red jacket) | walks along the sidewalk straight into a lamp post at 2.55 s, stops dead | walk 0.4-2.95 s -> idle_still (0.15 s blend), full body; body front stops AT the pole surface | - | - |
| 1 | 0.00-3.60 | Hose man (psx_male_02, green jacket) | waters a parked car with a garden hose | idle_still, full body; right forearm IK holds the nozzle forward at chest height | right fist around the brass nozzle | - |
| 1 | 0.00-3.60 | Hydrant walker (psx_high_school, yellow jacket) | "walks" a fire hydrant on a leash: leans back and pulls, it doesn't move (replaces the dog gag: the dog model has no skeleton) | drag_heavy 4.5-8.1 s, full body | both fists around the leash end | - |
| 2 | 3.60-5.80 | (no people) | owner 2026-12-02: the retro TV in the living room; its screen graph (made from reference/ps1_tv_iq_graph.png) draws flat at 100 (3.60-4.00), crashes to 30 on "70" (4.06-4.70), red dot + red 30 pop at 4.70, slight flicker | - | - | - |
| 3 | 5.80-8.20 | You | walks to the bathroom door, misses the opening and bonks his forehead on the door frame at 6.62 ("wonder"), stops, grins | walk 0.4-1.22 s -> idle_still (0.15 s blend); forehead stops at the frame face | - | smile -> shocked at the bonk -> blink -> big grin |
| 4 | 8.20-13.40 | You | stands on the threshold of his building's open double door looking out at the street, shrugs on "weird" (11.9) | idle_still 0.5-4.05 s -> shrug 0.6-2.6 s (0.4 s blend), full body | hands relaxed at his sides | smile -> sad/unsure from 11.85 |
| 4 | 8.20-13.40 | Cone-hat man (psx_male_02, blue jacket) | walks past on the sidewalk wearing a traffic cone as a hat | walk, full body; cone parented to the head bone, lowered until its inner wall touches the skull | - | - |
| 4 | 8.20-13.40 | car | a car drives along the sidewalk left -> right | - (vehicle) | - | - |

Changed from SCENE2B_PLAN.txt: the dog gag became a man walking a fire hydrant (no rigged dog in the asset library); "walks out" at the end of shot 3 is dropped (no clean mocap for a side-step through the door) - shot 4 finds him at the front door. Opening the front door with his hands was tried with arm IK and failed the hand-contact/no-shaking scans (no mocap clip for pushing a door), so per UPDATES 2026-11-29 #1 it is simplified: the double door already stands open when we cut in. Shot 2 changed to the TV graph (owner, main 2026-12-02).
