# ACTIONS - scenes 10-11 (every movement = a mocap clip from mocap/clips.csv; by hand only fingers, faces, nods, small head turns)
Legs/hips of every standing character come from the calm standing clip idle_still (the CMU subject-79 action takes
stand with the feet ~3.4 hip-widths apart); the clip below drives the spine, arms and head ("masked").
Small IK corrections bring a wrist onto the object it touches (hand-offs, handshake, high-five); the arm itself still moves with the clip.
Calm standing upper body = idle_standing at 0-3.5 s or 10.5-13 s (idle_still swings the head too much for close-ups).

| Scene/shot | Character | Action | Clip (bones) | Hands touch |
|---|---|---|---|---|
| 10.1 | shopper_yellow | counts on his fingers, puzzled | palm_pilot (upper), finger poses | own fingers |
| 10.1 | shopper_blue | stares at his open hands, palms up | palm_pilot (upper) | nothing |
| 10.1 | shopper_dark | holds a can, counts it again | palm_pilot (upper) | can (auto-grip) |
| 10.2 | gum_customer | hands over ONE bill, takes the brick of bills, grins | buy_handover x3 -> palm_pilot (upper) | bill, then brick |
| 10.2 | cashier_a | takes the bill, counts a brick, hands it over | set_glass -> two_hand_work -> set_glass (upper) | bill, brick |
| 10.3 | payer_leaves | hands over a fistful of leaves | buy_handover (upper) | leaves |
| 10.3 | payer_bills | holds out a fan of play bills | pay_handover (upper) | fan |
| 10.3 | payer_roll | waits, then holds up a toilet roll | idle_standing -> pass_object (upper) | roll |
| 10.3 | cashier_a | takes the leaves, drops them in the drawer | set_glass (upper) | leaves |
| 10.4a | cashier_a | holds the roll, thumbs-up, nods, grins | set_glass -> buy_handover (arm forward) + thumb/fist pose + nod | roll (auto-grip) |
| 10.4b | cashier_b | pushes the roll into a drawer full of leaves | two_hand_work (upper) | roll (right palm flat on top, pushing it down; left hand on the drawer) |
| 11.1 | talker_red | circles hands searching for a word, gives up, shrugs | talk_explain_b -> shrug -> idle_standing | nothing |
| 11.1 | talker_green | scratches his head | comb_hair -> idle_standing | own hair |
| 11.2a | talker_red | says the phrase proudly, chin up, smiling | idle_standing + chin-up head tilt + lip-sync | nothing |
| 11.2b | talker_green | nods gravely | idle_standing + 2 nods | nothing |
| 11.3 | circle of 5 | nod; two thumbs-up; red + blue high-five on "agrees" | idle_standing + nods; buy_handover (arm forward) + fist pose; high_five (upper) | palms meet |
| 11.4 | cafe pairs | animated babble at high tables, taking turns | talk_explain / talk_explain_b (upper) + lip-sync babble | nothing |
| 11.4 | waiter | walks up with a tray at his side, joins in | walk (whole body) -> talk_explain | tray tucked flat against the thigh, fingers along its rim (auto-grip) |
| 11.5 | stranger_grey | phone slips from his hand face-down (forgotten); handshake; takes the cap | shake_hands_2 (upper) | phone, navy's hand, cap (received palm-up inside the crown, visor sideways) |
| 11.5 | stranger_navy | handshake, hands his cap over | shake_hands_2 (upper) | grey's hand, cap (his hand inside the cap brings it in from above, sets it on grey's upturned palm, then slides down out of it) |

Simplified (no clip): hug -> warm two-hand handshake + cap handed over (approved at stills); gum "scan" -> gum lies on
the counter with a beep; sitting cafe -> standing high bistro tables (approved).
