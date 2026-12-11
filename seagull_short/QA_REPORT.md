# QA report - seagull_short ("stare it down")

Final: outputs/seagull_final.mp4 (11.4 s). Sent with the review problems marked NOT FIXED below - owner chose to finish now.
Video: 302 frames @24 fps (12.6 s source) played at 1.1x = 11.4 s, 1080x1920. Voice ends 1.4 s before the end.

## Automated scans (every frame, before the final render)
| Scan | Frames checked | Failures |
|---|---|---|
| Jake joint limits (mocap.check) | 180 | 0 |
| Jake self-intersection | 180 | 0 |
| Jake body through props (blanket, basket, fries) | 180 | 0 (fixed: right hand went into the basket - basket moved) |
| Jake foot slide | 180 | 0.6-0.8 cm before planting, 0 after |
| Jitter (head, hands, spine; 2nd difference > 2 mm) | 180 | 0 (fixed: slowed clip stepped every 4 frames, 5 mm - smoothed, max now 0.65 mm) |
| Gull touching Jake / props, gull below sand | 180 | 0 |
| Camera inside a mesh (Jake, gull, props) | 180 | 0 (fixed: 5 frames inside the gull / Jake's head - camera paths moved) |
| Eye turn > 35 deg | 180 | 0 (fixed: 181 frames - gull moved in front, small head turn added) |
| Floor (mocap.check vs floor_z) | 180 | 1 report, 1.7 cm below floor_z = 0.3 cm above the sand, i.e. sitting on the 4-8 mm blanket: OK |
| Panther paws vs ground (sink/float > 3 cm) | 135 | 0 (fixed: 61 frames sank 3-8 cm - root kept on the ground per frame) |
| Camera inside the panther | 135 | 0 |
| Heights | Jake 1.78 m standing (seated 0.88 m); gull wingspan 1.35 m; panther 2.0 m nose-tail | - |
Scan files: outputs/scan_beach.json, outputs/scan_jungle.json.

## Independent review (fresh agent that did not make the animation; contact sheets, voice, plan, rules)
Findings and what was done:
1. Gull leaves frame f37-67 during "disturbs your picnic" - NOT FIXED in this version (beach not re-rendered under the 30-min deadline).
2. Over-shoulder f79-91 looks into the darker bush side of the beach sky - NOT FIXED (it is the same beach, other direction).
3. f97-115 head turned far to the side during the stare - PARTLY (head turn constraint 0.45); NOT re-rendered.
4. Push-in on the eye f121-133 feels creepy (cartoon eyes, extreme profile) - NOT FIXED.
5. "Hard cut" f133-139 - not a cut: fast glide between sampled frames (every 6th frame on the sheet); the gull enters at f141.
6. Gull flinch weak f145-151 - NOT FIXED.
7. Jungle ground texture looks smeared - NOT FIXED.
8. Panther frozen f204-240 and mouth opening late (f276) on "predator" - FIXED: panther clip shifted 28 frames; it now crouches/stalks during "stare-down" and opens its jaw on "predator" (f248).
9. No fangs in the snarl - model limitation (its own animation shows lips/tongue).
