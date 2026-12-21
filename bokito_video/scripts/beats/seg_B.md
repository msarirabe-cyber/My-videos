# Segment B - 14.3-31.2 s (beats 3-4): the album, then the road

Script: `bokito_video/scripts/beats/seg_B.py` (Blender as a module, `/root/bvenv/bin/python seg_B.py -- <mode>`)
- `stills [names|album|road] [hq]` - key-moment stills -> `stills/segB_<t>s_<what>.png` + `wip/segB_<t>s_<what>.jpg`.
  Low quality by default (960x540, 16 spp: Solo, Dec 20 - stills and scans low, high only for the final).
- `frames <f0> <f1> [outdir]` - final frames, default `frames/B/NNNNN.png`, skip-existing. B = 427-940 (BEATS).
- `scan` - camera never inside / too close to a mesh (album and road), hearts never at the lens, Yvonne checks.
Album photos: `segB_album_photos.py -- all [w h spp]` -> `album_photos/photo_1..6.png` + `print_1..6.png`.

## Two parts, one dissolve inside B
- album 427-777: set `album` (table top at z 0.75). Opens by itself 14.7-15.55; leaf 1 turns 16.45-17.25; leaf 2 turns
  19.95-20.8; hearts rise off photo 6 from 23.9; the camera dives into photo 6 until it fills the frame at 25.85.
- road 772-940: set `road_truck`. Truck + car drive at 22 m/s (80 km/h); camera keys are in the car's moving frame.
- `frames` cross-dissolves album -> road over 772-777 itself (photo 6 filling the frame -> top-down over the crate).
- The first/last camera moves already run 3+ frames past 430 / 937 for the A/B and B/C dissolves.

## Camera (focus per word, never the same move twice in a row)
14.2-15.0 creep down over the closed album | 15.0-16.1 push in on photo 1 ("photos") | 16.4-17.4 rise to the whole
spread as leaf 1 turns ("videos") | 18.1-19.45 drift down onto photo 3 ("tiny baby") | 19.9-20.45 up and over while
leaf 2 turns | 20.45-21.3 down onto photo 6 ("huge silverback") | 22.3-23.55 pull back to photos 5 + 6 ("the gorilla
grew") | 23.55-24.55 slide + tilt with the hearts ("her love") | 24.55-25.85 dive into photo 6 |
road: 25.7 top-down over the crate (matches the photo) | crane up to the whole truck ("moved" 27.2) | tilt down the road
ahead ("Rotterdam" 28.5) | swing round between truck and car to look back at her ("Yvonne followed" 29.9) | push in through
the windshield to her face (31.2), still creeping to 31.35.

## Album photos (Solo, Dec 20: "different scenes, fill up much more of the page")
Prints are now 26.5 x 17.7 cm on the 30 x 23.5 cm pages (88% of the width; `PHOTO_W` in seg_B.py), photo corners kept.
1 baby (scale 0.42) squatting in the Berlin straw nest | 2 small one (0.52) by the log climbing frame | 3 young one (0.64)
sitting behind the Berlin viewing glass, seen from the corridor | 4 juvenile (0.78) on the Rotterdam island lawn |
5 big young male (0.92) squatting by a boulder | 6 full silverback (1.10) standing on the island. Subscribe button grows
in each. Old photos (all one spot) kept in `album_photos/v1_same_spot/`.

## Yvonne driving (how it was made)
- The repo `drive` clip is a STANDING mime (hips at standing height) - unusable seated. Body = the seated start of the
  real clip `get_up_from_chair` (0.1-0.9 s slowed to 0.25x, then held), leaned 14 deg toward the wheel.
- The set's steering-wheel centre was off (it used only the upper rim pieces: centre 9 cm too high/forward, r 0.184).
  `fit_wheel()` refits the rim from all rim pieces: centre (-0.411, 0.567, 0.84) car-local, r 0.226.
- The 1970s bench is far from the wheel and the roof is low for her 1.68 m: `adjust_bench()` slides the front bench
  14 cm forward and 13 cm down (bench seats adjust; its underside stays 6 cm above the floor pan).
- Hands: wrists by arm IK so the palm sits on the rim at 10 and 2 (small +-3 deg steering), hands turned so the palm
  faces the rim, fingers curled round it. Feet by leg IK onto the footwell floor.
- `driver_report()`: head/hair to roof clearance (5.6 cm) and how deep any point sinks below a car surface (seat/floor);
  the fit loop raises hips/feet until nothing sinks in.
- Face: Solo's neutral capture with blinks (clip 163040) from 29.2 s. scipy is not in the venv, so seg_B gives
  apply_face a numpy gaussian filter instead (nothing installed).

## Changed outside this segment
Nothing in the repo sets is edited; the bench move and wheel refit happen in seg_B at build time only.

## Stills (low quality 960x540 16 spp, in wip/ as segB_<t>s_<what>.jpg; road 25.75-29.95 are 1920x1080 64 spp from before Solo's low-quality rule)
14.50 closed_album | 15.20 album_opening | 15.90 photos_baby | 16.85 page_turning | 17.40 videos_spread2 | 19.60 tiny_baby |
20.30 page2_turning | 21.50 huge_silverback | 23.40 gorilla_grew | 24.45 her_love_hearts | 25.85 photo_fills_frame |
25.75 road_topdown_crate | 27.30 truck_moved | 28.60 road_ahead_rotterdam | 29.95 yvonne_followed | 31.20 windshield_face.
Album photos: wip/segB_album_photo_1..6.jpg.
Render time: low-quality still ~10 s (album) / ~35 s (road), plus scene build ~1.5 min (album) / ~5 min (road, includes
the driver fit). Album photos ~5 min each at 1200x800 24 spp.

## Scan (low)
album camera nearest mesh 0.165 m OK; nearest heart 0.087 m OK; road camera nearest vehicle mesh 0.454 m OK;
Yvonne: self 0, floor 0, joints 0, foot slide 0. mocap.check flags "Object_1 (car chrome) <- shin 59" on every frame,
but a direct check of every shin vertex against that chrome mesh finds nothing within 8 cm: most likely the check
measuring her against the car after it has driven 70 m (she is parented to it). Look at it in the frame check.

## NOT right yet (plainly)
- The baby / small gorillas in photos 1-3 are the adult model scaled down (no baby gorilla model in the repo).
- "Videos" (17.2) shows the next spread of photos; no video frame is shown.
- Hearts at "her love": 4 hearts, but at 24.45 only 1-2 read clearly; could be fuller.
- Yvonne's elbows sit out wide on the wheel (the IK keeps the clip's elbow direction); hands are on the rim with curled
  fingers but the grip is a hook over the top of the rim, not a full wrap.
- The car is the repo's 1970s US sedan (2005 Netherlands story); the bench is slid 14 cm forward / 13 cm down at build.
- No face motion other than blinks from 29.2 s (calm driving).
