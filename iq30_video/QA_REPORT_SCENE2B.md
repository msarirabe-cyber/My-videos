# iq30 scene 2B - QA REPORT

**Status: scans NOT all passing - see 'Remaining failures'. Video saved but not signed off.** (UPDATES 2026-11-29: scans + independent review)

All scans run on EVERY frame of the final animation (frames 1-322, 24 fps) by `scripts/scene2b.py --qa` (shot 2 has no people: TV only).

## 1. Automated scans

| Shot | Character | Height m | Shake max (mm / deg) | Shake frames >2 | Lowest point vs floor (cm, min/max) | Joint-limit frames | Inside props | Lamp-post clearance (cm) | Self-intersection (capsule test) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | you | 1.743 | 0.4 / 0.09 | 0 | -0.1 / 0.1 | 0 | 0 | - | l_thigh x r_thigh: 97 |
| 1 | lamp_walker | 1.714 | 2.74 / 0.38 | 7 | -0.6 / 0.9 | 0 | 0 | 0.3 | 0 |
| 1 | hose_man | 1.843 | 0.22 / 0.26 | 0 | -0.2 / 0.4 | 0 | 0 | - | 0 |
| 1 | hydrant_man | 1.331 | 1.21 / 0.28 | 0 | -0.6 / 0.9 | 0 | 0 | 465.7 | 0 |
| 3 | you | 1.753 | 10.12 / 1.85 | 11 | -0.6 / 0.9 | 0 | 0 | - | l_thigh x r_thigh: 61 |
| 4 | you | 1.752 | 1.33 / 0.29 | 0 | -0.5 / 0.8 | 0 | 0 | - | l_thigh x r_thigh: 85 |
| 4 | cone_man | 1.774 | 5.44 / 0.34 | 12 | -0.6 / 0.9 | 0 | 0 | 43.1 | l_foot x r_foot: 8, l_shin x r_foot: 2, r_shin x l_foot: 2 |

| Shot | Camera shake max (mm) | Still frames | Min gap between characters (m) |
|---|---|---|---|
| 1 | 1.5 | 0 | 0.568 |
| 3 | 0.0 | 0 | 9.9 |
| 4 | 0.05 | 0 | 8.125 |

| Hand contact | Frames | Gap mm (min / max) |
|---|---|---|
| toothbrush handle through his right fist (fist centre to handle axis; hand radius ~25 mm) | 86 | 0.0 / 0.0 |
| hose nozzle in his right fist | 86 | 0.0 / 0.5 |
| leash end inside his closed right fist (gap = depth inside the fist, must be > 0) | 86 | 17.2 / 17.2 |

| Shot | Character | Mesh leg-overlap frames |
|---|---|---|
| 1 | you | 0 |
| 1 | lamp_walker | 3 |
| 1 | hose_man | 0 |
| 1 | hydrant_man | 0 |
| 3 | you | 1 |
| 4 | you | 0 |
| 4 | cone_man | 25 |

### Reference comparison (`style/compare_reference.py outputs/scene2b_960x540.mp4`)
```
=== FULL VIDEO ===
measure                                         REF range     OURS  RESULT
% still frames                              0.07-   2.83     0.31  PASS
zoom speed median %/s                       7.64-  35.88    18.43  PASS
zoom speed p90 %/s                         23.92- 178.09   164.93  PASS
sideways speed median %/s                  13.69-  41.64     3.84  TOO LOW
sideways speed p90 %/s                     78.68- 195.94    46.64  TOO LOW
a fast move every (s)                       0.95-   2.11     3.34  TOO HIGH
fast move length (s)                        0.23-   0.60     0.62  TOO HIGH
sharpness in fast moves (x calm)            0.55-   1.21     0.89  PASS
subject x (0.5=centre)                      0.48-   0.53     0.46  TOO LOW
subject y (0.35-0.45)                       0.34-   0.45     0.37  PASS
% calm frames subject in middle third      88.89- 100.00   100.00  PASS
hard cuts per 30 s                          0.00-   8.82     6.73  PASS
% time pushing in                          33.36-  70.47    50.16  PASS
% time pulling back                        17.14-  53.50    32.09  PASS
speed jitter in calm                        0.44-   1.85     0.47  PASS
ease REF : 0.54 0.68 0.77 0.82 0.85 0.83 0.80 0.75 0.67 0.53
ease OURS: 0.50 0.69 0.82 0.97 0.92 0.83 0.80 0.63 0.53 0.40
cut times: [3.58, 5.79, 8.21]
OUT OF RANGE: 5

=== FIRST 4 SECONDS ===
measure                                         REF range     OURS  RESULT
% still frames                              0.83-   5.79     1.04  PASS
zoom speed median %/s                      12.76-  59.22    84.55  TOO HIGH
zoom speed p90 %/s                         24.39- 248.10   244.07  PASS
sideways speed median %/s                   9.23-  45.23    37.38  PASS
sideways speed p90 %/s                     49.15- 155.07   275.82  TOO HIGH
a fast move every (s)                       0.50-   4.04     2.00  PASS
fast move length (s)                        0.12-   0.70     1.73  TOO HIGH
sharpness in fast moves (x calm)            0.47-   4.61     0.34  TOO LOW
subject x (0.5=centre)                      0.48-   0.52     0.52  PASS
subject y (0.35-0.45)                       0.26-   0.45     0.35  PASS
% calm frames subject in middle third      92.31- 100.00   100.00  PASS
hard cuts per 30 s                          0.00-   7.43     7.50  TOO HIGH
% time pushing in                           8.26-  82.64    11.46  PASS
% time pulling back                        16.53-  90.08    88.54  PASS
speed jitter in calm                        0.57-  11.03    12.42  TOO HIGH
ease REF : 0.55 0.68 0.81 0.83 0.86 0.85 0.80 0.75 0.67 0.57
ease OURS: 0.27 0.52 0.57 0.77 0.67 0.69 0.56 0.58 0.58 0.40
cut times: [3.58]
OUT OF RANGE: 6
```

### What the scans mean
- **Shake**: deviation of every head/neck/spine/shoulder/arm/hand bone from a smooth 7-frame cubic fit (Savitzky-Golay), mm / deg. Limit 2 mm / 2 deg.
- **Lowest point vs floor**: lowest skin vertex minus the floor, every frame. Limit +-1 cm.
- **Joint limits / Inside props / self-intersection (capsules)**: `mocap.check` on every frame (CLAUDE.md 10.2 limits; props = lamp post, hydrant, toothbrush, door leaves...).
- **Lamp-post clearance**: exact distance from every skin vertex to the pole surface (surface of revolution), negative = inside.
- **Mesh leg overlap**: exact triangle-overlap test between the left-leg and right-leg faces of the skinned mesh (the capsule test is only an approximation).

### Remaining failures (NOT fixed - owner decision needed)
1. **Cone-hat man (shot 4, small, ~10 m away)**: inner thighs/feet of the walking legs overlap on 25 of 125 frames (mesh test), and up to ~5 mm shake on 12 frames. Cause: psx_male_02's wide jeans + the CMU walk; another walk clip (walk_basic) was worse (59 frames). Fixing it needs hand-keyed leg spreads, which UPDATES 2026-11-29 #1 forbids.
2. **Lamp-post walker (shot 1, small)**: leg overlap on 3 frames of the walk; 2.7 mm shake on 7 frames.
3. **Shot 3, him**: 10 mm "shake" on 11 frames = the impact frames of the door-frame bonk (the body stops dead against the frame - that is the action, not a tremor); legs overlap on 1 walking frame.
4. The capsule self-intersection test flags his thighs while standing (shots 1, 3, 4); the exact mesh test shows 0 overlap there (except 1 walking frame in shot 3) - the capsules are fatter than his legs.
5. **Reference comparison** (`style/compare_reference.py`): 5-6 measures out of range. They are the consequence of this video's overrides (16:9 long-form, HARD CUTS, gentle camera - PROMPT.md override 5) vs the 9 vertical Shorts the tool compares against (fast continuous moves every 1-2 s).

## 2. Independent review (fresh reviewer that did not make the animation; 4 passes)
- Pass 1: FIX NEEDED - toothbrush floating beside the fist; street gags unreadable; lamp-post walker never hits the pole; hose in the air; TV brand logo text; shot 3 bonk invisible, head stuck tilted; shot 4 face never seen, head over-turned, car on the road.
- Pass 2: FIX NEEDED - gags cropped; head "into" the frame (it actually stopped 35 cm short); shot 4 look-back late.
- Pass 3: shots 1 + 2 PASS; shot 3 camera behind him; shot 4 look-back late with a head snap.
- Pass 4: shot 3 PASS; shot 4 - head snap at the end (a head-turn layer flipping during the shrug). Fix: the layer was removed; the "unsure" beat on "weird" is now the real mocap shrug seen over his shoulder (his face is not seen in shot 4). Small collar poke at f160-170 in shot 3 not fixed.
All fixes per pass are in the git log ("review fixes").

## 3. Changes vs SCENE2B_PLAN.txt
- Shot 2 = the TV "WORLD IQ" graph (owner change on main), not the brain.
- Dog gag -> man walking a fire hydrant on a leash (the dog model has no skeleton).
- Shot 3 ends on his grin after the bonk (no clean mocap for side-stepping out through the door).
- Shot 4: the double door already stands open when we cut in (no mocap for pushing a door; the IK push failed the contact/shake scans), he stands on the threshold, watches the car on the sidewalk and the cone-hat man, shrugs on "weird".
