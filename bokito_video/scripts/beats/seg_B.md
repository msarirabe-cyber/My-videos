# Segment B - frames 442-942 (14.7-31.4 s): Zack D takes B1-B6

Script: `bokito_video/scripts/beats/seg_B.py` (Blender as a module, `/root/bvenv/bin/python seg_B.py -- <mode>`)
- `stills [names|album|road] [hq]` - one still per take -> `stills/segB_<t>s_<what>.png` + `wip/segB_<t>s_<what>.jpg`.
  Low quality by default (960x540, 16 spp: Solo - stills and scans low, high only for the final).
  Quick checks: `SEGB_DRAFT=<dir> SEGB_TIMES=album:22.5,23.0 ... -- stills album` (640x360, 8 spp, any times).
- `frames <f0> <f1> [outdir]` - final frames, default `frames/B/NNNNN.png`, skip-existing. Not run yet (waiting for OK).
- `scan` - camera vs meshes, hearts vs lens, Yvonne on the sofa and in the car, `bk_motion_scan` over both parts.
Album photos + TV video: `segB_album_photos.py -- all [w h spp]` (photos + prints) and `-- tv` (48-frame home video).

## Takes (TAKES.md, one camera move per take, the camera jumps at each cut; transitions are added in bk_post)
| take | frames | camera |
|---|---|---|
| B1 photos | 442-504 | top-down creep over the album on her coffee table: it opens by itself, baby photo |
| B2 then videos | 505-546 | just behind her right shoulder at an old CRT TV playing a moving home video of baby Bokito, slow push |
| B3 tiny baby -> huge silverback | 547-672 | top-down glide over the pages: two pages turn, photos grow to the silverback |
| B4 her love | 673-759 | crane on her left: low at the silverback print, rising with the hearts, ends on her smile (3/4 front) |
| B5 moved | 760-885 | behind the truck, a little above, looking down slightly; slow push toward the crate (round 6) |
| B6 Yvonne followed | 886-942 | push in through her windshield, Yvonne driving behind the truck, ends at 942 |

## Home (B1-B4)
- 'Living Room' by Carlos Miguel Vieira Maciel (CC BY 4.0), turned 180 deg about the coffee table (sofa -Y, TV +Y).
  Hidden: the modern flat TV and its box, posters/wall art, the console and speaker on the stand.
- 'Retro TV' by Alana G (CC BY 4.0) on the stand, brand text removed. Its screen plays `seg_b/tv_video/0001-0048.png`
  (baby Bokito in the Berlin enclosure, rendered with the gorilla light rig) from frame 503.
- Album prints are satin (roughness 0.55, no coat) in seg_B: the set's glossy coat washed them out from above.
- Yvonne sits on the sofa: seated start of `get_up_from_chair`, leaning to the album, feet on the rug, hands on thighs;
  head turns up to the TV 16.75-18.3. The cushion compresses ~4 cm under her thighs (kept: a real cushion does).
- Hearts (B4): 5 hearts from the silverback print toward her face, 22.5-25.1, shrinking away ~20 cm before her face.

## Road (B5-B6): unchanged from v1 except the camera keys
Bench moved 14 cm forward / 13 cm down, steering wheel rim refit, hands at 10 and 2, head 5.6 cm under the roof
(see the v1 notes in git history for how). Truck and car at 22 m/s.

## Album photos (Solo: different scenes, filling most of the page) - re-shot Dec 21 with the gorilla light rig
1 baby squatting in the Berlin straw | 2 small one by the climbing frame | 3 young one behind the Berlin glass |
4 juvenile on the Rotterdam lawn | 5 big young male by a boulder | 6 silverback standing. Subscribe button in each.

## Credits to add
'Living Room' - Carlos Miguel Vieira Maciel, CC BY 4.0. 'Retro TV' - Alana G, CC BY 4.0.

## Scan (low, Dec 21)
- Motion scan (bk_motion_scan, every frame): B1-B4 0 problems, B5-B6 0 problems.
- Camera: nearest mesh in the home 14 cm, nearest heart 37 cm; road camera nearest vehicle 42 cm.
- Yvonne on the sofa: floor 0, joints 0, foot slide 0. Flags: right forearm vs torso capsule 3.8 cm (tolerance 3.5)
  on 442-497 only, where B1 shows just the album top-down; thigh 6 cm "into" the seat cushion (cushion compression).
- Yvonne in the car: self 0, floor 0, joints 0. "Object_1 <- hips 72 cm" is the nearest-normal test misreading the car
  body (72 cm inside a car is impossible); the ray test finds nothing sinking, head 5.6 cm under the roof.

## Round 6 (Solo, Dec 21 morning)
- Album cover: "I LOVE BOKITO" in gold with hearts, drawn by `cover_title()` into `seg_b/cover_title.png` and mixed into
  the cover cloth on its top face (UV), so it bends and turns with the cover.
- B5: camera behind the truck (7.5 -> 5.5 m behind the trailer's rear, ~2 m above the crate), looking down slightly.
- B6: `car_face_fill`, a soft 14 W area light inside the car 50 cm in front of her face (parented to the car, invisible
  to the camera and in reflections).
