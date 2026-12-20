# zoo_rotterdam - Rotterdam Zoo (Blijdorp) outdoor gorilla island, 2005-2007

`build(origin=(x, y, z), dense_grass=True) -> dict` builds everything into the collection `zoo_rotterdam` under the
empty `zoo_rotterdam_root` at `origin`. `look(scene)` sets a Nishita sky + sun (strength 4, elevation 55 deg, from the
visitors' left and a little behind) and AgX Medium High Contrast. Shared helpers are in `zoo_kit.py`.

## What is where (local metres, Z up, visitors on -Y)
- Path y -14.0..-10.4, z = 0, Dutch red-brown clinker pavers; granite edging, lawn, a planted hedge (y -17..-18.6),
  three park lamps (y -14.6, x -17 / -4.5 / 13.5), two wooden benches facing the island (x -9.5 and 8.5, y -14.75),
  trees from y -27 back.
- Moat wall y -10.4..-10.0: concrete from the moat bottom to a waist-high parapet (coping top z 1.05) with a steel
  lean-rail (1.22 m). Window section x -3.5..3.5 rises to 3.2 m.
- Window: laminated glass 4.0 x 2.2 m, 5 cm (bevelled, faint green edges, faint reflections, a few faint hand prints),
  bottom z 0.3, front face y = -10.225, in a dark steel frame with glazing beads.
- Moat: water 4 m wide (y -10.0..-6.0) on both sides of the window (|x| 3.5..26), surface z = -0.45, bottom -1.6,
  murky green with gentle ripples; island bank = low rough stone edge with a wet/algae line. Narrow point at x = 10
  (~2.4 m wide). Concrete end walls close the moat at x = +-3.5 (the window spur) and +-26.
- Window spur: at the glass the moat is interrupted - grass (with a worn earth patch) runs right up to the glass, so a
  gorilla can sit there.
- Island: grass, worn trails (glass -> island, glass -> narrow point), boulders and mossy rocks, shrubs and ferns, a
  tree line rising toward the back, far meadow and woods so no horizon gap shows. The run from the glass to the narrow
  point and the take-off area are kept clear.

## Anchors (world space)
- `glass_center` (0, -10.2, 1.4), `glass` (object), `visitor_spot` (0, -10.575, 0)
- `gorilla_spot` (0, -9.175, ~0.03) - 1 m behind the glass on the spur
- `moat_jump_from` (10, ~-7.25, ~0.15) - island edge at the narrow point
- `moat_jump_to` (10, -10.2, 1.05) - top of the parapet coping opposite (where he climbs over)
- extras: `moat_splash` (10, ~-8.8, -0.45) water surface mid-moat, `parapet_top`, `path_land` (10, -11.0, 0)
- `path_walk_from` (-1.5, -12.2, 0) -> `path_walk_to` (-13.5, -12.2, 0) - 12 m of clear path
- `water` (object, for the splash), `island_ground`, `walk_surfaces`, `rocks`, `trees`, `benches`, `lamps`

## Assets / credits
- "Jungle Trees" (https://skfb.ly/6UWEB) by rhcreations is licensed under Creative Commons Attribution
  (http://creativecommons.org/licenses/by/4.0/). Modified: instanced, scaled, alpha-clip leaves. (assets/nature/jungle_trees)
- Poly Haven (CC0): boulder_01, rock_moss_set_01, shrub_02, fern_02, calathea_orbifolia_01, pachira_aquatica_01,
  street_lamp_01 (panther_short/set/ph); forest_leaves_02 textures (seagull_short/set). Boulder_01 textures also give
  the moat bank stone.
- Built in code: ground, grass, water, moat bank, walls, glass, frame, rail, path pavers, benches.
- Reused code: `gorilla_burp_short/scripts/bz_set.py` (grass, concrete, steel, Poly Haven and tree loaders).
