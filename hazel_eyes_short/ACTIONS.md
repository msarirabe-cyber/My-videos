# hazel_eyes_short - actions (every body motion is real CMU mocap)

| Beat | Who | Clip | Bones | Hands touch |
|---|---|---|---|---|
| 1-3 | the woman | idle_still (113_21) whole body, a calm stretch (hands relaxed by her sides) | whole body | nothing |
| 4-5 | the woman | upper body look_at_device (79_80) from 6.3 s (phone up 1.55 s before the tap), legs stay in idle_still | upper body (mixseq) | left hand: phone (fingers curl until they touch it, thumb on its side); right index taps Subscribe (IK to the button, 2 cm over it, down, up) |
| all | the teen boy | idle_still (113_21) whole body, head level and looking ahead | whole body | nothing (hands hang relaxed) |
| all | 18 others in the row | calm playlists (idle_standing, idle_still, shrug_2) | whole body | nothing |
| all | crowd of 1,380 | lively playlists (point, laugh, look around, phone, shrug, wave, cheer) on instanced prototypes | whole body | nothing |

Faces (shape keys): the woman has relaxed lids and no blink during her eye close-up, smooth blinks after (ARKit keys).
The teen blinks before the hum; from "hum" his lips press together (mouthClose 0.25, mouthPress 0.35), cheeks a touch
full (cheekPuff 0.12), eyes half closed (0.35), inner brows up a little (0.25) - all eased over ~0.3 s.
Nose clip: rigid prop parented to his head bone; pads 0.5 mm off the skin, band 2.7 mm off the skin (checked at build).
