# QA_REPORT - scene 6 (draft, NOT final: independent review = FIX)

## Automated scans (every frame, scan6.py)
| Character (clip) | frames | height m | max jitter deg/f^2 (limit 2) | joint limits | sink cm | float cm | capsule self-contact flags |
|---|---|---|---|---|---|---|---|
| leader_armature | 1-142 | 1.79 | 0.31 | 0 | 0.2 | 0.0 | 0 |
| leader_armature.001 | 133-238 | 1.79 | 1.07 | 0 | 0.0 | 0.0 | {'l_forearm x torso': 17, 'l_thigh x r_thigh': 1} |
| leader_armature.002 | 232-496 | 1.79 | 1.71 | 0 | 0.1 | 0.0 | {'l_forearm x torso': 118} |
| passerby_armature | 323-382 | 1.81 | 1.88 | 0 | 0.0 | 0.2 | 0 |
| prot2_armature | 133-238 | 1.82 | 1.08 | 0 | 0.0 | 0.0 | {'l_forearm x torso': 83, 'l_thigh x r_thigh': 71, 'l_shin x r_shin': 4} |
| prot2_armature.001 | 232-496 | 1.82 | 1.39 | 0 | 0.0 | 0.7 | {'l_forearm x torso': 31} |
| prot3_armature | 133-238 | 1.81 | 1.07 | 0 | 0.0 | 0.2 | {'l_forearm x torso': 86, 'l_thigh x r_thigh': 1, 'l_foot x r_foot': 15} |
| prot3_armature.001 | 232-496 | 1.81 | 1.26 | 0 | 0.4 | 0.0 | {'l_forearm x torso': 76} |
| prot4_armature | 133-238 | 1.79 | 1.07 | 0 | 0.0 | 0.0 | {'l_forearm x torso': 18, 'l_thigh x r_thigh': 1} |
| prot4_armature.001 | 232-496 | 1.79 | 1.63 | 0 | 0.2 | 0.0 | {'l_forearm x torso': 39} |
| prot5_armature | 133-238 | 1.81 | 1.07 | 0 | 0.0 | 0.2 | {'l_forearm x torso': 86, 'l_thigh x r_thigh': 1, 'l_foot x r_foot': 15} |
| prot5_armature.001 | 232-496 | 1.81 | 1.57 | 0 | 0.4 | 0.0 | {'l_forearm x torso': 60} |

Body-to-body spacing < 15 cm: 0 pairs.
Capsule forearm-x-torso flags: rough capsule test while hands hold a stick at the chest; mesh close-ups (3 angles) show no visible penetration. Reported, not waived.
Hands on sticks: wrist 6-7 cm from the stick axis on every checked frame (palm on the stick).

## Independent review (fresh agent, contact sheets only) - verdict FIX
- Shot 1 PASS (minor: he looks away from the bubble).
- Shot 2: giant foot shows its sole; toenails only small tips at 'toenail'; protesters leave frame as the camera tilts up.
- Shot 3a: bowl on a splayed claw-like hand; the clipping pick/eat is not readable; fingers press into the chin; chew reads as talking.
- Shot 3b: the clipping reads like a claw growing from the fingertip.
- Shot 4: no readable shrug; face reads as a smile not confusion; bag grip unclear.
- Shot 5: sign flip unclear; shrug stiff.
- Shot 6: arms spread, not fists up; no readable chewing/raised clipping.

Status: fixing before the final render.
