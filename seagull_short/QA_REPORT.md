# QA report - seagull_short ("stare it down")

Final v2: outputs/seagull_final.mp4 (11.4 s). v2 = owner's change: the gull faces Jake from the start, flaps and moves around (flies at him, circles the fries, darts back), and on "don't chase it away" he waves both arms to shoo it (CMU 143_25 wave on the arm bones only, blended over the sitting clip, 7-frame smoothed).
Video: 302 frames @24 fps (12.6 s source) played at 1.1x = 11.4 s, 1080x1920. Voice ends 1.4 s before the end.

## Automated scans (every frame, before the final render)
| Scan | Frames checked | Failures |
|---|---|---|
| Jake joint limits (mocap.check) | 180 | 0 |
| Jake self-intersection | 180 | 0 |
| Jake body through props (blanket, basket, fries) | 180 | 0 (fixed: right hand went into the basket - basket moved) |
| Jake foot slide | 180 | 0.6-0.8 cm before planting, 0 after |
| Jitter (head, hands, spine; 2nd difference > 2 mm) | 180 | 0. During the shoo (f58-89) the hands really move fast, so there jitter = acceleration flipping direction every frame (> 20 mm): 0 frames. Fixed on the way: first wave blend gave 100-367 mm hand jumps (quaternion flip + 1.45x speed) - same-hemisphere blend, speed 1.0, 7-frame smoothing, 0.6 s ease-in |
| Gull touching Jake / props, gull below sand | 180 | 0 |
| Camera inside a mesh (Jake, gull, props) | 180 | 0 (fixed: 5 frames inside the gull / Jake's head - camera paths moved) |
| Eye turn > 35 deg | 180 | 0 (fixed: 181 frames - gull moved in front, small head turn added) |
| Floor (mocap.check vs floor_z) | 180 | 0. FIXED in v2: v1 had 80 frames (f114-193) where his right hand, leaning back, sank up to 8-10 cm into the sand - v1 QA only read the first report (1.7 cm) and missed it. Now the hand is lifted onto the surface with arm IK (mocap.fix_hands) |
| Panther paws vs ground (sink/float > 3 cm) | 135 | 0 (fixed: 61 frames sank 3-8 cm - root kept on the ground per frame) |
| Camera inside the panther | 135 | 0 |
| Heights | Jake 1.78 m standing (seated 0.88 m); gull wingspan 1.35 m; panther 2.0 m nose-tail | - |
Scan files: outputs/scan_beach.json, outputs/scan_jungle.json.

## Independent review (fresh agent that did not make the animation; contact sheets, voice, plan, rules)
Findings and what was done:
1. Gull leaves frame f37-67 during "disturbs your picnic" - FIXED in v2 (new gull path and camera keep it in shot).
2. Over-shoulder f79-91 looks into the darker bush side of the beach sky - NOT FIXED (it is the same beach, other direction).
3. f97-115 head turned far to the side during the stare - PARTLY (head turn constraint 0.45); NOT re-rendered.
4. Push-in on the eye f121-133 feels creepy (cartoon eyes, extreme profile) - FIXED in v4: replaced by a side shot of the stare-down with both faces in frame, and a dotted eyeline (overlay, scripts/eyeline.py, from exported eye positions) from his eyes to the gull's on "look it dead in the eye" (f101-134). The opening camera was also made livelier in v3.
5. "Hard cut" f133-139 - not a cut: fast glide between sampled frames (every 6th frame on the sheet); the gull enters at f141.
6. Gull flinch weak f145-151 - NOT FIXED.
7. Jungle ground texture looks smeared - NOT FIXED.
8. Panther frozen f204-240 and mouth opening late (f276) on "predator" - FIXED: panther clip shifted 28 frames; it now crouches/stalks during "stare-down" and opens its jaw on "predator" (f248).
9. No fangs in the snarl - model limitation (its own animation shows lips/tongue).
