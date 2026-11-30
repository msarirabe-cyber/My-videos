# QA_REPORT - turkey_short (UPDATES 2026-11-29: scans + independent review)

Status: DRAFT - final video assembly and the independent review are pending (filled in below when done).

## Automated scans (every frame, qa_scans.py; A = frames 1-75, B = frames 71-609)

| scan | frames | failures | notes |
|---|---|---|---|
| Heights | all | 0 | idiot 1.75 m (lead_man, head-top joint 1.70-1.79), wife 1.66 (woman), grandma 1.58 (old_woman), kid 1.28 (kid) - cast built to these heights |
| Feet sliding / floor | 1-609 | 0 | planted toes drift < 1 cm everywhere |
| Knee / elbow hyper-extension | 1-609 | 0 | |
| Wrists > 80 deg | 1-609 | 0 | |
| Body vs fryer/pot | 255-380 | 0 after fix 2 | v1/v2 had his legs through the pot (9.2-10.8 s); fryer now placed where his body never goes: closest leg/hip joint 40 cm from the pot axis (burner ring radius 19 cm) |
| Jitter (rotation accel > 2 deg/frame^2 on head/spine/shoulders/hands) | 1-609 | A 17, B 241 | all inside fast real actions from the mocap (startle 0.6-1.0 s, the bend to lower the bird ~8.1 s, the fireball jump-back 10.1-10.8 s, the run 11.7-13 s) - real motion speed, not shaking; calm/idle stretches have 0 spikes. NOT zero: reported honestly |
| Body-to-body distance (joints < 35 cm) | 418-609 | 886 joint pairs | kid's left forearm to wife's right hand 18-25 cm joint-to-joint (skin gap ~8-10 cm, not touching); the rule asks 15 cm. NOT fixed (owner asked to fix only the pot pass-through) |

## Reference style comparison (style/compare_reference.py)
- v1: 6 out of range (full), 5 (first 4 s) - camera swung through angles (fixed by a tracked camera target).
- v2: 6 out of range (full), 4 (first 4 s): sideways speed still above the references, one extra detected "cut" in the first 4 s. qa/compare_v1.txt, qa/compare_v2.txt.

## Known deviations from the PROMPT (not fixed)
- House: assets/buildings/suburban_house has no garage -> suburban_shabby_house (CC BY) used.
- Wife: no holiday dress exists in cast/woman -> "work" outfit (pale blouse, charcoal trousers, flats).
- Idiot: no apron (not in cast/lead_man); fingers are relaxed, not wrapped round the T-handle.
- Turkey on its rack ends up beside the pot, not inside it, after he lets go.
- Look side-by-side vs Zack D frames not done: no reference frames in the repo and YouTube is blocked here.

## Independent review
(pending)
