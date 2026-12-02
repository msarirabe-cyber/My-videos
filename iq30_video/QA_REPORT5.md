# iq30 scene 5 (hospital) - QA REPORT (2026-12-02)
Final (v2, owner: surgeon hands still while holding): outputs/scene5_1920x1080.mp4 (16.9 s, 406 frames @24 fps, rendered 480x270 Cycles + PS1 pass -> nearest upscale). Phone copy: outputs/scene5_960x540_phone.mp4.
Contact sheets (every frame): qa5/sheet_000-013.jpg. Scan data per shot: qa5/qa_2a/2b/3/4.json (script: scripts/shot5.py --qa).

## Automated scans (every frame of every shot)
| Scan | Frames | Result |
|---|---|---|
| Joint limits (CLAUDE.md 10.2, mocap.check) | 406 | 0 failures after fixes (surgeon knees were 5-10 deg past straight -> knee unlock IK; shot 4 checked clean) |
| Floor / feet sinking | 406 | 0 (nurse knee was under the room floor -> fixed with floor_z + fix_floor) |
| Foot sliding (after planting) | 406 | 0.0 cm all characters |
| Character vs character mesh overlap | 406 | 0 in shots 2 and 4; shot 3: nurse arms touch the patient's leg region while wrapping (intended contact zone, see below) |
| Body vs set/props (triangle overlap) | 406 | reported, not all 0 - see "open" |
| Jitter (bone rotation 2nd difference > 2 deg/f^2) | 406 | spikes only during real actions (hand-over, pat, head turns); all curves Gaussian-smoothed |
| Heights | stills | surgeon 1.78, OR patient 1.81, nurse 1.77, ward patient 1.74, doctor 1.82 m |
| On-screen text | sheets | none (hospital sign letters replaced with a blank plate; monitor shows traces only) |

## Independent review (fresh reviewer that did not make the animation; contact sheets + plan + rules only)
Verdict on draft 1: shot 1 yes; 2a partly; 2b no; 3 partly; 4 no. Fixed after the review:
- shot 4: doctor "marching" legs and backward lean (from a clip section + knee/posture helpers) -> calm looped idle, no lean; head pat now a hand landing on the crown
- shot 4: lollipop was visible in the wrong hand -> fixed, enlarged, handed over at 14.35 s
- shot 4: camera reframed (both full figures, faces in frame)
- shot 2b: camera started inside furniture (frames 144-162) -> path moved; surgeon framed larger
Not fixed (said plainly):
- 2a: fork and banana come up together on "fork" (no clip raises one hand then the other) - banana visible ~1 s before the word
- 2b: the table patient's face is only partly visible; the surgeon's glances are small head turns, no shrug (shrug clip dropped his hands)
- 2/3: the "operating room" is the same furnished hospital room (dressed with surgical lamp + monitor)
- 3: nurse's knee/torso close to the bed frame (overlap flagged by the scan); cast leg's foot touches the mattress; the cast "grows" rather than being visibly rolled
- grips: fork/banana/lollipop handles overlap the PS1 mitten fingers (flagged by the scan every held frame) - the PS1 hands can't wrap cleanly
- shot 3 has ~1 s where the nurse partly hides the patient's face
- doctor wears the model's white jacket over a shirt (reads as a white coat at distance)
- owner 2026-12-02: surgeon's hands must be still while holding -> from 4.85 s every bone except neck/head holds (fork moves 0.07 mm total; scripts/shot5.py --handcheck)
