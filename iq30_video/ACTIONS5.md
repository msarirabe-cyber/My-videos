# iq30 scene 5 (hospital) - ACTION TABLE (UPDATES 2026-11-29 rule 2)
Times from Whisper (scene5_words.json). 24 fps, frame = round(t*24)+1. Hard cuts between shots (owner). Script: scripts/shot5.py, scripts/s5lib.py.
"IK" = the clip's own pose with only the named arm pinned to a contact (mocap.arm_ik on the clip arrays) - no hand-keyed limbs.

| Shot | Time | Character | Action | Mocap clip -> bones | Hands / contacts | Face |
|---|---|---|---|---|---|---|
| 1 | 0.00-3.30 | - | hospital front, ambulance parked crooked across the walk in front of the doors; low push-in to the entrance | - | - | - |
| 2a | 3.30-5.96 | surgeon | raises the fork (right) and banana (left) to his chest as "fork" is said (both rise together - no clip raises one hand then the other) | look_at_device 79_80 (all bones) | fork / banana Child Of the hand bones, fingers curled round them | neutral |
| 2a-2b | 3.30-8.84 | OR patient | lies still on the bed under a green sheet up to his chin, eyes on the surgeon | lie_back_get_up 139_18 first 0.7 s, held | hands under the sheet | scared, blinks |
| 2b | 5.96-8.84 | surgeon | keeps both items up and looks fork -> banana -> fork -> banana (eyes/head lead) on "can't decide which one" | look_at_device hold + head turns (allowed) | same | shocked (confused) over the mask |
| 3 | 8.84-11.76 | nurse | kneels at the bedside wrapping the cast on his healthy LEFT leg; cast grows ankle -> knee 9.0-10.75; smiles when done | kneel 23_03 (kneeling part) ; both arms IK onto the cast surface, hands circle the leg | palms on the cast | neutral -> smile 10.95 |
| 3 | 8.84-11.76 | ward patient | lies with the ice pack on his hurt RIGHT knee; on "wrong legs" lifts his head and shoulders to look at the cast (simplified: no lying-and-pointing clip - he looks instead of points) | lie_back_get_up_2 140_08 0-0.6 s held -> 1.2-2.3 s | ice pack Child Of right shin, resting on the knee | neutral -> shocked 10.9 |
| 4 | 11.76-16.92 | ward patient | stands on underarm crutches (cast on the wrong leg), takes the lollipop with his right hand at 14.35, grins, then turns and hobbles off on the crutches | idle_still 113_21 -> walk_sad (turn -90, 0.9x); right arm IK to the hand-over point and back to the grip | crutch tops in the armpits, tips on the pavement (they step with the opposite foot), hands on the grips (IK), lollipop Child Of right hand | neutral -> big grin 14.6 |
| 4 | 11.76-16.92 | doctor | holds the lollipop at his chest, hands it over (left arm IK to the meeting point), pats the patient's head at 15.2 (two small pats) | idle_still -> look_at_device -> point 80_14 (right arm raise), right arm IK onto the crown | lollipop Child Of left hand until the hand-over | smile |
