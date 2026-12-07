# ACTION TABLE - brick_short (UPDATES 2026-11-29 rule 2)
All body motion = CMU mocap via mocap/mocap.py (full body unless noted), smoothed (Gaussian 1.2-2 frames), sideways lean removed (B.upright), soles grounded per frame.

| Shot | Character | Action | Mocap clip (s) | Bones | Hands touch |
|---|---|---|---|---|---|
| 1 (0.0-3.4) | R1, R2 | slow sneaky walk side by side toward the glass | `walk` @0.6 speed | all | nothing (relaxed swing) |
| 2 (3.4-5.5) | R1 | carries R2 forward, sets him down | `pick_up_box` 2.92-3.85 @0.45 speed -> `idle_still` | all | R2's waist/flanks (R2 placed rigidly between the palms) |
| 2-3 | R2 | stiff "object": one held standing pose, carried rigid, set on his feet | `idle_still` 1.0-1.05 (held) | all (frozen on purpose - he is moved like a mannequin, PROMPT) | nothing |
| 3 (5.5-7.9) | R1 | lets go, straightens, idle | `pick_up_box` end -> `idle_still` | all | nothing |
| 4 (7.9-10.5) | R1 | walks to a brick pile, bends, lifts the brick with both hands, turns to the window | `pick_up_box` 0.85-3.35 | all | both palms on the brick ends (brick sized to the palm-to-palm gap) |
| 5 (10.5-12.6) | R1 | winds up and throws the brick | `throw` (release at clip 3.03 s = 11.30 s) | all | right palm under the brick until release |
| 5-7 | R2 | stands stiff 3" from the glass; at the hit leans forward from the ankles into the glass (rigid lean about the toes) | `idle_still` held | all; lean = whole-body rotation about the toes (no limb keys) | nothing |
| 7 (15.4-18.3) | R1 | stands beside the hole, proud | `idle_still` | all; head turn to camera only | nothing |

Faces: texture-swap expressions only (neutral / angry-effort / grin / shocked / eyes closed), blinks every 2-6 s. Fingers: no finger keys (the PS1 hands are mitten-like with fixed fingers).
