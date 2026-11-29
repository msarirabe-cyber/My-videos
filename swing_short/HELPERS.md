# swing_short - helper-session brief (parallel build, owner deadline)

Read `CLAUDE.md`, `UPDATES.md`, `swing_short/PROMPT.md` (STAGING GUIDE at the bottom) and `swing_short/PLAN.txt` first. **Every rule applies - no compromises** (no intersections, no floating, hands on objects, nobody leans sideways - see `handpose.upright`, no text on screen, no motion blur, mocap for bodies).

## Setup (≈4 min)
```
python3.11 -m venv /root/bpyenv && /root/bpyenv/bin/pip install -q bpy==4.2.0 numpy pillow
bash swing_short/scripts/fetch_ph.sh          # Poly Haven files -> ~/work/ph
```
Run Blender scripts with `/root/bpyenv/bin/python script.py -- args`.

## Building blocks (all in swing_short/scripts)
- `park.build(light='evening'|'night'|'morning', ambulance=True/False)` - the whole set; returns `info['swing']` (`seat`, `chains`, `pivot`, `top`), `info['ambulance']` (empty, faces -X on the road at y=-11.4), `info['lamps']`.
- `chars.py` - `make_idiot()`, `make_friend_teen(0|1)`, `make_friend_girl()`, `make_worker()`, `make_firefighter(0|1)`, `make_medic(0|1)`.
- `props.py` - `swing_set`, `bucket_seat`, `hang_seat`, `chain`, `detergent`, `bill`, `bolt_cutter`, `step_stool`, `gurney`.
- `handpose.py` - `upright` (MUST run after every mocap.apply), `reach` (arm IK with elbow pole), `set_hand`, `curl`, `fit_hold` (mesh-exact grip: hand never inside the object), `tilt_head_back`, `shrug`.
- `closeups.py` - `wedged()` shows how the idiot is seated in the bucket (bucket is rebuilt around his hips, leg holes cut where his thighs pass); `head_hit`, `soap`, `crown`, `body_pts`.
- `preview.py` - the finished 0-6 s scene: copy its structure (apply_clip, write, hide_between, camera keys with a Track-To target, render loop `--render START END --out DIR`).

## Layout (metres, Z up)
Swing hangs at the origin (beam along X, the bucket at (0,0,0.42) bottom). Front of the swing = -Y. Concrete path along X at y=-4.5. Road along X at y=-13. Climbing frame at (-6.8, 3). Lamps at x=±7, ±21, y=-5.9.

## Timeline (frame = round(t*30)+1, 30 fps, 540x960, Cycles 8 samples + denoise, AgX, no motion blur)
| beat | seconds | helper | content (see PLAN.txt + STAGING GUIDE) |
|---|---|---|---|
| 1-3 | 0.00-6.10 | main session | handshake, swing, soap pour |
| 4-5 | 6.10-9.10 | helper A | squeezes into the bucket, wins, bill handed over, friends clap |
| 6-7 | 9.10-12.20 | helper B | 3 friends walk away on the path (one waves back), idiot sad + wiggles |
| 8-9 | 12.20-15.80 | helper C | locked-camera time-lapse night->sunrise (12.2-13.5), park worker + scream (13.5-15.8) |
| 10 | 15.80-18.50 | helper D | 2 firefighters: A holds the bucket rim, B on the step stool cuts each chain with the bolt cutter, swing lowered |
| 11-12 | 18.50-24.80 | helper E | medics lift him (still in the swing) onto the gurney, into the ambulance, it drives off; high wide pull-back to the end |

The idiot after the soap: blue soap gel on his hair/jacket (use `closeups.soap` style blobs, sitting ON surfaces).

## Camera continuity (one continuous camera, no cuts)
At each boundary the camera must be exactly at the key in `swing_short/scripts/cams.json` (location, target, lens) and moving. Your segment starts from the key at your start time and ends on the key at your end time.

## Deliver
1. Render your frame range to PNGs, then `ffmpeg -framerate 30 -start_number <first> -i f%04d.png -c:v libx264 -crf 16 -pix_fmt yuv420p swing_short/parts/beatX.mp4`.
2. Contact sheet of every frame (360x640, ~30/sheet) and the scripted checks (mocap.check / intersections / hands on props) - fix everything.
3. Commit your script `swing_short/scripts/beat_X.py` + `swing_short/parts/beatX.mp4`, push to YOUR branch (given in your prompt). Report: frames rendered, checks run, problems fixed, remaining 0.

## RE-TIME 2026-11-29 (NEW VOICE, FINAL RENDER) - this replaces the timeline above
Voice: swing_short/swing_voice.mp3 = 20.45 s (new). Render 0-21.45 s = frames 1-644. Times in swing_short/PLAN.txt (read it). frame = round(t*30)+1.
| beat | seconds | frames | key words (Whisper) |
|---|---|---|---|
| 1-3 (main) | 0.00-5.10 | 1-154 | bet 1.04, fit 1.82, baby swing 2.36-2.54, soap 4.60 |
| 4-5 | 5.10-8.10 | 154-244 | squeezed 5.28, winning the bet 6.88-7.70 -> NO celebration: he sits wedged, hands on the chains, a CONFETTI burst pops around him at 6.88 and falls onto him/the grass and settles |
| 6-7 | 8.10-10.90 | 244-328 | friends 8.30, home 8.66, idiot in the swing 9.64-10.18 |
| 8-9 | 10.90-14.00 | 328-421 | nine hours 11.04 (time-lapse 10.90-12.05, camera locked), park worker 12.22, screaming 13.08 |
| 10 | 14.00-16.20 | 421-487 | firefighters 14.10, chains 15.64 |
| 11-12 | 16.20-21.45 | 487-644 | hospital 16.84, still wearing the swing 17.50-18.14, subscribe 18.92-20.40 (keep the lower-middle clear), still moving on the last frame |
Camera boundary keys: cams.json now keyed by the NEW times (5.10, 8.10, 10.90, 14.00, 16.20) - same positions as before.
FINAL QUALITY: render 720x1280 (resolution_y 1280), Cycles 12 samples + denoise, no motion blur. Encode PNGs -> swing_short/parts/<beat>_720.mp4 (crf 14, 30 fps, exact frame range above). Keep every hand/no-intersection fix (write_exact, grips, wide hangers, chain/bucket overlap 0). Run your frame scan (contact sheets + mesh checks on every frame) and report numbers.
