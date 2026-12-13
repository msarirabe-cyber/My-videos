# door_short - QA report (v4, 2026-12-13)

91 frames at 30 fps (3.0 s). Rendered in Cycles at 540x960 with 10 samples and denoising, then upscaled to 1080x1920 (lanczos) with a grade of contrast 1.07 and saturation 1.13.
Character: teen_boy (CC BY) scaled to 1.72 m, with its ARKit face blendshapes. Mocap: CMU idle_still, buy_handover (the push) and surprised (startle, upper body only).

## Owner fix list (from the review of door_final v2)
| # | Problem | Fix | Status |
|---|---|---|---|
| 1 | Glass invisible, then a cracked pane pops in | Tinted glass with Fresnel reflections, visible for the whole swing. At the hit frame the pane is swapped for Voronoi shards with thin crack gaps, then the shards burst outward | fixed |
| 2 | Left forearm through the wall and door post | Hinge moved to his left, so the startle arm goes into the open doorway. Brick beside the door replaced by glass sidelights. Scan: 0 body-vs-prop hits | fixed (scan 0) |
| 3 | Head hides the door hitting the spike | Camera inside the shop looking out. The hit is filmed about 54 deg off the door face, with him visible through the doorway | fixed |
| 4 | Shards float, drift and vanish | Shards fall with gravity, bounce once, then rest. The landing height is the real floor (0.024 m inside, which was hiding them before). Scan: all shards rest on the floor at the end | fixed |
| 5 | No shock face, looking up | Shock blendshapes (brows up 60-70%, eyes wide 60%, jaw 45%, eyes looking at the door), head damped-tracked toward the broken door. The camera ends on his face from the front | fixed |
| 6 | Frozen 2 s ending | Clip ends 1.5 s after the hit; the camera keeps pushing in on his face | fixed |
| 7 | Tilted shot, wall fills the frame, claw hand, spike looks like a post | Level camera at chest height, no brick beside the door, relaxed curl on the left fingers, longer shiny spike on a black post | fixed |
Kept: the grip on the bar (IK-locked wrist, fingers curled until they touch), the push step, and the crash sound at the hit frame.

## Automated scans (every frame, 1-101)
| Scan | Frames | Failures |
|---|---|---|
| Body vs walls, door, frame, bar and spike (mocap.check, evaluated mesh) | 91 | 0 |
| Self-intersection (capsules) | 91 | 0 |
| Joint limits (CLAUDE 10.2) | 91 | 0 |
| Elbows over 145 deg (evaluated pose, includes IK) | 91 | 0 |
| Floor penetration / feet | 91 | 0 (slide after planting 0.0 cm) |
| Fingers into bar over 3 mm (mesh vs bar BVH) | 34-44 | 0 |
| Wrist on bar (IK target gap) | 34-44 | 0.0 mm |
| Camera inside or within 5 cm of any mesh | 91 | 0 |
| Camera shake (direction-flipping acceleration over 2 mm) | 91 | 1 (f40, where the glide turns up into the high angle) |
| Head shake | 91 | 1 (f58, the startle onset - intended) |
| Hand shake | 91 | right f33-34, 43-44, 51; left 0 - the grip on/off blends and the startle snap (intended fast actions, see below) |
| Shards on the floor at the end / still moving | 71 shards | 0 / 0 |
| Height | - | 1.72 m at rest |

## Not fixed / honest notes
- The hand-shake flags are fast real changes of direction (taking the handle, letting go, the startle jerk), not idle jitter. They are smoothed with a 2-frame Gaussian and eased 10-frame IK blends, but still show as single-frame direction flips.
- The self-intersection check uses the mocap skeleton, so it does not include the IK-adjusted right arm or the masked startle on the upper body. The mesh-vs-props scan does include them.
- The glass shatter is my own Voronoi plus ballistic code. The Cell Fracture add-on and rigid-body sim were not used (they're not available in this headless bpy).
- The set (door, frame, spike, walls, sidelights) is built in code, not from model files.
- Independent review: see below.

## v4 changes (after the review of v3)
- Glass: stronger teal tint and Fresnel reflections, plus two frosted safety bands on the door, so the moving door reads as glass.
- Shards burst on the hit frame or the one after, and fall faster (no upright block hanging in the air).
- Camera starts to the right of the handle, so the bar doesn't cover his face. The hit is filmed from a high angle, so the door's swing into the spike tip is visible. The shot ends on a high angle of him over the shards and the broken door, still moving.
- Left arm stays in its relaxed idle pose (the startle clip no longer moves it, so no stiff forearm across the chest).
- Stronger shock face (brows up 85-90%, eyes wide 70%, jaw 50%). Ending shortened to 1.1 s after the hit. Render: 91 frames in 8 min 42 s (Cycles CPU, 10 samples, 540x960), upscaled to 1080x1920.

## Independent review (fresh agent, of the v4 eye-level camera version)
Verdict NOT READY. Its top points and what was done:
1. The hit wasn't readable from eye level: the door's swing was mostly toward the camera. **Changed**: the hit is now shot from a high angle (frames 47-75).
2. "The handle doesn't move with the door": it does (the bar is parented to the door, scripted check). From eye level the door swung toward the camera, so the bar barely moved on screen. The high-angle camera shows the swing. **Partly fixed (readability).**
3. Body acting is weak. **Not fixed**: the wide push stance (buy_handover mocap), the small startle (surprised clip, upper body only), and the stand-still opening (idle mocap). These need different mocap clips or a different push action.
