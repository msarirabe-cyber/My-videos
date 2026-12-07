# ACTION TABLE - brick_short (UPDATES 2026-11-29 rule 2)
All body motion = CMU mocap via mocap/mocap.py (full body unless noted), smoothed (Gaussian 1.2-2 frames), sideways lean removed (B.upright), soles grounded per frame.

| Shot | Character | Action | Mocap clip (s) | Bones | Hands touch |
|---|---|---|---|---|---|
| 1 (0.0-3.4) | R1, R2 | slow sneaky walk side by side toward the glass | `walk` @0.6 speed | all | nothing (relaxed swing) |
| 2 (3.4-5.5) | R1 | stands behind R2, tips the stiff R2 back onto his heels against his chest and walks him to the glass, then tips him upright | `pick_up_box` 2.92-3.85 @0.45 speed -> `idle_still` | all | LEFT palm flat on R2's lower back (camera side); right hand free on the far side |
| 2-3 | R2 | stiff "object": one held standing pose, tipped back 1-17 deg on his heels (rigid), heels scrape to the glass, set upright | `idle_still` 1.0-1.05 (held) | all (frozen on purpose - he is moved like a mannequin, PROMPT) | nothing |
| 3 (5.5-7.9) | R1 | lets go, straightens, idle | `pick_up_box` end -> `idle_still` | all | nothing |
| 4 (7.9-10.5) | R1 | walks to a brick pile, bends, picks one brick off a pile on a cinder block with his right hand, turns to the window | `pick_up_box` 0.85-3.35 | all | right palm on the brick (palm-fit, 0-3 mm) |
| 5 (10.5-12.6) | R1 | winds up and throws the brick | `throw` (release at clip 3.03 s = 11.30 s) | all | right palm under the brick until release |
| 5-7 | R2 | stands stiff 3" from the glass; at the hit leans forward from the ankles into the glass (rigid lean about the toes) | `idle_still` held | all; lean = whole-body rotation about the toes (no limb keys) | nothing |
| 7 (15.4-18.3) | R1 | steps up behind the broken hole next to R2, raises his right arm with a thumbs-up (PSX rigged hand, fist + thumb up), grins and winks twice at the camera inside the bank | `idle_still` -> `wave` 3.2-3.75 @0.7, held at the raised-arm peak | all; head turn to camera; the PSX hand replaces his mitten hand at the wrist (finger pose only) | nothing |

Faces: texture-swap expressions only (neutral / angry-effort / grin / shocked / eyes closed), blinks every 2-6 s. Fingers: auto-grip (finger_reach) curls the finger bones toward the held brick, within joint limits.
