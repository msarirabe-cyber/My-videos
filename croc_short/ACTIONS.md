# croc_short - ACTIONS (UPDATES 2026-11-29 rule 2)
Every human body movement = a CMU clip from mocap/clips.csv. Croc = its own rig (BigMouth clip for the jaw) + whole-body root/spine moves (animal, not a person).
Times are placeholders until Whisper runs on the owner's mp3.

| beat | voice | character | action | clip(s) | bones | hands touch |
|---|---|---|---|---|---|---|
| 1 | "If a crocodile is eating your child" | Kid | lying face-up inside the croc's mouth, only legs + sneakers out, legs kicking | `walk` (legs only, played on the lying body = kicking) | hips/legs; upper body hidden in the mouth, parented to the croc head bone | nothing |
| 1 | | Croc | on the mud bank, jaws closed around the kid's upper body, head shakes | BigMouth (jaw held mostly closed) + small head yaw | ago (jaw), atama, kubi | - |
| 1 | | Mom | runs in from the bank, shocked face | `run` -> `run_to_stop` | full body | nothing |
| 2 | "don't go for its body - this will just get it mad" | Mom | pounds the croc's back with fists, it doesn't help | `dig` (arms driving down) | arms + spine, feet planted | fists ON the back scales (0-3 mm) |
| 2 | | Croc | thrashes angrier (tail swing, body twist) | procedural spine/tail sway | sippo01-06, mune, hara | - |
| 3 | "take something sharp, like your car keys" | Mom | pulls car keys from her jeans pocket | `pay_handover` (takes out of pocket) | right arm | key ring in a fist, key between thumb and index (grip.autogrip) |
| 4 | "and gouge at its eyes" | Mom | jabs the key into the croc's eye | `pass_object` (arm reaching forward) | right arm | key tip INTO the eye (owner OK'd, no blood) |
| 4 | | Croc | eye squeezes, head jerks back, jaws open | BigMouth (open) + head jerk | ago, atama | - |
| 5 | "the only part ... not protected by its thick skin" | Croc | (camera glides along the armoured back to the eye) | idle breathing | - | - |
| 6 | "You're welcome by the way" | Kid | slides out of the open mouth onto the mud, stands | `get_up_from_floor` | full body | hands on the mud |
| 6 | | Croc | backs off and slides into the river | root translate | root | - |
| 6 | | Mom | kneels and hugs the kid | `kneel` | full body | arms around the kid's back |
