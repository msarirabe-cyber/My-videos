# Rules for every video in this repo

## Character movement = motion capture (no hand animation)
- ALL character body movement must come from the mocap clips in `mocap/clips/`
  (CMU motion capture, free for commercial use - see `mocap/README.md`), applied
  with `mocap/mocap.py` (`mocap.Sequence` + `mocap.apply`). Do NOT hand-key limb
  rotations and do NOT use the rigs' built-in animations (walking, sit, salute,
  shakehand ...) for body movement, even if a bundle's PROMPT.md suggests it.
- Pick clips from `mocap/clips.csv`. Chain them with `Sequence.add(..., blend=0.3-0.5)`.
- Place and scale the character first, then `mocap.apply(arm, seq, at=..., heading=...)`.
- Sitting: build the seat with `mocap.fit_chair` (or check your own seat with
  `mocap.check`). Climbing a ladder: `mocap.fit_ladder`. Falls/lying: `mocap.fix_floor`.
  Hands on props: `mocap.fix_hands`.
- Run `mocap.check(arm, res, obstacles=[...props...])` for every character in every
  shot and fix anything it reports (floor, props, self-intersection, joints).
- Allowed on top of mocap: facial expressions/shape keys, eye direction, small
  head turns, finger poses for holding objects, and props parented to hands.
- If no clip fits an action, add one from the CMU set (github.com/una-dinosauria/cmu-mocap,
  `mocap/tools_downsample.py`) and list it in `clips.csv` - never use NC/ND mocap
  (LAFAN1, Bandai Namco, ...).
- Add to the video's CREDITS.md: "Motion capture: CMU Graphics Lab Motion Capture
  Database (mocap.cs.cmu.edu), created with funding from NSF EIA-0196217."

## Blender
- If Blender isn't installed, `pip install bpy==4.2.0` into a Python 3.11 venv
  works (download.blender.org is blocked by the network proxy here).
