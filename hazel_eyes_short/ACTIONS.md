# hazel_eyes_short - actions (every body motion is real CMU mocap)

| Beat | Who | Clip | Bones | Hands touch |
|---|---|---|---|---|
| 1-4 | the man | idle_standing (111_28) whole body, only its calm stretches (hands relaxed by his sides) | whole body | nothing |
| 5-9 | the man | upper body look_at_device (79_80) (phone up 1.55 s before the tap), legs stay in idle_standing; head kept level | upper body (mixseq) | left hand: phone (fingers curl until they touch it, thumb on its side); right index taps Subscribe (IK to the button, 2 cm over it, down, up) |
| all | the teen boy | idle_standing (111_28) calm stretches, head level and looking ahead | whole body | nothing (hands hang relaxed) |
| all | 18 others in the row | idle_standing calm stretches, each from a different start | whole body | nothing |
| all | crowd of ~860 | calm playlists (look around, phone, shrug, point, standing) on instanced prototypes | whole body | nothing |

Faces (shape keys): the man has relaxed lids and no blink during his eye close-up, smooth blinks after (CC keys).
The teen blinks before the hum; from "hum" his lips press together (mouthClose 0.25, mouthPress 0.35), cheeks a touch
full (cheekPuff 0.12), eyes half closed (0.35), inner brows up a little (0.25) - all eased over ~0.3 s.
Nose clip: rigid prop parented to his head bone; pads 0.5 mm off the skin, band 2.7 mm off the skin (checked at build).
