# ACTIONS - skyscraper_short (UPDATES 2026-11-29 rule 2)

Times from Whisper (word_times.json). One man (aged-up Teen boy, face rig). A second copy of the same model is used only for the flashback so the two 5-frame dissolves can blend two places; it is never in the same shot as the first.

| Beat (s) | Action | Mocap clip(s) -> bones | Hands touch |
|---|---|---|---|
| 0.00-0.40 | Dead hang from the parapet, fingers slip one by one, last lets go at 0.40 | `hang_pullup` 3.1 s (CMU 01_12) -> spine/arms/head; legs masked with `idle_still` legs (straight, hanging) | Crimp grip: palm flat on the parapet face, fingers over the corner, pads on the top (0-3 mm); fingers uncurl (finger poses only) |
| 0.40-1.88 | Falls feet-first down the facade (camera falls with him) | arms: `cheer` 3.6-4.6 s (thrown up); spine/legs: `jump_up` apex 1.5-1.7 s held; root = fall trajectory (physics) | nothing |
| 1.88-2.05 | Lands on his feet in front of the button, knees absorb | `jump_up` 1.85-2.35 s (landing) | nothing |
| 2.05-2.75 | Standing clothed hip-thrust gag against the upright SUBSCRIBE button (0.7 s), button clicks in at first contact and turns grey | `lambada` (CMU 55_02) 9.9-10.7 s at 1.15x -> hips/spine/legs; arms from the same clip (dance hold) | jeans touch the pill face at the thrust peaks (0-3 mm, clothed) |
| 2.75-3.40 | Shock, falls onto his back | `fall_banana_slip` 3.0-3.7 s + `mocap.fix_floor` | arms out to protect the body (clip) |
| 3.40-4.54 | Lies dead, eyes closed, still | `fall_banana_slip` 4.4 s held | nothing |
| 4.54-6.10 | Flashback pose 1 (proud) at the backdrop | `cheer` 3.95 s held (arms open "ta-da") | nothing |
| 6.10-7.64 | Pose 2 (cool/smug): points at the camera | `point` (CMU 80_14) pointing section, blend 0.4 s | nothing |
| 7.64-8.75 | Hanging from the ledge beside his recording phone, excited | `hang_pullup` dead hang 3.1-4.2 s; legs masked `idle_still` | crimp grip as above |
| 8.75-12.95 | Three pull-ups (2nd faster, 3rd slow struggle) | `hang_pullup` 4.2-6.4 s (real pull-up) x3, speeds 1.0/1.5/0.95; legs masked | crimp grip, wrists IK'd to the edge every frame |
| 12.95-13.80 | Lowers, fingers slip one by one, hands slide to the edge, let go | `hang_pullup` 5.4-6.4 s lowering; finger poses uncurl | fingers leave the top one by one |
| 13.80-14.04 | Drops out of frame (not seen again) | last hang pose, root = fall (physics), hidden from 14.04 | nothing |

Simplified vs PLAN (no fitting clip):
- "arms shake" (shot 1, 6) is not added: no mocap tremor clip and the owner's NO SHAKING rule; strain is shown with the face rig + slow 3rd pull-up.
- "setting up the phone" (7.64-8.8): the phone is already recording on the parapet; he hangs beside it (no climbing clip for getting over the parapet).
