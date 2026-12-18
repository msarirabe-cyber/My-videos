# one in six million - QA report

## Every-frame scan (scripts/sm_scan.py, 405 frames, run before the final render)
| check | result |
|---|---|
| camera path through any mesh (ray cast along the whole path) | 0 hits |
| people overlapping each other (woman, big man, Jake, Jake's 8 onlookers) | 0 |
| anyone but the big man touching the phone / anyone but Jake touching the table | 0 |
| Jake's hand into the table top (real skin, not bones) | none: lowest skin 1.4 mm above the top on every frame |
| feet floating or sinking (more than 3 cm) | 0 (lowest points -1 to 8 mm) |
| eyes turned more than 30 degrees | 0 (was 49 frames on the woman: her eyes followed the lens 8 cm away and looked crossed; removed) |
| heights | woman 1.655 m, big man 1.955 m (a head taller than everyone), Jake 1.747 m |

## Fixed after the first scan
- Jake's hand sank up to 22 mm into the table and his forearm pressed into his side: the table is now a counter-height
  bistro table placed in front of his right shoulder, the elbow points out, the wrist is pinned to one spot, and each
  finger is bent until its real skin rests on the top. Middle finger folded under, ring finger lifts about 6 cm.
- The woman's eyes looked crossed in the opening close-up: eye tracking removed.
- The camera passed inside the big man's head on the lift over the city: path moved.
- The 6,000,000 number was cut off at the frame edge: made smaller and placed in view.
- The sky showed an upside-down city backdrop: skyline turned off.
- The big man's hands had a small tremor: his body curves are lightly smoothed (fingers untouched).

## Not fixed / intended
- The scan's capsule test reports the big man's thighs touching (his thick legs under the tunic) and Jake's forearm
  near his torso. Mesh renders from the side and from above show neither passes through; these are capsule false positives.
- The camera passes 3.5-4 cm from the big man's shoulder on frames 189-190 (it does not go inside).
- Jake's right wrist cannot reach the table spot on the first ~2 seconds of his idle clip; he is far off screen then.

## Found while rendering (fixed)
- Frames 124-141 ("six feet tall"): the camera passed 10-30 cm from 7 people in the stadium crowd, so the shot was a dark
  wall. Those 7 people were removed and frames 50-216 (every frame they are in view) were re-rendered from the fixed scene.

## Still not right
- Jake's hand reads as a fingertip arch (knuckles up), not a fully flat palm; the ring finger lift itself is clear.

## Render
- Scene build about 39 min; Cycles CPU 540x960, 17-28 s per frame; 405 frames plus 167 fix frames over 9 machines in about 35 min.
- Final: six_million_short/outputs/six_million_final.mp4 (also in the shared project folder), 1080x1920, 15.3 s at 1.1x,
  measured -9.1 LUFS integrated (loudnorm target -8), true peak -0.3 dBTP.
