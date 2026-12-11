
## Idles
- `woman__idle_stand` (~10 s): CMU 111_28 "Standing still" 6.0-15.8 s - arms relaxed at the sides, breathing, small
  weight shifts; upper body smoothed extra-calm, lean removed (weight over the feet), head pitch + roll levelled
  (25 % of the original settles kept), grounded per frame (soles on the floor), blinks every 2-6 s (4-frame eased blink).
  Known: slow foot drift (see the table).
- `woman__idle_sit` (~8 s): the calm seated start (1.6 s) of CMU 111_09 played at 0.6x forward / backward / forward
  (real seated mocap, no frozen frame), same calm head, grounded, blinks; chair size in `action["prop_boxes"]`.
  Known: slow foot drift (see the table).

## Asset licences (all CC0)
| part | source | licence |
|---|---|---|
| base mesh, targets, 'default' rig + weights, skin young_caucasian_female, high-poly eyes + brown iris, eyebrow010, eyelashes02, teeth_base, tongue01, hair long01, clothes female_casualsuit01 / male_casualsuit01 / male_casualsuit05, shoes03 / shoes04 / shoes05 | MakeHuman system assets (files.makehumancommunity.org/asset_packs/makehuman_system_assets/), via MPFB2 | CC0 |
| ARKit face units | MakeHuman faceunits01 pack | CC0 |
| face pose units (`face/face-poseunits.bvh/json`) | MakeHuman 1.x | CC0 |
| leather_white normal/roughness (skin micro detail), studio_small_09 HDRI (stills only) | Poly Haven | CC0 |
| motion capture | CMU Graphics Lab Motion Capture Database | free for any use |
| test props (cup, handle, chair pieces) | built in code (`scripts/props.py`, `mocap.fit_chair`) | - |
Credit lines: "MakeHuman / MPFB2 assets, CC0 (makehumancommunity.org)". "Motion capture: CMU Graphics Lab Motion
Capture Database (mocap.cs.cmu.edu), created with funding from NSF EIA-0196217."
Modified: macro body shape (female, ~30 y, 1.66 m), outfits recoloured and logo/stripes/labels removed, hair long01 cut
to shoulder length (`trim_hair.py`), skin/hair/eye materials (iris warmed to hazel-brown), Limit Rotation constraints.

## mocap.py notes (no shared file was edited)
`scripts/pipeline.py` monkeypatches two things at run time: `mocap.vertex_parts` is made MASK-modifier aware (the
clothing masks remove body vertices; mocap.fit_chair otherwise crashes on mismatched label counts), and
`mocap.foot_plant` gets a 1-frame Gaussian smoothing of the motion before planting. Suggested upstream fixes.

## Rebuild
1. `python3.11 -m venv ~/bpyenv && ~/bpyenv/bin/pip install bpy==4.2.0 numpy scipy pillow`; MPFB2 from
   github.com/makehumancommunity/mpfb2 (`src/mpfb` zipped, `bpy.ops.extensions.package_install_files`), asset packs
   `makehuman_system_assets_cc0.zip` + `faceunits01.zip` unzipped into `~/.config/blender/4.2/extensions/.user/user_default/mpfb/data`.
2. `python scripts/recolor_woman.py <mpfb data dir> textures`
3. `~/bpyenv/bin/python scripts/build_woman.py built.blend` (height macro 0.54 -> 1.66 m; hair long01 trimmed)
4. `~/bpyenv/bin/python scripts/finalize_base.py -- built.blend base.blend` (materials, joint limits)
5. `~/bpyenv/bin/python scripts/idles.py -- base.blend woman.blend`
6. library: `scripts/build_library.py -- woman.blend part.blend part.json <clips...>` (4 workers; env WOMAN_STRONG=1/2/3
   for the stronger re-runs of clips that still failed), then `scripts/merge_library.py`.
7. stills / videos: `stills_woman.py`, `hands_still.py`, `mocap_test.py`, `library_video.py`.
