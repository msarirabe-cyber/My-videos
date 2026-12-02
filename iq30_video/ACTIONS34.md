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
| 8 | 28.70-33.40 | car thief | creeps to the parked car, pulls the fuel flap, flinches at the hazard lights (~31.9), runs | walk_sneaky_2 section -> pass_object reach (right arm) -> surprised (first 0.5 s) -> run_start/run | right fingers hook the flap edge (IK + grip) | masked |
| 9 | 33.40-37.40 | bank thief | bursts out of the bank running, sack over the right shoulder; a roll falls out at ~36.4 | run_start -> run (legs, spine, left arm); right arm IK to the shoulder | right hand grips the sack neck on his shoulder (Child Of hand, auto-grip) | masked |
| 10a | 37.40-38.60 | attacker | lunges toward the dark figure, knife in the right hand; HARD CUT before reaching it | run_start (first 0.8 s) | fingers wrapped around the knife handle (auto-grip) | angry |
| 10b | 38.60-43.50 | medics 1-2 | run the stretcher to the ambulance, then shut the doors | run_jog (legs/spine), arms IK to the stretcher rails; push door = pass_object reach | hands grip the rails / flat on the doors | neutral |
| 10b | 38.60-43.50 | attacker | sits up on the stretcher, confused, hands empty | sit_ground (sits, knees up) on the mattress | hands rest on the mattress | shocked ("confused") at 39.9 |
| 11-12 | 43.50-49.90 | scarecrow | static prop on its pole; knife stuck in the straw chest; one straw drifts down | none (props) | - | - |
| 12 | 47.30-49.90 | bird | lands on the scarecrow's arm | **needs a bird model - none in assets/ (animals must be real models)** | - | - |
