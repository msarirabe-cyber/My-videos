# ACTIONS - every beat, the mocap clip that drives it (UPDATES 2026-11-29 rule 2)

Character: Cool Man (MakeHuman, idiot_home). Only him. Phone always in the LEFT hand.

| Beat | Action | Clip (clips.csv) + section | Bones driven | Hands touch |
|---|---|---|---|---|
| 1 | holds the phone out over the toilet, lets go | pass_object 1.9-3.2 s (left arm reaches out with an object), speed 0.7 | whole body (mocap); fingers open at the release (finger pose) | left: phone (auto-grip) until the release |
| 2 | bends, fishes the phone out of the bowl, lifts it | place_object 2.45-4.3 s (bend + pick up, left hand) | whole body; left wrist nudged onto the phone (arm IK, contact only) | left: phone (grip from the pick) |
| 3 | seated, types on the laptop, frowns | typing_laptop 2.2-5.0 s (seated typing) | whole body; chair moved under him | both hands: fingertips on the keys; face: disappointed |
| 4 | (screen close-up - he is not seen) | - | - | - |
| 5 | pours rice from the bag into the bowl, sets the phone in it | two_hand_work 1.6-3.0 s (two hands together at waist height) -> place_object 6.9-8.3 s (place down, left hand) | whole body; wrists nudged onto the bag / bowl (contact) | both: bag (grip); left: phone placed into the rice |
| 6 | lifts the phone from the rice, looks at it, taps the counter | look_at_device 1.2-3.0 s (holds a small item at chest, looks at it) | whole body; right hand onto the counter (contact); right index finger taps (finger keys) | left: phone; right: fingertip on the counter |
| 7 | turns to the oven, bends, opens the door, puts the phone in, shuts it | walk 3.0-4.0 s (180 deg turn) -> place_object 2.45-3.9 s (bend, reach low) | whole body; left hand on the door handle then the rack (contact IK); door follows the hand | left: handle, phone onto the rack |
| 8 | jumps back with hands up | surprised 4.0-5.4 s (startled jump back) -> idle hold | whole body; face: shock | none |
| 9 | (wide burning kitchen) | idle_standing (calm, far from the fire) | whole body | none |

No clip = no action: there is no clip for pulling an oven door by its handle, so the door is opened by the left hand riding a low reach (place_object bend) with the hand locked to the handle while the door swings - a contact constraint on top of mocap, not a hand-keyed motion.
