# gorilla_short - ACTIONS (written before animating; UPDATES 2026-11-29 rule 2)

24 fps, voice from frame 1, LAST = 372 (15.5 s). Word times: `gorilla_words.json` (see `scripts/align_words.py`).
Jake = Canino3d "Jake" (CC BY), CC_Base rig with 69 face shape keys. All his body motion is CMU mocap (`mocap/clips.csv`),
retargeted with `mocap.apply`, every bone driven by the clip (no masking needed: whole-body actions).
By hand (allowed): face shape keys, jaw, eye direction, head look (DAMPED_TRACK on the head, 0.6 influence).

## Jake
| time (s) | voice | action | mocap clip (CMU id), section | hands touch |
|---|---|---|---|---|
| 0.00-0.35 | "If a gorilla..." | standing, facing the charge | idle_still (113_21) 0.0-0.35 | nothing, relaxed |
| 0.15-0.80 | "...gorilla charges" | startled flinch: shoulders jump, head back, hands come up | surprised (120_15) 3.45-4.0 | nothing |
| 0.5-1.85 | "...charges you" | frozen, half-crouched, hands up in front | scared (142_16) 2.0-3.39 | nothing |
| 1.6-2.1 | "don't run" | starts to bolt (one quick step) | run_start (clips.csv) 1.05-1.45 at 0.75x | nothing |
| 1.8-3.55 | "...run." / "Rather," | catches himself, stops, stands | idle_still 1.0-2.77 | nothing |
| 3.25-3.9 | "crouch down low" | drops into a low crouch | **duck (139_09) 5.0-5.55 - NEW clip added for this video** | arms come in over the head, then forward |
| 3.7-7.2 | "look at the ground, and stay still" | stays low and still, head DOWN at the ground (head look by hand) | duck 5.55-6.1 (the clip's real low hold) at 0.15x | forearms in by his face |
| 6.9-11.0 | burp / "in gorilla, that means..." | sinks onto his heels in a deep squat, hands down off his face so the open-mouth burp shows; peeks up at the gorilla from 9.2 | ape_squat (55_24, low squat) 1.0-4.0 at 0.73x | hands near the ground, off the face |
| 6.8-8.7 | "Then make a deep burp sound." | the burp: mouth clearly OPEN (jaw 15 deg + Mouth_Open 0.35), brows slightly down | (still the low hold) | - |
| 11.1-12.2 | "and if it burps back" | eyebrows go UP (face), rises to standing | duck 6.75-7.65 | nothing |
| 11.8-14.0 | "congratulations, you're friends now" | one-hand wave at the gorilla (right hand at head height, open, wrist straight) | wave_hello (141_16) 0.0-2.2 | nothing |
| 13.6-15.5 | (end) | stands, smiling at the gorilla | idle_still 2.0-4.0 | relaxed at sides |

Face: scared 0-2.6 > focused 3.1-6.75 > BURP mouth open 6.95-8.6 > unsure 8.85-11.3 > brows up 11.6-12.3 > smile 12.7-end.
Blinks at 2.95, 6.4, 9.0, 13.4 s (4 frames each).

### Why a new clip (crouch)
The plan's crouch needs a CMU crouch. The 65-move pack that has one is an unmerged pull request (waits on the owner),
so I did NOT merge it. Instead, per CLAUDE.md section 11, I added the single clip I need straight from the CMU set
(github.com/una-dinosauria/cmu-mocap, data/139/139_09.bvh, "Ducking"), downsampled with `mocap/tools_downsample.py`
and listed in `mocap/clips.csv` as `duck`.

## Gorilla
Model: the owner's upload, "Gorilla" by Player 1 The SFM Animator (CC BY 4.0), `assets/characters/gorilla/`. Code: `scripts/g_gorilla.py`.
What the model has: a 25-bone Mixamo body rig, one idle loop, no jaw, no mouth inside, no fingers. Its whole head is skinned to the
upper chest bone (Spine2), not to Head, so the head moves with the chest and can't turn on its own.
Added (modifications, credited): a Jaw bone hanging off Spine2 with the muzzle below the lip line weighted to it, the lip line cut so the
mouth opens, a dark mouth inside and simple white teeth; the head-top weights the shoulder bones pulled were handed to Spine2.
Body motion: CMU mocap retargeted onto its Mixamo bones (owner overruled the CMU-only rule, mocap packs allowed). CMU has human "monkey"
pantomime takes that fit an ape. Faces +Y (toward Jake), starts at (0.45, -10), stops at about (0, -2.95), later shuffles to (0, -2.35).

| Video time | Words | Action | Clip | Hands / jaw |
|---|---|---|---|---|
| 0.0-1.3 | "If a gorilla charges you" | already at a full charge at frame 0, roaring | run (143_42) 1.05-2.35 | jaw wide open 24-30 deg, teeth show |
| 1.0-3.2 | "don't run" / "Rather" | keeps coming, slows, skids to a stop 3 m from Jake | run_to_stop (143_02) 0-1.73 at 0.8x, turn -19 | mouth closes by 2.7 |
| 2.8-5.0 | "crouch down low, look at the ground" | hunched, huffing, weight shifting | ape_hunch (55_08) 0.3-2.5 | - |
| 4.7-6.8 | "and stay still" | rears up, both arms up, fists shaking (bluff display) | ape_display (55_26) 3.3-5.4 | roar 5.6-6.6 |
| 6.4-8.8 | "Then make a deep burp sound" | drops back to a hunch, watching | ape_hunch 2.4-4.8 | - |
| 8.3-12.4 | "In gorilla, that means..." / "And if it burps back" | sits back on its haunches, calm | ape_squat (55_24) 0.5-4.6 | burp: jaw open 22-24 deg 11.5-12.2 |
| 11.7-15.3 | "congratulations, you're friends now" | stands up slowly and waves back, left hand up 12.4-14.6 | wave (143_25) 0.3-3.9 | open hand, no fingers on this model |
| 15.0- | (end) | relaxed hunch | ape_hunch 0.3-1.8 | - |

What this gorilla can't do (said to the owner): no knuckle run (no four-legged CMU clip, so the charge is an upright run); no real
chest beat (arms-up fist display instead); no fingers; the head can't turn apart from the chest; the "sit" is a squat on the haunches.
