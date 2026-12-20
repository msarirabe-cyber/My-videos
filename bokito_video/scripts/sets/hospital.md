# Set: hospital (Bokito video, 2007 hospital room)

`build(origin)` -> dict, `look(scene)`. Test: `/root/bvenv/bin/python test_hospital.py` (stills to wip/).

## What is where (origin = 0, floor z = 0)
- The Kidman Room (a real private hospital room model): bed head against the +Y wall (headwall with sockets),
  window on the -X wall (blinds removed, daylight and a tree outside, lawn 7 m below, pine woods far away), door on
  the +X wall, sofa + teddy bears, TV, sink, cupboards, IV stand and trolley. The open side for the camera is -Y.
- Bed (the room's own hospital bed, x -1.99..-0.86, y -0.06..2.05): `bed_pillow` (-1.45, 1.62, 0.685),
  `bed_hip` (-1.43, 0.67, 0.554), `bed_axis` head/foot points on the mattress top.
- `bedside_table_top` (-2.26, 1.84, 0.50): the nightstand by the window, beside its lamp. `photo_frame` stands there,
  facing the bed and the room; `photo_plane` is the empty picture (material `hs_photo`, Image Texture node `photo`:
  set `.image` and link it to Base Color).
- `monitor`: patient monitor on a rolling stand at (-0.08, 1.33, 0), screen with one green heartbeat line, no text.
- `reporter_spots`: foot of the bed (-1.43, -0.61), foot corner (-0.38, -0.31), bed side (-0.28, 0.56); each has
  at least 0.3 m clear floor round it.
- `door` (3.83, -1.30, 0) doorway centre.
- Lights in build(): two ceiling-panel area lights + a window portal. look(): Nishita sky, sun through the window,
  AgX Medium High Contrast, exposure +0.3.

## Changes to the model
- The second bed removed (private room, room for reporters). Window blinds removed. Lit sign panels made plain
  (no text). Glass = clear thin glass.
- Used the room's own bed (better quality than assets/props/hospital_bed, which also has a missing blanket texture).

## Credits
- "Kidman Room" (https://skfb.ly/oRNPN) by Veterock is licensed under Creative Commons Attribution (http://creativecommons.org/licenses/by/4.0/). Modified: second bed and window blinds removed, sign panels blanked, clear glass.
- "Pine Forest" (https://skfb.ly/6Rpur) by fangzhangmnm is licensed under Creative Commons Attribution (http://creativecommons.org/licenses/by/4.0/).
- Built in code: patient monitor on a stand, photo frame, lawn, lights.
