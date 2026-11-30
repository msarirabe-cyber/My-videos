# QA REPORT - tepee_short (How to Build a Tepee)
Final: `outputs/tepee_final.mp4` (51.6 s, 1080x1920, 30 fps, voice + SFX, no music, no text). Rendered 720x1280 Cycles 8 spp + OIDN on 10 helper sessions (~30 s/frame), lanczos upscale.

## Status: NOT ALL SCANS PASS - see the FAIL rows. Sent to the owner as the current final with these open issues listed.

## 1. Automated scans (every frame, 1548 frames, `scripts/qa.py` + `scripts/qa_report.py`)
| scan | frames checked | failures | result |
|---|---|---|---|
| 1 Jitter - head, spine, shoulders, arms, hands, hips | 1548 | 0 | PASS - smoothed mocap; the two hidden relocations (18.9 s, 40.0 s, she is off-frame) are excluded |
| 1 Jitter - feet | 1548 | 152 | FAIL - max 6.6 mm residual at heel strikes in the first walk (1.1-2.7 s) and the walk-to-point blend |
| 1 Jitter - camera | 1548 | 2 | 2 frames at the very first/last frame (smoothing edge) - FAIL (edge only) |
| 2 Height | 1 | 0 | PASS - Awinita 1.62 m body (1.64 m incl. hair) |
| 3 Seats / cars | - | - | not applicable (nobody sits) |
| 4 Joint limits (elbows, knees, wrists) | 1548 | 0 | PASS - max elbow 89, knee 74, wrist deviation 9 deg |
| 5 Body x own dress | 1548 | 319 | FAIL - worst 17 triangle pairs |
| 5 Body x own braids | 1548 | 94 | FAIL - worst 9 triangle pairs |
| 5 Pole x pole | 1548 | 70 | FAIL - worst 66 triangle pairs |
| 5 Pole x cover | 1548 | 0 | PASS |
| 5 Awinita x cover | 1548 | 0 | PASS |
| 5 Awinita x poles | 1548 | 0 | PASS |
| 5 Awinita x rope / liner / flaps / fire ring / hides | 1548 | 0 | PASS |
| 6 Hands holding things | - | - | not applicable - she never holds anything (by design); her hands never touch a prop (scan 5 above) |
| 7 Feet - sink (> 1 cm under ground) | 1548 | 0 | PASS - moccasins grounded per frame |
| 7 Feet - float (> 1 cm above ground) | 1548 | 13 | FAIL - 13 frames during the walks (first walk, stepping out of the door, final walk) |
| 7 Feet - slide (planted foot moving > 1 cm/frame) | 1548 | 148 | FAIL - walk-to-point blend at 2.4-2.9 s and 4.4-4.8 s (mocap clip blends) |
## 2. Character: Awinita (remake)
- Base "Awinita" by Seleech (CC BY 4.0) is a costume figure (feather war bonnet, crop top, bow). The prompt forbids that, so only her look (warm medium-brown skin, dark hair, braids, build) was kept and she was rebuilt on a MakeHuman/MPFB2 body (CC0) with a full rig, face units and finger bones, 1.62 m.
- Outfit: buckskin dress (WDG tunic, CC0, recoloured), moccasins (CC0, recoloured), two braids (MakeHuman braid01 split into two).
- Compare still (original vs remake): `assets/characters/cast/awinita/compare.jpg`.
- Not done from CAST_TASK.md: expression sheet, full 80-clip mocap library, hands sheet - only what this video needs was built.

## 3. Independent review (fresh agent that did not build the video)
Round 1 (key-pose stills, before the final render) found: no visible smoke inside, no visible flames, smoke flaps unreadable (one looked like a dish), rope not visible, wind streaks like wires, spongy cover texture, braids brown in sunlight, her leg near the door edge when walking out, bundle not visible during the walk-in, close-up stills shot from behind.
Fixed: smoke cone normals (smoke now fills the lodge), flames 3x brighter, flaps rebuilt as flat dark hides hinged on the cover and opened, rope thicker/darker, wind/cold-air streaks thin soft wisps, calmer tan hide texture, near-black low-shine braids, door 1.2 m wide, grass cleared on her walking line.
Disputed (intended): poles mid-fall / rising / flying in on their own are the "moves into place on its own" design.
Round 2 (25 frames from the final video) - verdict: **NOT READY**.
- Reads well: 5.0 lean, 6.2 topple, 8.7 tripod rises, 9.6 feet spread, 11.2 poles fly in while she directs, 18.2 cover wraps, 23.9 walk-out, 35.0 liner + smoke out, 47.4 pack-up. She never holds anything; no text; no disrespectful depiction.
- Must-fix: (1) 15.6 s sewing macro unreadable (flat blobs, floating bars, no visible awl/sinew); (2) smoke-flap poles run out of frame / into the ground (0.5, 25.6, 38.6, 41.6 s); (3) the end bundle reads as a white box; (4) 44.9 s head bowed, beside not in the doorway, door panels look split.
- Should-fix: streaks read as wires and the 38.6 s wind comes from the wrong side; fire/smoke too weak at 20.8/21.9/27.5 s; rope sits mid-pole as hooks at 7.6 s; a flap looks detached at 30.4 s; the bundle isn't seen behind her at 2.0 s; liner barely visible at 32.2 s.
- Minor: she is cropped at the frame edge (3.6, 9.6 s), jarring dusk at 41.6 s, plain light dress.

## 4. Known remaining issues
- Brief pole-on-pole contact while the 17 poles fly in (10.3-11.8 s) and while the tripod lifts (3.5, 4.7, 8.5 s).
- Small body-dress / body-braid touches (a few triangles), mostly during the first walk.
- Foot slide during the walk-to-point clip blend (2.4-2.9 s, 4.4-4.8 s).
- A smoke-flap pole stands at the front-left of the lodge (visible in the opening and dusk shots).
- At 44.9 s her head is bowed (idle clip), not lifted to the sunrise.
- The tied pole bundle at the end reads as a pale block from the high camera.
