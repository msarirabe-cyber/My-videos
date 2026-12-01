# Checkpoint 1 stills - skyscraper_short

Rendered with skyscraper_short/scripts/stills.py and char_stills.py (Cycles, 540x960).

| What | Built from |
|---|---|
| The man | `assets/characters/teen_boy/source/protagonist.fbx` (+ textures), aged up: 1.78 m, head 0.92x, chest 1.07x wide, plain slate-blue tee (print removed), dark jeans, his own sneakers. Face = the model's ARKit shape keys (scripts/cast.py FACES, one per PLAN timeline beat). |
| His skyscraper | `assets/buildings/skyscraper/Skyscraper.obj` + its Wall1/Wall2/Sidewalk textures, scaled so the parapet he hangs from is 305 m (1,000 ft). |
| City / skyline / streets | `assets/buildings/nyc_manhattan/scene.gltf` (truekit, CC BY 4.0) at ~175 m per model unit; his tower replaces the block north of Battery Park next to the old Custom House. |
| Sky | Poly Haven `kloofendal_48d_partly_cloudy_puresky` (CC0) |
| SUBSCRIBE button, plinth | built in code (scripts/props.py `button`), font Inter Bold (OFL, skyscraper_short/fonts) |
| Premiere backdrop + carpet | built in code (props.py `backdrop`) |
| Phone + tripod | built in code (props.py `phone_tripod`) |
| Plaza where the old block was | built in code with the skyscraper's Sidewalk texture |

Mocap added for this video (clips.csv): `hang_pullup` (CMU 01_12, real hang + pull-up), `flex_pose` (CMU 79_94).
