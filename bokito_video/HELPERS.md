# Bokito video - helper jobs (set building)

You are a helper on Solo's Bokito video (Slimey Films, true story: Bokito the Rotterdam gorilla, 2007).
The main thread (the coordinator tells you which session that is) builds the characters, animation and the one
continuous camera. You build ONE set as a Python module that the main scene imports. Do only your job below.

## Setup (once)
1. Clone the repo and check out the branch:
   `git clone --depth 1 -b claude/bokito-video https://github.com/msarirabe-cyber/my-videos /home/user/My-videos`
   (scripts expect the repo at /home/user/My-videos).
2. Read `/home/user/My-videos/CLAUDE.md` and `/home/user/My-videos/UPDATES.md` and follow them (no boxy stand-ins,
   real models from `assets/` first, props built in code must look real, no readable text except where this brief says,
   no real logos, nothing floats or goes through anything, real-world sizes).
3. Blender as a Python module: `python3.11 -m venv /root/bvenv && /root/bvenv/bin/pip install -q bpy==4.2.0 numpy pillow`.
   End every bpy script with `sys.stdout.flush(); os._exit(0)`.
4. Poly Haven and Sketchfab downloads are blocked here. Use only what is in the repo: `assets/` (see assets/ASSETS.md),
   `panther_short/set/ph/` (Poly Haven CC0: boulder_01, rock_moss_set_01, shrub_02, fern_02, calathea_orbifolia_01,
   pachira_aquatica_01, modular_chainlink_fence, street_lamp_01), `seagull_short/set/mossy_forest.hdr`,
   and the gorilla enclosure code in `gorilla_burp_short/scripts/bz_set.py` (grass, concrete wall, trees, rocks: reuse it).
   If a real model you need is missing, say so in your report with Sketchfab search words (CC BY only); do not build
   people, vehicles, buildings or animals in code.

## The contract (all jobs)
- Write `bokito_video/scripts/sets/<module>.py` with `build(origin=(x, y, z)) -> dict` that creates everything in a new
  collection named after the set, offset by `origin`, and returns the named anchor points listed in your job
  (world-space `mathutils.Vector`s, plus any objects the main scene must animate).
- Units metres, Z up. "Front" of a set = where the camera/visitors are = **-Y** side unless your job says otherwise.
- Look: realistic GTA-style 3D, bright saturated daylight (Nishita sky + sun, strength about 4) for outdoor sets;
  AgX Medium High Contrast. Do NOT set scene-wide things (world, view transform, render settings) inside `build()`:
  put them in a separate `look(scene)` function in the same module.
- Keep it light enough to render: decimate far copies, textures 2K max.
- Test it: write `bokito_video/scripts/sets/test_<module>.py` that builds the set at the origin, adds `look()`,
  and renders 3-4 stills at 1920x1080 (Cycles, 32 samples, denoise) from where the camera will be in the story.
  Save them to `/mnt/project-files/bokito_video/wip/` as `set_<module>_<n>_<what>.png` the moment each one renders
  (Solo watches that folder), and check every still yourself before you call it done.
- Commit only your module, its test script and a short `bokito_video/scripts/sets/<module>.md` (what is where, anchors,
  credits of every asset used) to a new branch `claude/bokito-set-<module>` and push it
  (`git push -u origin claude/bokito-set-<module>`). Never push to claude/bokito-video or main.
- Report back to the coordinator: "done <module>", the branch, the still file names, render seconds per still,
  and anything not fixed, plainly.

## Job 1 - `zoo_berlin` + `zoo_rotterdam` (two modules, one helper)
**zoo_berlin** (1996, Berlin Zoo gorilla house, indoor): a gorilla indoor enclosure with a straw-covered floor, a
climbing frame of thick wooden logs, tiled/concrete back walls, skylight daylight, and a big thick glass front
(visitors' side, -Y) with a visitors' corridor (dark floor, handrail). Anchors: `nest` (straw spot ~2.5 m behind the
glass where the mother sits with the baby), `glass_center`, `visitor_spot` (where a woman stands 0.4 m in front of
the glass), `glass` (the glass object).
**zoo_rotterdam** (2005-2007, Rotterdam Zoo, outdoor gorilla island): a grassy enclosure with rocks, trees and shrubs,
surrounded by a water moat about 4 m wide (dark green water, gentle ripples, a low stone edge), a visitors' path on the
-Y side, and a viewing window: a thick laminated glass panel (about 4 m wide, 2.2 m high, 5 cm thick, slight green edge
tint, faint reflections and a few faint handprints - see /mnt/project-files/bokito_video/RESEARCH.md "glass") set in a
concrete wall between the path and the moat. Some other visitors' benches/railings along the path. Anchors:
`glass_center`, `glass` (object), `visitor_spot` (0.35 m in front of the glass, on the path), `gorilla_spot` (where
Bokito sits behind the glass, 1 m behind it, on the island side - the moat runs elsewhere so he can sit at the glass),
`moat_jump_from`, `moat_jump_to` (a narrow point of the moat where he leaps across to the path), `path_walk_from`,
`path_walk_to` (12 m of path for the couple to walk away along), `water` (the water object, for the splash).
Real staging: the moat is between the island and the path everywhere except at the glass window.

## Job 2 - `road_truck` + `hospital`
**road_truck** (2005, a Dutch motorway): a straight 2-lane road through flat green fields with a few trees, the semi
truck from `assets/vehicles/semi_truck/` carrying a big wooden animal transport crate (built in code: planks, steel
corners, air holes; no text), and right behind it a civilian car from `assets/vehicles/police_cruiser_70s/` (the
civilian sedan, NOT the police car; repaint plain) or `assets/vehicles/lowpoly_cars/`. The car needs a clear
windshield and a driver's seat where a seated woman can be placed (the main thread puts the woman in); interior dark
but not empty (seats, dashboard, steering wheel). Both vehicles must be animatable along the road: return
`truck` and `car` root objects plus `road_axis` (start and end points) and `driver_seat` (hip point on the seat),
`steering_wheel` (centre and radius). Wheels must be separate objects or report that they can't turn.
**hospital** (2007, a hospital room): a clean bright hospital room with `assets/props/hospital_bed/`, a bedside
table, a window with daylight, a chair, a monitor on a stand (screen shows only a simple line, no text). Anchors:
`bed_pillow` (where her head rests), `bed_hip` (her hips lying in bed), `bedside_table_top` (a framed photo of a
gorilla goes there - make the frame prop with an empty picture plane named `photo_plane`), `reporter_spots` (3 standing
spots for reporters by the foot/side of the bed), `door`.

## Job 3 - `album` + effects
**album** (a photo album on a wooden table, then opening by itself and flipping pages): a realistic photo album
(hard cover, cloth spine, thick card pages, photo corners), on a wooden table top with a soft lamp. Page turning as in
RESEARCH.md "page flip" (Simple Deform bend driven by an empty, origin at the spine). Expose `open_cover(frame0, frame1)`
and `flip_page(i, frame0, frame1)` helpers, `page_photo_planes` (list of picture planes, 2 per spread), anchors
`album_center`, `cover`. Photos: render with the repo gorilla (`bokito_video/scripts/bk_cast.py`: `gorilla(scale)`)
6 photos of the same gorilla growing from baby to huge silverback (scale 0.35, 0.45, 0.6, 0.75, 0.9, 1.1) in a zoo
setting, and in each photo a red YouTube-style subscribe button (red rounded rectangle, white "SUBSCRIBE" text - Solo
asked for it; no real YouTube logo) that grows with the gorilla. Save the photo images under
`/mnt/project-files/bokito_video/album_photos/`.
**effects** (`effects.py`): `heart_eyes(eye_objs_or_points, frame_in, frame_out)` - small glossy red hearts that pop
in over each eye (scale 0 -> 110% -> 100% in ~15 frames, RESEARCH.md "pop timing"), sized to the iris, never through
the face; `heart_stream(p_from, p_to, frame0, frame1)` - a few hearts floating between two faces; `dream_bubble` -
a round cloud-edged bubble (grows in over 4-5 frames, holds, pops out in 4) as a 3D plane that faces the camera,
textured with a given image; `water_splash(point, frame)` - a believable splash when a 200 kg gorilla lands in water
(particle droplets + spray sheet, white foam ring), and `white_flash(frame)` (a 3-frame white flash done in post: just
return the frame list). Test stills of each into wip/.
