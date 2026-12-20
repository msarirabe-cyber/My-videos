# album (set) + album photos

`album.py` - `build(origin) -> dict`, `look(scene)`, `open_cover(f0, f1)`, `flip_page(i, f0, f1)`, `make_prints()`.
Test: `test_album.py` (stills), `check_album.py` (no-overlap scan, every 2nd frame of open + 2 flips: 0 overlapping pairs).
Photos: `album_photos.py` renders `/mnt/project-files/bokito_video/album_photos/photo_1..6.png` (1500x1000);
`make_prints()` turns them into `print_1..6.png` (thin white border) that the album uses.

## What is where (origin = table top)
- Table: 1.6 x 1.0 m oak top, its top surface at origin z. The album lies on it (0.2 mm gap), spine along Y,
  closed album on the +X side of the spine (x 0 .. 0.308, y -0.1225 .. 0.1225), 19 mm thick.
- Camera side = -Y. Open album spans x -0.33 .. 0.31 (two pages 30 x 23.5 cm with a ~2 cm gutter).
- Cover: deep green book cloth, brown cloth spine strip + half-round brown cloth spine. No text, no logo.
- Pages: cream thick card, prints held by dark brown photo corners.
- Lamp: warm area light above-left (`album_lamp`) + cool soft fill (`album_fill`). `look()` = dim warm world, AgX MHC.

## Anchors / returned keys
- `album_center` - centre of the OPEN album, on the pages; `album_center_closed` - top of the closed cover.
- `cover` - the cover's turning empty (Y rotation 0 -> -180 deg); `cover_mesh` - the cover board.
- `leaves` - turning empties of leaf 1, 2, 3 (leaf 3 never turns).
- `page_photo_planes` - 6 planes in photo order (material `album_photo_<n>_mat`, Image Texture node named `photo`).
- `table`, `lamp`, `spine`, `hinge`, and the functions `open_cover`, `flip_page`.

## Spreads (2 photos each)
1. cover inside (photo 1, baby) | leaf 1 front (photo 2)
2. leaf 1 back (photo 3) | leaf 2 front (photo 4)
3. leaf 2 back (photo 5) | leaf 3 front (photo 6, huge silverback)

## Timing used in the test
`open_cover(1, 40)` (a small 2 deg lift first, then the turn), `flip_page(1, 55, 95)`, `flip_page(2, 110, 150)`.
Any lengths work; the bend rises fast and relaxes before the page lands flat (RESEARCH.md "page flip").

## How nothing goes through anything
All boards/leaves turn about one hinge line at half the album height, so the left stack lands as the mirror of the
right stack (cover's outer face lands on the table). 1.1 mm between leaves holds photo + corners on both faces.
The spine turns half as far as the cover (driver), so open it lies under the gutter. Every part of a leaf gets the
same Simple Deform extent (2 loose verts), so photos and corners bend exactly with their page.

## Credits
- Table wood texture: "Bathroom Interior" (https://skfb.ly/6tLK9) by Oguz Kaya, CC BY 4.0
  (assets/buildings/bathroom_interior, texture R4371-Mountain-Oak). Modified: lightened, warmed, retiled.
- Photos (album_photos.py): set = gorilla_burp_short enclosure (bz_set.py: Poly Haven CC0 rocks/plants, "Jungle Trees"
  https://skfb.ly/6UWEB by rhcreations CC BY 4.0); gorilla = "Gorilla" by Player 1 The SFM Animator (CC BY 4.0),
  assets/characters/gorilla. Subscribe button built in code (Inter ExtraBold font, SIL OFL; no YouTube logo).
- Everything else (album, cover cloth, cards, corners, spine) built in code.

## Not fixed / to know
- The gorilla is the same model in the same standing pose in all 6 photos; the "baby" is the silverback scaled to 0.35,
  so it looks like a small adult, not a baby. A rigged baby gorilla (Sketchfab search: "baby gorilla rigged", CC BY)
  would make photos 1-2 right.
- Render: ~45-50 s per 1920x1080 still at 32 samples (4 CPU cores); photos ~4-5 min each at 1500x1000, 48 samples.
