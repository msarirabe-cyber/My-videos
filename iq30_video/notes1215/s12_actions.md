# Scene 12 - action table (every human body move is CMU mocap via s10lib Actor; animals are hand-posed, no animal mocap exists)

| Shot | Character | Action | Drives it | Bones | Hands touch |
|---|---|---|---|---|---|
| 1 | German shepherd | ears laid back -> snap up (f6-13), head lifts and turns slightly toward the owner | hand-keyed eased poses (dog rig recovered from the USDZ) | ears, neck1/2, head | - |
| 1 | 2 crows (scaled 1.3 = big crows/ravens, so they read from inside) | perched on the ledge right of the dog, heads turn to the room at ~1.5 s, small settle | hand-keyed (built crow rig) | head | - |
| 1 | raccoon | standing on the ledge (hind legs), head turns to the room at ~1.6 s | hand pose from raccoon reference | neck, head | - |
| 2a | owner (dog_owner) | sits on the sofa, gnaws the remote held crosswise in BOTH hands at his mouth (slides it sideways like a corn cob, chin up), then holds it up in front of his eyes | mocap eating_dinner (upper body) + legs held in the seated frame of get_up_from_chair (masked, s12lib.SitActor); both hands IK onto the remote's ends | spine..hands | both hands grip the remote (autogrip both, seat right, 0-3 mm) |
| 2a | dog | watches the owner, small breathing nod | hand-keyed | neck, head, ears | - |
| 2b | owner | at the TV unit, brings the remote over the toaster slot, pushes it in, wiggles it | mocap idle_standing + right hand IK onto the slot | arm | right hand grips the remote |
| 2b | dog | turns his head from the owner to the lens (deadpan), slow dip of the head as a "blink" | hand-keyed | neck, head | - |
| 3 | shopkeeper | polite wave behind the kiosk counter | mocap wave (masked upper body) + idle | arms, spine | - |
| 3 | 3 crows | on the counter: crouch, wings open, take off one after another, fly up and out; loot hangs from the feet | hand-keyed flaps (~4 Hz) + flight path | wings, body, legs, head | snack bags / sandwich bone-parented to the legs bone |
| 4 | raccoon | trots (run clip damped toward rest = trot), rears up on the hind legs at the can (lid rides on its paws), at the fridge (door opens), at the back door (door swings open), steps into the doorway | the model's own run clip + reference poses (stand, paws up) | whole rig | lid follows the paws |
| 5 | raccoon | sits on a crate behind the kiosk counter like the cashier, small head turns | reference sit pose | head, neck | - |
| 5 | dog | sits on the bench like the boss, slow look along the queue | hand-keyed | head | - |
| 5 | 3 queue people | stand in line facing the dog, calm idle, blinks | mocap idle_standing | all | - |
| 5 | cow | strolls across the crosswalk | built 4-leg IK rig, lateral-sequence walk (hooves planted in stance) | legs, body | - |
| 5 | horse | stands in the road | its own rig, rest pose | - | - |
| 5 | 6 crows | perched along the power wire, heads turning | hand-keyed | head | - |

Simplified (still says what the voice says): the sofa is lowered 6 cm into the floor so its cushion meets the seated clip's seat height; the dog's slow blink is a slow head dip (the model has no eyelids); the crows fly out of the kiosk (the street's shops have no open interiors); the raccoon walks into a restaurant BACK DOOR (a built steel door on the facade) and the shot cuts as he steps into the dark doorway.

Lead review fixes (preview sheet): 2a owner now seated on the sofa, remote in both hands at the mouth; shot 1 opens closer and slightly low on the eyes, crows bigger and placed clear of the dog (raccoon right of them, facing the room); 2b camera on the owner's front side (profile push of the remote into the toaster), dog's head never cut; the film-poster triptych over the sofa replaced by a plain print.
More fixes after the first full pass: 2b owner moved to the left end of the TV unit facing +X (the TV hid the toaster from the camera), camera back on the +Y side; shot 4 the open fridge door crossed the raccoon's path -> after the fridge he steps out around the door edge (path measured from the door's open bounding box, heading follows); shot 3 camera starts closer on the counter (lens 30 -> 25) so the crows with their loot read.
Final-check fix (close-ups): 2b the remote was held across the palm and stayed ~30 cm above the toaster (arm could not reach). Now the remote is held along the fingers (points down) and the owner stands closer at (0.40, -4.42): the remote goes down into the slot.
