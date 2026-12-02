# iq30 scenes 3-4 - ACTION TABLE (UPDATES 2026-11-29 rule 2)
Times from Whisper (scene3_4_words.json). 24 fps, frame = round(t*24)+1. Hard cuts between shots (owner).
"IK" = the clip's own pose with only the named limb pinned to a contact (mocap.arm_ik/leg_ik on the clip arrays) - no hand-keyed limbs.

| Shot | Time | Character | Action | Mocap clip -> bones | Hands / contacts | Face |
|---|---|---|---|---|---|---|
| 1 | 0.00-3.30 | You | seated driving, pulls out of the curb | get_up_from_chair 0.2-3.0 s (seated part, 0.5x) -> hips+legs+spine; drive 79_76 -> head/neck micro-motion | both hands ON the wheel rim at 10 and 2 (arm IK + auto-grip fingers), feet on the floor/pedals (leg IK), pelvis on the seat | neutral, blinks |
| 2 | 3.30-6.10 | You | same, eyes follow the cars streaming past | same clip + small head turns (allowed) toward passing cars | wheel grip held every frame | neutral -> shocked ("confused") from 3.66 ("wonder") |
| 3 | 6.10-9.55 | You | shrugs at ~8.3 ("don't think much") with hands staying on the wheel | shrug 141_21 -> spine/shoulders/head only, arms re-pinned to the wheel by IK | wheel | sad ("shrug face") 8.2-9.2 |
| 1-6 | | traffic drivers | seated, not readable (behind tinted glass) | none - hidden | - | - |
| 4a | 9.55-12.45 | drivers red/blue/brown | standing beside their wrecks, unhurt, looking at the damage | idle_still / look_around | hands relaxed | neutral |
| 4b | 12.45-16.50 | drivers teal + 1 | step out from behind their cars at ~15.6 and look around confused (simplified: no climbing-out clip, the far door is hidden) | walk (2 steps) -> look_around | relaxed | shocked |
| 5 | 16.50-18.60 | pedestrian (driver_blue copy) | steps aside into a shop doorway as the car rolls along the sidewalk | walk 143_32 short section + turn | relaxed | neutral |
| 6 | 18.60-22.55 | walkers yellow/green | stroll down the lane, then stop and wave at the traffic at ~21.0 (simplified: wave standing, no wave-while-walking clip) | walk_happy -> wave_hello | open hand wave from the elbow | smile |
| 7a | 22.55-26.90 | 3 businessmen | impatient: weight shifts, check the watch on the left wrist | idle -> look_at_device (left forearm raised, eyes on the wrist) | right fingertips near the left wrist (no contact) | angry ("impatient") |
| 7b | 26.90-28.70 | 3 businessmen | stare up at the blank sign | idle_still + head tilt up (allowed) | relaxed | neutral, hopeful |
| 8 | 28.70-33.40 | car thief | creeps along the sidewalk toward a parked car (crouched, looking left/right), trips at ~31.9 and falls flat on his face, lies there (owner change 2026-12-02; "finger to lips" left out - no clip) | walk_sneaky_2 6.2 s+ -> fall_on_face 90_16 1.7-6.0 s (full body); head turns left/right (allowed) | hands out in front as he lands | masked |
| 9 | 33.40-37.40 | bank thief | bursts out of the bank doors and RUNS the whole shot without stopping; a roll falls out at ~36.4 and bounces/unrolls behind him (owner change) | idle_still -> run_short 143_01 looped x5 (full body); right arm IK so the fist sits on the shoulder | right fist grips the sack neck (auto-grip); sack rides on his back | masked |
| 10a | 37.40-38.60 | attacker | side view: raises the kitchen knife high in his right hand, leaning forward toward the right edge; target not shown, scarecrow hidden; hard cut at the top of the swing (owner change) | throw 113_24 1.9-2.95 s wind-up (full body) | fingers wrapped around the knife handle (auto-grip) | angry |
| 10b | 38.60-43.50 | medics 1-2 | run the stretcher to the ambulance, then shut the doors | run_jog (legs/spine), arms IK to the stretcher rails; push door = pass_object reach | hands grip the rails / flat on the doors | neutral |
| 10b | 38.60-43.50 | attacker | sits up on the stretcher, confused, hands empty | sit_ground (sits, knees up) on the mattress | hands rest on the mattress | shocked ("confused") at 39.9 |
| 11-12 | 43.50-49.90 | scarecrow | static prop on its pole; knife stuck in the straw chest; one straw drifts down | none (props) | - | - |
| 12 | 47.30-49.90 | bird | lands on the scarecrow's arm | **needs a bird model - none in assets/ (animals must be real models)** | - | - |

| 11-12 | 43.50-49.90 | knife in the scarecrow | owner: knife VERY clear - 1.6x, blade buried in the robe beside the pole, whole handle sticking out toward the camera side, soft glowing outline; camera ends on it (11) and starts on it (12) | - | - | - |