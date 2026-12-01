# PSX face tools

- `psx_load.py` - loads any PSX character into a clean scene (unpacks .rar, relinks textures, nearest-pixel sampling).
- `face_edit.py` - edits the face texture in SCREEN space on a front view and writes the result back to the texels (works for mirrored and split-up UVs).
- `face_landmarks.json` - eye / brow / mouth positions per character (512x512 front view).
- `make_faces.py` - builds `<char>/faces/face_*.png` and `<char>/faces/expressions.png`. Run with the bpy venv: `python make_faces.py psx_male_02`.
- `psx_faces.py` - in videos: `install()`, `key_face()`, `add_blinks()`.
