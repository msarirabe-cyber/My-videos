# ACTIONS - turkey_short (written before animating; UPDATES 2026-11-29 rule 2)

100% mocap: every body movement comes from the clip named here (mocap/clips.csv, retargeted with mocap/mocap.py).
On top of the clips ONLY: smoothing, the upright fix (no sideways spine/neck/head lean), face expressions,
blinks, small head turns/shakes/nods, and finger grips (auto-grip). Nothing else is keyed by hand.

Cast (assets/characters/cast/, face-rigged MakeHuman): IDIOT = lead_man (t-shirt + jeans + apron),
WIFE = woman, KID = kid, GRANDMA = old_woman (holiday clothes).

| beat (s) | who | action | clip (section) | bones driven | hands touch | on top |
|---|---|---|---|---|---|---|
| 1 0.00-2.34 | idiot | stands on the driveway staring at his burning garage, recoils slightly | `scared` (short calm-fear section), blend 0.4 s into `idle_still` | whole body | nothing (hang) | face: shock (brows up, eyes wide, mouth open ~2 cm), orange fire light |
| 2 2.34-5.00 | idiot | walks into the garage carrying the raw turkey in both hands | `pick_up_box` carry section (walking with a box held in front) | whole body | both palms under/around the turkey, fingers wrapped (auto-grip), turkey parented to the right hand, gap 0-3 mm | face neutral-happy, eyes on the pot |
| 3 5.00-7.50 | (turkey macro) | frosty turkey on the rack, mist drifting down | - (idiot's hands from beat 2/4 clip, mostly out of frame) | - | hands on the rod handle | - |
| 4 7.50-9.90 | idiot | lowers the turkey into the pot on the lifting rod | `place_object` lowering section (bends, lowers an object down in front) | whole body | both hands wrapped around the rod's T-handle (auto-grip); rod + rack + turkey parented to the right hand | eyes on the pot |
| 5 9.90-11.84 | idiot | fireball - he jumps back from it (not touched) | `surprised`: first ~0.5 s of the startled reaction (~4.5 s in the clip), blend into `scared` | whole body | lets go of the rod right before the jump (rod stays hooked in the pot) | face: shock |
| 6 11.84-13.90 | idiot | runs out of the garage onto the driveway, stops | `run_short` x2 -> `run_to_stop` | whole body | nothing (running arms from the clip) | face: shock -> fear |
| 7 13.90-17.10 | idiot | walks up to his family, stops, shoulders drop, head lowers | `walk_sad` (arrive) -> `sad` calm section (blend 0.5 s) | whole body | nothing - arms hang from the clip | face: sad/ashamed |
| 7 | wife | stands on the lawn facing him, disappointed | `sad` calm opening section (standing; slowed) | whole body | nothing - arms hang naturally | face: disappointed (mouth flat, brows down); one slow small head shake ~0.2 s after he arrives |
| 7 | grandma | stands left of the wife, disappointed | `idle_still` | whole body | nothing - arms hang; glasses on | face: disappointed, tight lips; small slow head shake |
| 7 | kid | stands right of the wife (~50-60 cm, not touching) | `idle_still` | whole body | nothing - arms hang | face: eyes wide, mouth slightly open; looks up at the smoke, then at his dad (eye + head turn) |
| 8 17.10-20.30 | all four | same as beat 7, continuing (calm) | clips continue (idle_still / sad) | whole body | nothing | blinks, faces hold |

Not used (no clip): crossed arms, holding hands, hand on a shoulder - per PROMPT.md "FAMILY STAGING".

Staging note: PROMPT says "the kid on the right next to the wife" and later "standing close beside grandma (~30 cm)";
the line order (grandma - wife - kid) is followed, so the kid stands ~50 cm beside the WIFE.

Checks per character per beat: mocap.check (floor, props, self), jitter scan, joint limits (CLAUDE 10.2), feet
(no sliding), grips 0-3 mm, body-to-body >= 15 cm (no touching in the family line).
