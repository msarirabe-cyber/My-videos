# Scene 13 - action table (every human body movement is CMU mocap via s10lib.Actor; lower body = idle_still unless noted)
| Shot | Character (model) | Action | Mocap clip (bones it drives) | Hands touch |
|---|---|---|---|---|
| 1a | operator (psx_male_02 medic) | bashes the desk keys with a banana, 3x a second | idle_standing (upper body) + arm IK to the key row (left arm), small up/down offsets | left hand grips the banana (Child Of hand, auto-grip, 0-3 mm seat) |
| 1b | water worker (psx_high_school medic) | holds a fishing rod over the tank | idle_standing (upper body) + both-arm IK to the rod in front of the hips | right hand grips the rod butt, left hand on the rod above it |
| 1c | controller (psx_male_02 suit) | takes a bite of a donut | eating_dinner 4.3-5.9 s (upper body; legs idle_still) | left hand grips the donut |
| 1d | operator | stares at the panel, scratches his head | idle_standing -> comb_hair -> idle_standing (upper body) | right/left hand on the back of his head (clip), banana on the desk |
| 4 | switch man 1 (psx_high_school purple) | flicks the switch up and down with his index finger | idle_standing (upper body) + right-arm IK to the toggle, 1 Hz up/down | index fingertip on the toggle (mesh tip 6 mm off the toggle face, measured on the evaluated mesh), other fingers curled |
| 4 | switch man 2 (psx_man driver) | studies the switch through a magnifier | idle_standing + left-arm IK (magnifier between eye and switch) | left hand grips the magnifier handle |
| 4 | switch man 3 (psx_male_02 walker) | pushes a lamp plug into a loaf of bread | idle_standing + right-arm IK, 0.9 Hz push | right hand grips the plug; pins go into the bread |
| 5 | sun crowd x5 (sun_a, sun_b, sun_reach, sun_c, argue_b) | watch the sun; small startled jump when it goes (each 0.08 s later) | idle_standing -> surprised (4.38-4.95 s of the clip) -> idle_standing | - |
| 5 | sun_reach (psx_high_school None) | reaches up as if flipping a switch in the sky | + right-arm IK overhead, small up/down flick | index finger extended, others curled |
Faces: neutral/blank in calm beats; sad (confused) on the operator in 1d and switch man 1; smile on the donut man; shocked for 1.5 s on the crowd when the sun drops.
