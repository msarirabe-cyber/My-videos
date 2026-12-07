# Face images sent to Gemini (owner makes the emotions in Gemini, Code fits them back)

The owner gives each image to Gemini with a "keep exact style, only change eyes/brows/mouth" prompt and uploads the results.
Code fits each result back into the ORIGINAL texture:

| Image | Texture | Source crop (x, y, w, h) in texture px | How it was made | To fit back |
|---|---|---|---|---|
| face1_walk_cycle_man.png (640x560) | psx_walk_cycle_man/textures/Vitalik_edit_2.png (2048) | 300, 60, 640, 560 | plain crop | resize result to 640x560, paste at 300,60 |
| face2_high_school.png (880x800) | psx_high_school/textures/HS_CHARA_TEXTURE.jpg (512) | 146, 300, 110, 200 | crop + its mirror added on the RIGHT, then x4 nearest-neighbor | resize result to 220x200 (nearest), take the LEFT half (110x200), paste at 146,300 |
| face3_male_02.png (720x600) | psx_male_02/textures/Male_Jacket.png (512) | 0, 20, 90, 150 | its mirror added on the LEFT of the crop, then x4 nearest-neighbor | resize result to 180x150 (nearest), take the RIGHT half (90x150), paste at 0,20 |

Before pasting: match colours to the original (histogram match on the skin), keep the pixel look (no smoothing), and check eyes/mouth land in the same place (overlay with the original at 50%). Then make the expression sheet (FACE_TASK.md step 5) and send it to the owner.
psx_man, psx_soviet_schoolgirl and psx_rigged_low_poly: faces are too small/split for Gemini - Code paints those by hand per FACE_TASK.md.

## roommate_male_02_head.png (2026-12-01)
Render of psx_male_02's head (left: 3/4 view, right: front) for the owner to make an expression sheet in Gemini, like approved_faces/. When the sheet comes back, fit it with ../tools/ (same as the approved sheets) into psx_male_02/textures/Male_Jacket.png.
