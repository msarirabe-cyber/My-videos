# Face-rig test - A (MakeHuman/MPFB) vs B (Cool Man + Rigify face bones)  - 2026-11-27

Goal: find the best way to get characters whose faces really act (style/REFERENCE_STYLE.md section 4).
Same studio set, same lights (key + rim + fill, Poly Haven CC0 HDRI "Studio Small 08"), same CMU idle mocap
(`idle_standing`, 111_28), same 4 expressions, same cameras.

## Results (images in `outputs/`)
- `outputs/compare/compare_{neutral,shocked,laughing,sad}.png` - A left, B right
- `outputs/compare/compare_full_front.png`, `compare_full_34.png`, `compare_clip.mp4`
- `outputs/A_makehuman/` and `outputs/B_coolman/`: full_front, full_34, face_* (1080x1920, 24 mm lens),
  `clip_*.mp4` (3 s: idle -> shocked on the beat at 1.3 s -> back to neutral; 1080x1920, silent),
  `problem_check/` macro close-ups of eyes and mouth.

## A - MakeHuman man (MPFB 2.0.18 from GitHub)
- Built with MPFB: adult man ~30, normal build, red t-shirt + jeans (MakeHuman logo removed), short hair.
- "default" rig WITH face bones: jaw, lips, eyelids, brows, eyes, tongue all measured moving (see assets README).
- Expressions use jaw + eye bones plus the 52 ARKit face shape keys (CC0 faceunits01 pack).
- Look: CC0 MakeHuman skin (Margaret Toigo) with MPFB's subsurface shader; light-brown eyes with glossy cornea;
  key + rim light. **Poly Haven has no human skin textures**, so none could be used.
- Problems found + fixed: the first skin tried ("Aksel") has a painted black eye - swapped. Strong squint made
  the pink inner eyelid show under the eyes when laughing - squint reduced (a tiny speck can remain at
  extreme close range). Eyebrows/lashes didn't follow brow/blink shape keys - bound them to the face.
- Mocap works (bone map added in `scripts/mpfb_mocap.py`).

## B - Cool Man + Rigify face bones
- Took the 92 face bones of Rigify's Human meta-rig, fitted them to his eye holes, mouth corners and face
  surface, added them under his Head bone, bound with automatic weights, then cleaned up.
- The full Rigify control rig was NOT generated: it would replace his Mixamo skeleton and break the mocap.
- **Glasses removed** in the face-rig file: when the brows/upper lids lift, his skin pushed through the frame.
- What broke and what was fixed:
  1. Mouth/face tearing: the glTF head is split at every UV seam (2314 -> 2060 verts after welding). Fixed (welded).
  2. Forehead crumpled into folds when brows moved (blotchy automatic weights). Fixed: smoothed weights.
  3. Jaw opened by swinging forward - Rigify's meta-rig jaw bone pivots under the chin. Fixed: pivot moved to the jaw hinge.
  4. He could not blink - the eyelid edge was weighted to the brow bones and his eyeballs stick out past the
     lid rim. Fixed with eyelid pivot bones at each eye centre (lids now close over the eye).
  5. Teeth: his teeth are one flat white block (no gums, no dark mouth inside) - visible whenever the mouth
     opens. NOT fixable by rigging; needs a new teeth/mouth mesh.
  6. Eyebrows are painted on the skin texture (low-res) - they smear a little when stretched. Not fixed.
  7. In the shocked face a small skin fold appears beside the nose (brows + lids lifting on few verts). Not fixed.
  8. Expressions stay small: the head is low-poly (2060 verts) with tiny cartoon eyes, so big shapes either
     look weak or start to fold. Usable for mild acting only.
- Original `scene.gltf` untouched; result in `assets/characters/cool_man/cool_man_face_rig.blend`
  (script: `assets/characters/cool_man/scripts_face_rig.py`).

## Recommendation
A (MakeHuman/MPFB) is clearly better for faces that act: realistic proportions, a real face rig plus 52 ARKit
shape keys, real teeth/tongue/mouth inside, all CC0, and any number of different people can be generated.
B works for small expressions only and needs new teeth to open its mouth on camera.

## Render times (Cycles CPU, 4 cores)
- Stills (6 per character, 1080x1920, 40 samples + denoise): A 497 s, B 415 s
- Clips (90 frames at 720x1280, 16 samples, upscaled to 1080x1920): A 1563 s (17 s/frame), B 1305 s (15 s/frame)
- Bug found while making the clips: mocap.apply keys every bone on every frame, which overrode the jaw/eyelid
  expression keys between keyframes. render_clip.py now removes the mocap keys from face bones first.
