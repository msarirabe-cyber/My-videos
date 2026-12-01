# APPROVED face expression sheets (owner OK'd, 2026-12-01)

The owner approved these four expression sheets. Use these faces for these characters in every video.

| Sheet | Character (match by hair/face to the psx models) |
|---|---|
| sheet_blond_man.jpg | blond short-hair man |
| sheet_bearded_man.jpg | bearded man with moustache and goatee (psx_walk_cycle_man) |
| sheet_dark_hair_stubble_man.jpg | dark-haired man with stubble, dark jacket |
| sheet_young_man_red_jacket.jpg | young brown-haired man in a red jacket |

- If these sheets were rendered from face textures you (Code) already made, use exactly those textures.
- If they came from outside (Gemini), make the face textures match these looks exactly, fit them into each character's texture (see ../gemini_faces/README.md for the crop positions), and render a new sheet to prove they match.
- Name the expressions exactly as on the sheets: neutral, blink, smile, big grin, scared, scream, shocked, sad, angry, eyes closed.
- The bearded man's sheet has no "scared" face and his "big grin" has scared-looking wide eyes: make a "scared" face in the same style, and give "big grin" normal happy eyes.
- Write in each character folder which psx model each sheet belongs to.

## Fitted (Code, 2026-12-01)
| Sheet | psx model | Textures |
|---|---|---|
| sheet_bearded_man.jpg | psx_walk_cycle_man | psx_walk_cycle_man/faces/ (+ new "scared", "big grin" with normal happy eyes) |
| sheet_dark_hair_stubble_man.jpg | psx_man | psx_man/faces/ |
| sheet_young_man_red_jacket.jpg | psx_high_school | psx_high_school/faces/ |
| sheet_blond_man.jpg | psx_soviet_schoolgirl (Gemini made her look male) | psx_soviet_schoolgirl/faces/ (shocked + sad not usable yet) |
The sheets came from outside (Gemini); the textures were fitted to them by face-landmark projection (tools/fit2.py) and proven with a new render in each faces/expressions.png.
| sheet_roommate_male_02.jpg | psx_male_02 (iq30 roommate, owner 2026-12-01) | psx_male_02/faces/ |
