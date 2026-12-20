# Bokito video - action table (UPDATES 2026-11-29 rule 2): every body motion comes from a mocap clip

| beat | who | action | clip (mocap/clips) | bones | hands touch |
|---|---|---|---|---|---|
| 1 | baby Bokito | lies/sits in straw, small breathing, blinks | ape_squat (slowed 0.5) | all | straw (fists planted) |
| 1 | mother gorilla | sits hunched beside him | ape_crouch 0-8 s | all | knuckles on straw |
| 2 | Yvonne | stands at the glass, still, staring; tiny weight shifts | idle_still | all | nothing (arms relaxed) |
| 3 | - | album opens and flips by itself (no hands) | - | - | - |
| 4 | Yvonne | drives behind the truck | drive (seated, wheel) | all | both hands ON the wheel rim (10 and 2), auto-grip |
| 5 | Yvonne | walks to the glass, presses right hand flat on it, stares, smiles | walk_casual -> pass_object (reach) -> idle_still | all (reach: right arm) | right palm flat ON the glass (0-3 mm, mocap.fix_hands) |
| 5 | husband | stands beside her, hands in front / relaxed, looks at the gorilla | idle_standing | all | nothing |
| 5-8 | Bokito | sits behind the glass, stares at her; brow drop = head lowers, shoulders rise (face has no brow shapes) | ape_squat / ape_crouch | all (neck/head locked) | knuckles on grass |
| 7 | Bokito | one chest beat | ape_display 3.3-4.3 s (arms up) - closest clip; fists to chest by arm IK | arms | fists ON his chest |
| 8 | keeper | walks up, raises a flat palm / waves her back, points to his eyes | walk_casual -> wave (one wave) -> point | all / arms | nothing |
| 8 | Yvonne | turns to the keeper, turns back to the glass, smiles | idle_still + head turn (allowed by hand) | head | right hand back on the glass |
| 9 | Yvonne + husband | turn and walk away along the path, side by side | walk_casual (looped) | all | nothing (or holding hands: two-hand contact) |
| 9 | Yvonne + husband | startle at the splash, turn back | surprised (first 0.5 s) | all | - |
| 10 | Bokito | climbs out of the moat, knuckle-runs / charges on all fours | bear_walk (path warp, faster) / run (gorilla_short style) | all | knuckles ON the ground every stance |
| 10 | visitors (3) | scream, back away / run | scared, run, walk_backwards | all | - |
| 11 | Bokito | grabs her forearm, pulls her across the grass while walking backward | drag_heavy (4-10 s) | all | his hand closed AROUND her forearm (auto-grip) |
| 11 | Yvonne | falls, is pulled along on the ground (kept wide / half hidden, non-graphic) | fall_on_face -> lay_down | all | her arm held by him |
| 11 | keepers (2) | run in | run | all | - |
| 12 | Yvonne | lies in a hospital bed, upper body raised, smiles, talks | lay_down end pose -> getup_back 1.4-2.4 (sitting up a little) held; talking via face capture | all | hands resting on the blanket |
| 12 | reporters (3) | stand by the bed holding microphones toward her | idle_still + pass_object (arm out) | right arm | mic in the right hand (auto-grip) |
| 13 | Bokito (photo) | behind his glass, still, staring | ape_crouch | all | knuckles on grass |
