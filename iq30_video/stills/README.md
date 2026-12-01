# iq30_video scene 2 - stills checkpoint (2026-12-01)
Each image: left = raw set, right = same frame with the PS1 look pass (textures shrunk nearest-neighbour to 128 px, decimate 0.5, vertex snapping, 480x270 internal render -> nearest upscale, 15-bit colour + ordered dither).
Rendered with EEVEE (Cycles mis-reads this apartment's USDZ textures).

| Character | Model file |
|---|---|
| You | assets/characters/psx/psx_walk_cycle_man/source/Player walk.fbx + faces/ (approved bearded-man sheet) |
| Roommate | assets/characters/psx/psx_male_02/source/Walking.fbx + faces/ (owner sheet 2026-12-01) |

Sets: bedroom = assets/buildings/modern_apartment_interior (living area turned into a bedroom corner: sofa/table/blinds removed, Poly Haven bed + nightstand added, plus a built electric alarm clock shaped like a phone (owner 2026-12-01)); bathroom = assets/buildings/bathroom_interior (toilet lid opened); street = assets/buildings/old_apartment_building.
Built props: electric alarm clock (15 x 7.5 x 1.6 cm, red 7-segment "07:00"), toothbrush (19 cm), cup (10 cm), empty tray, toilet water, brown blob (~12 cm, faceted).
Scripts: iq30_video/scripts/ (build.py, ps1.py, still_*.py).
