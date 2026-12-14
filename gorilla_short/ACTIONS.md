# gorilla_short - ACTIONS (written before animating; UPDATES 2026-11-29 rule 2)

24 fps, voice from frame 1, LAST = 372 (15.5 s). Word times: `gorilla_words.json` (see `scripts/align_words.py`).
Jake = Canino3d "Jake" (CC BY), CC_Base rig with 69 face shape keys. All his body motion is CMU mocap (`mocap/clips.csv`),
retargeted with `mocap.apply`. Masked mocap (UPDATES 2026-11-29 "mask the rest", `scripts/mixseq.py`): two sequences with the
same timing, A for the whole body and B for the arms only, where noted below. Owner rejected the Dec 13 stills (floating
cross-legged burp squat, tiptoe / leaning-back / stiff-arm wave, gorilla crouched in mid-air), so legs and body now come
from clips that stand or squat on flat feet, and only the arms come from the gesture clip.
By hand (allowed): face shape keys, jaw, eye direction, head look (DAMPED_TRACK on the head, 0.6 influence, let go after the wave).
Ground contact (code, not keyed): `settle` lowers the hips wherever the whole body floats and lifts it where it sinks, and
`floor_pass` repeats that after joint smoothing; the gorilla also gets `mixseq.foot_down` (leg IK) for a single resting foot
that hovers in the squat.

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
| 7.0-11.0 | burp / "in gorilla, that means..." | stays in the duck clip's real low crouch on flat feet; hands come down off his face toward the ground so the open-mouth burp shows; peeks up at the gorilla from 9.2 | body + legs: duck 6.1-6.5 at 0.1x; arms only: **pick_up_floor (115_06) 0.72-0.92 at 0.05x - NEW clip, real deep squat with hands to the floor** | hands near the ground, off the face |
| 6.8-8.7 | "Then make a deep burp sound." | the burp: mouth clearly OPEN (jaw 15 deg + Mouth_Open 0.35), brows slightly down | (still the low hold) | - |
| 11.1-12.2 | "and if it burps back" | eyebrows go UP (face), rises to standing | duck 6.75-7.65 | nothing |
| 11.8-14.0 | "congratulations, you're friends now" | one-hand wave at the gorilla, feet planted, weight over both feet | body + legs: idle_still 2.0-4.2; arms only: wave_hello (141_16) 0.0-2.2 | nothing |
| 13.6-15.5 | (end) | stands, smiling at the gorilla | idle_still 0.3-2.3 (4.2-6.2 of that take cocks the head right over) | relaxed at sides |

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
A small patch on the back of the skull is weighted to the Neck and Head bones, so turning those bones tore a flap off the back
of the head (seen in the side and back stills, Dec 13). The mocap's Neck and Head turns are dropped, so the whole skull stays with the chest.
Body motion: CMU mocap retargeted onto its Mixamo bones (owner overruled the CMU-only rule, mocap packs allowed). CMU has human "monkey"
pantomime takes that fit an ape. Faces +Y (toward Jake), starts at (0.45, -10), stops at about (0, -2.95), later shuffles to (0, -2.35).

| Video time | Words | Action | Clip | Hands / jaw |
|---|---|---|---|---|
| 0.0-1.3 | "If a gorilla charges you" | already at a full charge at frame 0, roaring | run (143_42) 1.05-2.35 | jaw wide open 24-30 deg, teeth show |
| 1.0-3.2 | "don't run" / "Rather" | keeps coming, slows, skids to a stop 3 m from Jake | run_to_stop (143_02) 0-1.73 at 0.8x, turn -19 | mouth closes by 2.7 |
| 2.8-5.0 | "crouch down low, look at the ground" | hunched, huffing, weight shifting | ape_hunch (55_08) 0.3-2.5 | - |
| 4.7-6.8 | "and stay still" | rears up, both arms up, fists shaking (bluff display) | ape_display (55_26) 5.2-7.3 (3.3-5.4 had locked-straight arms and tiptoes) | roar 5.6-6.6 |
| 6.4-8.8 | "Then make a deep burp sound" | drops back to a hunch, watching | ape_hunch 2.4-4.8 | - |
| 8.3-12.4 | "In gorilla, that means..." / "And if it burps back" | sits back on its haunches, calm | ape_squat (55_24) 0.5-4.6 | burp: jaw open 22-24 deg 11.5-12.2 |
| 11.7-15.0 | "congratulations, you're friends now" | stands up slowly and waves back, feet planted | body + legs: idle_still 1.0-4.3; arms only: wave (143_25) 0.3-3.6 | open hand, no fingers on this model |
| 15.0- | (end) | relaxed hunch | ape_hunch 0.3-1.8 | - |

What this gorilla can't do (said to the owner): no knuckle run (no four-legged CMU clip, so the charge is an upright run); no real
chest beat (arms-up fist display instead); no fingers; the head can't turn apart from the chest; the "sit" is a squat on the haunches.

## Pose scan (owner, Dec 13: "Why us it not scanning things like this they dont look human")
`scripts/pose_scan.py` checks every frame of both characters on the real skinned mesh: FLOAT, SINK, OFF_BALANCE (centre of mass
outside the feet while not stepping), TIPTOE, TOE_UP, FOOT_TWIST, KNEE_BACK, STIFF_ARM, PLANK, LEAN_BACK, FROZEN.
On the rejected animation it failed every frame the owner flagged (`qa/pose_scan_BEFORE_rejected_stills.txt`).
Now every still frame passes for the character in it (`qa/pose_scan_stills.txt`). What is still flagged in the full run is in
`qa/pose_scan_full_run.txt`: mostly mid-step frames (one foot up while stepping into or out of the squat), the gorilla's feet
turned out with toes up in its squat, and a knee that locks a little on two strides of the run. To fix before the video.

Dec 13 evening (video):
- Jake's skin no longer pokes through his shirt collar or shoulders: g_scene.hide_under_clothes hides body skin well under the clothes (mask) and tucks skin near cloth edges in by 7 mm (neck left alone).
- Top of the gorilla's mouth: the lip cut left jagged grey upper-lip flaps hanging over the teeth. build_mouth now lifts the upper-lip edge onto a smooth line just above the lip line and tucks it in; mouth inside is darker and sits behind the teeth; teeth are rounder, fuller and white.
- One continuous camera in g_render.py (shot list in its docstring). Final rendered at 432x768 to make the owner's 9 PM deadline, upscaled to 1080x1920 in compose.py.

Dec 14 final: owner's fixes done (smooth charge with arms up, quick skid at 1.7 s, push in on Jake at "crouch" 3.45 s), camera kept Jake clear of the gorilla, ending shows both. Rendered 720x1280 SAMP 8, upscaled to 1080x1920, gamma 1.18 grade. Output gorilla_short/outputs/gorilla_final.mp4 (14.1 s). Known: brief empty ground in the pan to the sitting gorilla (about 9.2 s raw), gorilla cut at the edge in two pans.

## Dec 14 round 2 (owner feedback on the final)
Gorilla stops straight across from Jake and faces him (g_gorilla TSTOP -6, X0 0.18). Camera holds on Jake through "stay still",
then a side-on shot of both (no empty-ground pan). Brighter lights (g_set). Louder, chestier burps (make_audio). compose.py draws
glowing sound waves from each mouth on the burps and heart emojis rising from both chests from "he likes YOU, too" (points from
g_render.py OVL mode -> ovl.json). Subtitles rebuilt from the real voiceover script (align_words.py). Output gorilla_final_v2.mp4, 14.1 s.
