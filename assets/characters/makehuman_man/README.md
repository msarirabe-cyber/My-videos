# MakeHuman man (Test A, face-rig test 2026-11-27)

Adult man, about 30, normal build, made with **MPFB 2** (MakeHuman for Blender, github.com/makehumancommunity/mpfb2, v2.0.18).
Plain brick-red t-shirt, jeans, sneakers, short brown hair. Height 1.79 m.

`makehuman_man.blend` — character + rig, textures in `textures/` (relative paths).
Rebuild: `scripts/build_man.py` then `scripts/finish_man.py` (needs MPFB installed as a Blender extension and the
asset packs below unzipped into MPFB's user data folder).

## Rig and face
- MPFB **"default" rig** (163 bones) **with its face bones**. Tested (each bone turned 15°, skin movement measured):
  jaw 26 mm, lips (oris / levator / risorius) 2-9 mm, eyelids (orbicularis03/04) 4 mm, brows (oculi01/02) 3-8 mm,
  eyes (eye.L/R) turn the eyeballs, tongue bones move the tongue. All work.
- **ARKit face shape keys** (52, MakeHuman "faceunits01" pack) on the body for the fine shapes: brows, eyelids
  (blink / wide / squint), smile, frown, etc.
- Used together: jaw + eyes by bone (so teeth, tongue and eyeballs follow), everything else by shape keys.
- Eyebrows and eyelashes ride on the face with a Surface Deform modifier (so they follow brow / blink shape keys).
- Mocap: CMU clips via `mocap.py`; bone-name map in `face_rig_test/scripts/mpfb_mocap.py` (call `patch()` first).

## Licences (all CC0 — no credit required; credit given anyway)
| Part | Asset | Author | Licence |
|---|---|---|---|
| Body, rig, face bones | MPFB 2 base mesh, targets, "default" rig | MakeHuman team | CC0 (characters made with MakeHuman/MPFB are CC0) |
| Face shape keys | faceunits01 pack (ARKit face units) | Mika Suominen / MakeHuman community | CC0 |
| Skin | toigo_light_skin_male_bronze (skins02 pack) | Margaret Toigo | CC0 |
| T-shirt + jeans | male_casualsuit06 (system assets) | MakeHuman | CC0 — **Modified:** MakeHuman logo removed, shirt recoloured solid red |
| Shoes | shoes06 | MakeHuman | CC0 |
| Hair | short02 | MakeHuman | CC0 — **Modified:** darker brown tint |
| Eyes | high-poly eyes + brownlight texture | MakeHuman | CC0 |
| Eyebrows, eyelashes, teeth, tongue | eyebrow001, eyelashes01, teeth_base, tongue01 | MakeHuman | CC0 |

Poly Haven has **no human skin textures**, so the skin is the CC0 MakeHuman skin above with MPFB's subsurface
skin shader (+ its procedural pore bump). The Poly Haven HDRI used in the test renders is "Studio Small 08" by
Sergej Majboroda (CC0).

Credit line (optional): `Character made with MakeHuman / MPFB (makehumancommunity.org), CC0 assets.`
