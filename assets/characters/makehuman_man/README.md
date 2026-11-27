# MakeHuman man (TEST character)

Adult man, about 30, normal build, made with **MPFB 2.0.18** (MakeHuman for Blender,
github.com/makehumancommunity/mpfb2, commit of 2026-11-26). The owner allowed MakeHuman for this
character (exception to "never build people in code", MakeHuman characters only).

- `makehuman_man.blend` - the character: body + `MH_Man.rig` + eyes, brows, lashes, teeth, tongue, hair
  `short02`, outfit `male_casualsuit06` (tee + jeans), sneakers `shoes06`. Materials from `scripts/look.py`.
  Textures are relative (`//textures/`). No lights/world in the file: call `look.stage()`.
- Rig: MPFB **"default"** rig (163 bones) incl. the face bones (jaw, orbicularis = eyelids, oculi = brows,
  oris/risorius/levator = lips). Body bones renamed to Mixamo names (Hips, Spine, LeftArm ...) so
  `mocap/mocap.py` maps them; face bones keep MakeHuman names.
- Face: two layers - MakeHuman face pose units on the face bones (`face/face-poseunits.bvh`, baked to
  `face/face_units.json`) + 52 ARKit face shape keys (faceunits01 pack). Use `scripts/face.py`:
  `face.set_expression(rig, "shocked")` / `face.key_expression(rig, "laughing", frame)`.
  Ready: neutral, shocked, laughing, sad.
- Mocap: CMU walk + idle retarget cleanly (mocap.check: no floor, self-intersection or joint flags).
  `mocap.py` got aliases so MakeHuman twist bones (upperleg02 etc.) count as their limb.

## Rebuild
1. `pip install bpy==4.2.0` (py3.11 venv). Copy `mpfb2/src/mpfb` to `~/.config/blender/4.2/extensions/user_default/mpfb`.
2. Unzip the CC0 packs (`makehuman_system_assets_cc0.zip`, `shirts01_cc0.zip`, `functional/faceunits01.zip`
   from files.makehumancommunity.org) into `~/.config/blender/4.2/extensions/.user/user_default/mpfb/data`
   (faceunits -> `data/targets/faceunits`).
3. `python scripts/build_man.py out.blend`, then `scripts/stills.py` / `scripts/mocap_clip.py`.

## Licences
| Part | Source | Licence |
|---|---|---|
| Character (base mesh, targets, rig, weights) | MPFB2 / MakeHuman | CC0 |
| Skin `young_caucasian_male`, eyes `high-poly` + `brown`, eyebrow001, eyelashes01, teeth_base, tongue01, hair short02, clothes male_casualsuit06, shoes06 | makehuman_system_assets pack | CC0 |
| ARKit face units | faceunits01 pack (Mika Suominen) | CC0 |
| Face pose units (`face-poseunits.bvh/json`) | MakeHuman 1.x data | CC0 |
| denim_fabric_03, cotton_jersey, leather_white (used as skin micro-detail), studio_small_09 HDRI | Poly Haven | CC0 |

Modified: tee recoloured to solid forest green (MakeHuman logo removed), denim weave overlaid on the jeans,
skin rebuilt as subsurface skin shader with roughness variation, glossy eye/cornea material, hair tinted dark brown.
Poly Haven has no skin textures, so the skin uses the MakeHuman CC0 skin plus Poly Haven leather_white as fine pore detail.
