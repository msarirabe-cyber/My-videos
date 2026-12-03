# Independent review - iq30_video scenes 10-11 (UPDATES.md 2026-11-29 rule 4)

You did NOT make this animation. Judge it only from what is here.

Read first: `UPDATES.md` and `CLAUDE.md` (repo root), then `iq30_video/PROMPT.md` (overrides for this video: 16:9, PS1 look,
NO subtitles, hard cuts between shots, gentle camera inside each shot), `iq30_video/SCENE10_PLAN.txt` (2 PM, money) and
`iq30_video/SCENE11_PLAN.txt` (3 PM, language). Voices: `iq30_video/scene10_money_voice.mp3`, `iq30_video/scene11_language_voice.mp3`.
There are no word-timing files: Whisper could not be downloaded here, so beats follow the plan times checked against
the voice loudness. The shot list with times is `iq30_video/SHOTS_SCENE10_11.md`.
Changes the owner approved at the stills stage: hug -> warm handshake + cap handed over; standing bistro tables instead of a
sitting cafe; both cashiers male; two checkouts side by side; leaves and toilet paper kept separate in the drawer.
Money must be plain generic play bills (no numbers, no real-money look, no brand). No text anywhere.

Material (24 fps, frame = round(seconds*24)+1, each scene numbered from 1):
- `sheets/s10_NN.jpg`, `sheets/s11_NN.jpg` - EVERY frame, 30 per sheet, frame number top-left.
- `keyposes/` - full-size frames at the beats (file name = scene, shot, frame).
- `closeups/` - every held object (can, bills, brick, leaves, roll, tray, phone, cap) from 3 angles at 2 frames each.
- Final videos with sound: `iq30_video/outputs/scene10_final_1080p.mp4`, `scene11_final_1080p.mp4`.

For each shot (10: 1, 2, 3, 4a, 4b; 11: 1, 2a, 2b, 3, 4, 5) answer:
"Does this look like a real human doing exactly what the voice says at that moment?" Then list EVERY problem you see
(frame numbers), including: floating or sinking, anything passing through anything, hands not really holding what they
hold, impossible joints, faces/lip-sync, foot sliding, camera problems, the visual not matching the words, text anywhere.

Write your answers to `iq30_video/review1011/REVIEW.md` (one section per shot: verdict yes/partly/no + problems with
frame numbers, then an overall verdict and a fix list in priority order). Commit and push it to this branch.
