# Scene 15: action table

All human body motion comes from CMU mocap. Clips come from mocap/clips.csv and are applied with s10lib.Actor or person_travel. By hand: finger curls for grips, faces, head look-at and small head turns.

| Shot | Character (role / model) | Action | Mocap clip(s) | Bones driven | Hands touch |
|---|---|---|---|---|---|
| 1b-2 | waker (psx_male_02, iq30 outfit) | lies in bed -> sits up -> stretches, arms up and down -> turns his head to the window | lie_back_get_up 1.30-2.60 (hips + legs, held seated) + stretch_yawn 0.55-2.0, 2.55-3.1 (upper body) | legs/hips: lie_back_get_up; spine/arms/head: stretch_yawn; head turn: look_at (shot 2) | nothing (hands free, relaxed) |
| 3b | cone_man (psx_male_02 driver) | strolls along the sidewalk | walk_casual | whole body | nothing; the cone hat sits on his head (Child Of the head bone) |
| 3b | starer (psx_high_school purple) | watches him pass (eyes/head follow), then pats his own head | idle_standing -> comb_hair | upper body from comb_hair, legs from idle_still (masked) | right hand pats the top of his own head |
| 4 | diner_a..d (male02 attacker, hs walker, man driver, hs medic) | stand at the high cafe tables looking down at the bowl, then pull back in disgust | idle_standing (+ shrug for diner_a) | upper body (masked); head pulls back = tilt | nothing (hands off the table) |
| 5 | think_a..d, diner_a/b, walker_a..c | look ahead, then slowly put a hand on the head/forehead and freeze | idle_standing -> comb_hair (hand to head, held) | upper body masked | hand on top of / front of the head |
| 6 | walker_a, walker_b, walker_c, walker_e, think_a | walk to work along both sidewalks | walk / walk_casual / walk_basic | whole body | nothing |
| 6 | You (scene 2 model) | stands in his bathroom at the window, grinning, toothbrush in fist | idle_standing | upper body masked | toothbrush in the right fist |
| 7a | You | bends to the open toilet and dips the brush into the brown paste, straightens and starts brushing | place_object 2.2-3.7 -> drink_coffee (hand to mouth) | whole body; right forearm IK to the paste, then to the mouth corner (small brushing strokes) | toothbrush gripped in the right fist the whole shot |
| 7b | You | brushes with a big grin, then grins into the lens | drink_coffee (hand-to-mouth hold) | whole body; right forearm IK to the mouth | toothbrush in the right fist |

## Simplifications
- **The woman** who pats her head (3b) is played by a man: no adult female PSX body is allowed.
- **Cafe diners (4)** stand at the scene 11 high bistro tables. There is no sitting cafe set, and the high tables keep the bowls at eye level.
- **"Every table":** each table has one bowl.
- **Disgust:** the PSX faces have no disgust face, so the closest one is used: 'angry' (brows down), plus the head pulling back.
