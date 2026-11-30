# QA report - oven_phone_short (owner deadline 3:00 pm EST, 2026-11-30)

**Status: delivered on the deadline (2:36 pm EST) with KNOWN OPEN PROBLEMS.** The scans ran on every frame, and an independent review was done in a fresh session (qa/INDEPENDENT_REVIEW.md). The review said "NOT READY". The problems below marked OPEN were not fixed before the deadline.

## Automated scans (qa_seg.py, every frame of each segment's final scene; raw numbers in qa/scan_seg*.json)
| Scan | A bathroom 1-96 | B desk 90-196 | C rice 195-291 | D oven/fire 291-516 |
|---|---|---|---|---|
| Height (m) | 1.74 | seated | 1.75 | 1.74 |
| Joint limits (elbow 150 / knee 145 / wrist 80), failing frames | 0 | 0 | 0 | 0 |
| Feet below the floor > 1 cm, frames | 0 | 0 | 6 (max 1.3 cm) OPEN | 0 |
| Body vs set overlaps, frames | 0 | all (shirt against the chair back = seated contact; fingertips on the keys) | 227-233 (hand on the counter) | 298-319 (shirt brushes the counter/oven), 354-361 (hand inside the oven placing the phone) |
| Shake (residual after a 5-frame smooth), max mm | 8.5 | 7.7 | 31 (hands, during the fast "two-hand" mocap) OPEN | 65 (feet/hands in the startled jump + walk; real fast motion) |
| Camera shake residual, max mm | 15.6 | 11.8 | 34.6 (at the start of the glide, 195-204) OPEN | 18.6 |

Fixed during the scans: the left wrist was bent 120° (now 23°), shoes sank 3-4 cm in the bend (now on the floor), the arm went through the toilet rim, the shirt touched the towel rail, the desk hands sank into the table (he now sits at a normal chair height with his feet on the floor), his head, hair and glasses went into the oven (D 323-363), the camera jolted at the blast, and he stood next to the flames after the blast (he now jumps back and walks away; the closest flame is 0.44 m).

## Independent review (fresh session) - open problems
- OPEN: the phone grip at the start is fingertip-pinched; the fingers stay clawed after the drop; the phone hops from the seat rim into the bowl at f31-35; there is little water/splash visible.
- OPEN: desk - the fingers hover 1-3 cm above the keys; his eyes look over the screen, not at it; no clear frown.
- OPEN: rice beat - the rice bag reads like a milk carton; his head is cropped at f223-240; the phone colour pops at f249-255; there is no impatient finger tap (the hand is a fist).
- OPEN: the laptop -> kitchen glide at f193-198 is too fast (a whip).
- OPEN: the flames are flat 2D cards; the phone on the rack is hardly visible.
- OPEN: colour mismatch - the desk shot is cooler and paler, and the kitchen close-up is washed out.
- Not an issue: no subtitles (the owner adds captions); no IDIOT text (the owner removed it today).

## Final assembly notes
- Frames 301-386 were re-rendered from the fixed oven-bend motion: no head, hair or glasses in the oven.
- Frames 418-421 (during the white flash) come from the previous oven-segment version; the hips are off by up to ~10 cm, hidden by the flash.
- Frames 436-469 were rendered at 10 spp; a light median filter cleans the grain on 419-470.
- Exposure is matched per scene (desk -8%, kitchen close-up -5%, +6% contrast). No colour tint.
- Subscribe stickers (red, no words) are composited from an occlusion-correct Blender pass: bathroom wall, desk top, kitchen tiles (x2).

## Render
720x1280 Cycles (12-20 spp + OIDN, no motion blur), upscaled to 1080x1920 (lanczos). Rendered in parallel across helper sessions and this session.
