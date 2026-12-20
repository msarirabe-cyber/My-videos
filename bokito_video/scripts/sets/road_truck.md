# Set: road_truck (Bokito video, 2005 transport)

`build(origin)` -> dict, `look(scene)`. Test: `/root/bvenv/bin/python test_road_truck.py` (stills to wip/).

## What is where (origin = 0)
- Straight 2-lane road along Y (y -1200..1200), asphalt top z = 0, lanes 3.5 m, white edge lines and a dashed centre
  line, gravel edge, mown verges sloping down to a water ditch each side (water at x +-9..11, z -0.78), flat pasture
  beyond (z -0.35) with field ditches and pine woods 100-650 m away. White delineator posts every 50 m. Grass blades
  only within |y| < 200 and |x| < 58.
- Traffic drives toward +Y in the right lane (x = +1.75). `road_axis` = start/end on that lane centre.
- `truck` root at (1.75, 30, 0): tractor (front at +Y) + flatbed trailer (12 m, deck top z 1.626) + crate centred
  5.6 m in front of the trailer's rear end. `car` root 9 m behind the trailer's rear, same lane, centred in it
  (car body spans x 0.65..2.85; the edge line is at x 3.5).
- Wheels: pivot empties (`truck_wheels`, `trailer_wheels`, `car_wheels`) at each wheel centre, axes = the root's.
  Rolling forward = negative rotation about local X. Radii: truck/trailer 0.525 m, car 0.33 m.
- Car interior: bench seats, dashboard, steering wheel. `driver_seat` (cushion point where the pelvis rests, left side
  x = -0.40 in the car) and `steering_wheel` (centre, radius 0.184 m, normal toward the driver) are empties parented
  to the car root. Seat cushion to headliner straight above it: 0.83 m (tight for a 1.70 m woman: keep her slightly
  reclined / head under the roof - check with the cast). Windshield = clear thin glass, camera can look through it.

## Not real-model parts (built in code)
- The flatbed trailer frame, deck, landing legs, axles, lamps (the repo's "Semi Truck Baked" is a tractor only; no
  trailer model exists in the repo). Its wheels are copies of the tractor's real dual wheels.
  Real model to upload if wanted: Sketchfab "flatbed semi trailer" / "flatbed trailer low poly" (CC BY).
- The wooden animal crate, ratchet straps, road, verges, ditches, fields, posts.

## Known limits
- Car is a 1960s-70s American sedan (the only civilian car in the repo); the story is the Netherlands 2005.
  Better: a plain 2000s European car. Sketchfab search: "Opel Astra G", "VW Golf 4", "Volkswagen Passat B5",
  "Peugeot 307", "european hatchback 2000s" (CC BY only, check no logos). A drop-in swap needs: separate wheels,
  an interior with a steering wheel and seat, real glass.
- Truck is an American-style cab-over; fine for a 2005 Dutch road visually (cab-overs are the European norm).

## Credits
- "Semi Truck Baked" (https://skfb.ly/oPnQ6) by 3DE_Study is licensed under Creative Commons Attribution (http://creativecommons.org/licenses/by/4.0/). Modified: scaled, wheels re-pivoted, copies of its rear wheels used on the trailer.
- "Generic 70s Police Cruiser (+ Civillian Sedan)" (https://skfb.ly/oPXZM) by TapeREC is licensed under Creative Commons Attribution (http://creativecommons.org/licenses/by/4.0/). Modified: light bar, roof speakers, antenna and spotlight removed, police livery replaced by plain silver paint, clear glass, wheels split.
- "Pine Forest" (https://skfb.ly/6Rpur) by fangzhangmnm is licensed under Creative Commons Attribution (http://creativecommons.org/licenses/by/4.0/).
