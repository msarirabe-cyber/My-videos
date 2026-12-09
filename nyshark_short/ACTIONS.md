# ACTIONS (UPDATES 2026-11-29 rule 2) - every character, every beat

| Shot / frames | Character | Action | Driven by | Bones | Hands touch |
|---|---|---|---|---|---|
| 1 / 1-78 | New Yorker | stands on the sidewalk, idle, looks into the lens; mouth open for the first second (f1-30), then neutral -> evil grin on "New Yorker" (f42), teeth snap f60-62 | CMU `idle_standing` (0.3-4.0 s, 0.7x) + head level/look-at (allowed head turn) + face texture swap | whole body (mocap), Neck/Head (look) | nothing (hands hang relaxed) |
| 5 / 187-227 | Blond man | waist-deep in the sea, talks to camera, smile + mouth shapes on the words | CMU `talk_explain` (1.0-6.0 s) + head level + face swap | whole body (mocap), Neck/Head | nothing |
| 6 / 228-246 | Blond man | keeps standing; face flips to scream f243 (last 4 frames) - swallowed whole at f247 (hidden inside the shark) | same clip continued | as above | nothing |
| 2 / 79-101 | Shark | rockets at the lens with jaws wide open from frame 1, keeps going into the lens (ends inside the mouth) | model's own "Shark Bite" (tail/root channels masked) + root path | jaw/head | - |
| 3 / 102-159 | Snail | on the rock; head + eye-stalks turn to the camera, body yaws 32 deg; evil grin; SG553 rifle held at its side, aimed at the camera, fires 21 rounds (flash, tracer, bolt kick, casings land on the rock) | model's own shape keys; rifle keyed per frame | - | rifle rests on the rock against the body |
| 4 / 160-186 | Shark | shoots in from the left, swerves, stops at the lens, idles | "Shark Swim" (2.6x) -> "Idle.001" + root path | all | - |
| 5-6 / 187-267 | Shark | swims in under water (fin rises), breaches, mouth wide, gulp f247, crashes down | "Shark Swim" -> "AttackJumpNotMoving" (root channel masked) + root path | all | - |

No held objects in this video (the subscribe button is a floating UI-style prop, owner override 5).
