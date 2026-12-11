# ASSETS.md rows for cast/friend_man (for the coordinator to merge into assets/ASSETS.md)

## Characters
| Name | What it is | Path | License | Credit line |
|---|---|---|---|---|
| Friend Man (cast) | Face-rigged MakeHuman/MPFB2 man: Black adult ~28, 1.78 m, short tight curly hair, 3 swappable outfits (casual tee + jeans, light-blue button shirt + khaki chinos, tan canvas jacket + dark jeans). Mixamo bone names for mocap/mocap.py, Limit Rotation joint limits, full fingers, face controls (blink, brows, smile, visemes, frown, O, cheeks, jaw, eye direction). All 80 mocap clips pre-retargeted as actions `friend_man__<clip>` + `friend_man__idle_stand` / `friend_man__idle_sit`. | `characters/cast/friend_man/friend_man.blend` (+ `friend_man_mocap_library.blend`) | CC0 | Made with MakeHuman / MPFB2 (CC0) - no credit required. Optional: "Character made with MakeHuman (makehumancommunity.org), CC0." Motion capture: CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), created with funding from NSF EIA-0196217. |

## Parts used (all CC0)
| Part | Source | License |
|---|---|---|
| Base mesh, macro targets, 'default' rig + weights, young_african_male skin, high-poly eyes (brown iris, recoloured), eyebrow001, eyelashes01, teeth_base, tongue01, short01 hair cap, male_casualsuit03/05/06, shoes03/04/06 | MakeHuman system assets (makehuman_system_assets_cc0.zip) via MPFB2 | CC0 |
| ARKit face units (52 shape keys) | MakeHuman faceunits01 pack | CC0 |
| Meta visemes (viseme_aa ... viseme_U) | MakeHuman visemes02 pack | CC0 |
| Face pose units (face-poseunits.bvh/.json) | MakeHuman 1.x data | CC0 |
| leather_white (skin micro detail), studio_small_09 HDRI (stills only) | Poly Haven | CC0 |
| Curly hair strands (Blender hair curves) | generated in code (scripts/look_friend.py) | - |

Modified: outfits recoloured (MakeHuman logos and "www.makehuman.org" marks removed, stripes / denim wash removed), iris recoloured dark brown, matte dark-skin shader, generated short coiled hair over the short01 cap.
