# MakeHuman copcar cast - Idiot + Officer

Two adult men built with **MPFB2** (MakeHuman for Blender, github.com/makehumancommunity/mpfb2) for copcar_short,
each with a full face rig for real facial acting. Smooth, realistic game look.

| File | Who |
|---|---|
| `idiot.blend` (`Idiot`, `Idiot.rig`) | Young man (~25) styled like Cool Man: East-Asian features, black side-swept hair (`short02`), round dark glasses (built prop, parented to `Head`), dark jacket over a dark tee, dark jeans, dark boots |
| `officer.blend` (`Officer`, `Officer.rig`) | Man ~40, taller and heavier, very short brown hair (`short01`), light stubble (shader mask), navy uniform shirt + trousers, gold shield badge (no text), holster + cuff case on the belt |

The .blend files hold body + rig + clothes; materials and props are added by `scripts/look_cast.py`
(`look_cast.apply("idiot")`) so they always match the scripts.

## Rig and face
- MPFB **"default"** rig (163 bones) with face bones; body bones renamed to Mixamo names (Hips, Spine, LeftArm ...) so
  `mocap/mocap.py` maps them (aliases for the MakeHuman twist bones are in mocap.py).
- Face = MakeHuman face pose units on the face bones (`face/face_units.json`) + 52 ARKit shape keys (faceunits01 pack).
  `face.set_expression(rig, "shock")` / `face.key_expression(rig, "warm_smile", frame)`.
  Video expressions (subtle, 30-60 % of range): neutral, sneaky, disappointed, grin, shock, warm_smile, defeated, blink.
- After `mocap.apply`, delete the face-bone fcurves before keying expressions (mocap keys every bone).

## Rebuild
1. `pip install bpy==4.2.0` (py3.11 venv). Copy `mpfb2/src/mpfb` to `~/.config/blender/4.2/extensions/user_default/mpfb`.
2. Unzip `makehuman_system_assets_cc0.zip` (files.makehumancommunity.org/asset_packs/makehuman_system_assets/) and
   `faceunits01.zip` (files.makehumancommunity.org/functional/) into `~/.config/blender/4.2/extensions/.user/user_default/mpfb/data`.
3. `python scripts/recolor.py <mpfb data dir> textures` (outfit colours), `python scripts/build_char.py idiot idiot.blend`
   (and `officer`), then `scripts/stills_cast.py`.

## Licences
| Part | Source | Licence |
|---|---|---|
| Base mesh, targets, rig, weights, skins (young_asian_male, middleage_caucasian_male), eyes, brows, lashes, teeth, tongue, hair short01/short02, clothes male_casualsuit01/05, shoes03/04 | MakeHuman system assets / MPFB2 | CC0 |
| ARKit face units | faceunits01 pack | CC0 |
| Face pose units (`face/face-poseunits.bvh/json`) | MakeHuman 1.x data | CC0 |
| leather_white (skin micro detail), studio_small_09 HDRI (stills only) | Poly Haven | CC0 |
| Glasses, badge, holster, cuff case | built in code (scripts/look_cast.py) | - |

Modified: outfits recoloured (MakeHuman logos removed, stripes removed), smoother skin shader, hair tinted, stubble added.
