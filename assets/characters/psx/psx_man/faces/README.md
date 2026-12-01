# psx_man - face expressions (PS1 texture swap)

How it works: every expression is a copy of the character's own texture where ONLY the eye, brow and mouth pixels were moved/repainted (made with `../tools/make_faces.py`, landmarks in `../tools/face_landmarks.json`). Same size, nearest-pixel sampling, the rest of the texture is unchanged.

Faces: 0 neutral, 1 blink, 2 smile, 3 grin, 4 scared, 5 scream, 6 shocked, 7 sad, 8 angry, 9 closed (relaxed).

Use in Blender:
```python
import sys; sys.path.insert(0, 'assets/characters/psx/tools')
import psx_faces
psx_faces.install(meshes, 'psx_man')        # integer property "face" on each mesh
psx_faces.key_face(meshes, 120, 'shocked')       # constant (instant) swap at frame 120
psx_faces.add_blinks(meshes, 1, 300, fps=30)     # 4-frame blinks every 2-6 s while neutral
```
Sheet: `expressions.png`. **Status: waiting for the owner's OK - do not use any expression in a video yet.**

## Notes per expression
- His face is very low-res (each eye is only a few dark texels inside a shadow), so small changes barely show.
- **blink, closed, smile: NOT readable - do not use** (eyes/mouth look the same as neutral).
- angry: the bright forehead patch gets pulled down between the brows - looks odd; **do not use**.
- Usable after OK: grin, scared, scream, shocked, sad.
