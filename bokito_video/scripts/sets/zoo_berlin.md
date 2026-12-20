# zoo_berlin - Berlin Zoo gorilla house, 1996 (indoor)

`build(origin=(x, y, z)) -> dict` builds everything into the collection `zoo_berlin` under the empty `zoo_berlin_root`
at `origin`. `look(scene)` sets the world sky + sun (daylight through the skylights) and AgX Medium High Contrast.
Shared helpers are in `zoo_kit.py` (glass, logs, straw, water, stone, Capture).

## What is where (local metres, Z up, visitors on -Y)
- Enclosure x -5.5..5.5, y 0.2..8.5, floor z = 0: concrete slab covered with straw (instanced stalks, 4 layers resting
  on each other), thinner straw at the walls. Ceiling z = 5.5 with two skylights (x -3.4..-0.9 and 0.9..3.4, y 3..6).
- Walls: glazed 20 cm tiles (grimy toward the floor) up to 2.4 m, warm plaster above. Closed steel keeper hatch in the
  back wall (x 3.0..4.2).
- Glass front: concrete kerb z 0..0.45, three 6 cm laminated panes between dark steel mullions (x = -5.3, -1.75, 1.75,
  5.3), glass z 0.45..2.75, front face y = -0.03. Centre pane is `glass`.
- Visitors' corridor y -3.2..-0.15, x -8..8: dark slate floor z = 0, ceiling 2.9 m, three dim warm downlights, dark
  green-grey back wall with a wooden handrail (0.9 m) on steel brackets.
- Log climbing frame (4 posts, beams at 1.9/2.3/3.6/3.9 m, one diagonal climbing log, two thick hanging ropes) at
  x -4.6..-1.7, y 4.6..7.8. Plank sleeping shelf on the right wall (y 4.2..7.4, z 1.6).
- Nest: shallow straw ring (rim 16 cm high at r 0.95) at (0, 2.5); kept clear, with a clear view to it from the glass.

## Anchors (world space)
- `nest` (0, 2.5, 0.05) - where the mother sits with the baby (straw hollow)
- `glass_center` (0, 0.0, 1.6), `glass` (centre pane object), `glass_panes` (all three)
- `visitor_spot` (0, -0.43, 0) - 0.4 m in front of the glass, on the corridor floor
- also `straw_bed`, `corridor_floor`, `floor_objects` (meshes a character may touch), `frame_logs`, `lights`

## Assets / credits
- Everything is built in code (room shell, glass, logs, straw, ropes, hatch); no downloaded models.
- Reused code: `gorilla_burp_short/scripts/bz_set.py` (concrete, steel, paint materials, bevelled boxes, tubes).
- No third-party textures are used in this set (all procedural), so no credit line is needed.
