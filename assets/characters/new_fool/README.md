# New Fool - smooth copy of The Fool (MakeHuman/MPFB rig + The Fool's head)

**Use him ONLY as the idiot in the RUSSIAN-accent idiot videos** (UPDATES.md 2026-11-28 "NEW FOOL").
He replaces the old blocky Fool (`assets/characters/the_fool`) in those videos.

The owner asked (2026-11-29) for him to look **exactly like The Fool, full cartoon copy**: big round orange eyes,
the pink grin, the muzzle, the spiky quiff, and the Fool's outfit. This is a deliberate exception to the
"faces must look normal" cartoon limits (big eyes / big grin) - but the face is still smooth (no facets), the mouth
still opens max ~1.5 cm, blinks are full and smooth, nothing pokes through.

`new_fool.blend` - one file, textures packed. Append every object whose name starts with `NewFool`.

| Object | What |
|---|---|
| `NewFool` | armature, MPFB "mixamo" rig (`mixamorig:` bone names), A-pose rest, sneaker soles at z=0 |
| `NewFool.body` | MakeHuman body + **`foolhead` shape key** = The Fool's head (smoothed) morphed onto it; Subdivision (render 2), matte SSS skin; 52 ARKit face shape keys |
| `NewFool.eye_L/_R` (+`_pivot`) | the Fool's big round eyes: white, orange iris, black pupil, glossy. Rotation is **driven** by the `eyeLook*` shape keys |
| `NewFool.lid_L/_R` | cartoon lids: a skin dome that slides down over the eye. **Driven** by `eyeBlink*`/`eyeSquint*`/`eyeWide*`; hidden (scaled to 0) when fully open |
| `NewFool.hair` | ~167k Cycles hair strands that fill exactly the Fool's hair shape (spiky quiff), brown; parented to the Head bone |
| pink grin | the Fool's pink crescent (where his teeth ball shows through the muzzle), a crisp mask projected in rest space (`rest_position` Geometry-Nodes modifier + body material) |
| `NewFool.teeth_base` / `tongue01` | inside the grin; show when the mouth opens |
| `NewFool.male_casualsuit05` / `shoes05` | the Fool's outfit colours: blue denim-look jacket, olive shirt, dark trousers; white sneakers |

## Face rig
`scripts/face_nf.py` - because eyes and lids are driven by the shape keys, ONE call poses the whole face:
```python
import face_nf
face_nf.set_values(face_nf.EXPRESSIONS['shock'])                  # pose now
face_nf.key_expression_track([(0.0,{}),(0.9,{}),(1.2,{'shock':1}),  # (seconds, {expression: weight})
                              (2.0,{'shock':1}),(2.4,{})])          # eased Bezier keys, no pops
```
Expressions: `neutral, talk_open, talk_mid, blink, smile, shock, sad, bored_yawn, proud_grin`.
Rest always adds `mouthClose 0.05` + a small smile (the Fool always grins a little).
Mouth opening (lip centre): talk 9 mm, shock 9 mm, yawn 15 mm. Close-ups: `stills/faces.jpg`. Clip: `stills/new_fool_test_clip.mp4`.

Checks (`scripts/checks_face.py`, every expression): hair 0 penetrations. The closed lids meet the skin around the
socket (they tuck into it like real lids - only hidden parts overlap). Teeth/tongue sit inside the mouth (the
check's teeth hits are 1 cm from the skin = back of the mouth, not visible; see the talk/yawn close-ups).

## Mocap
Mixamo bone names: `mocap.apply(bpy.data.objects['NewFool'], seq)` works directly. Then call
`mocap.fix_floor(arm, res)` (the CMU walk's first toe-off dips the sneaker under the floor otherwise).
Tested idle -> walk -> idle (`scripts/walk_test.py`, `stills/walk.jpg`): foot slide 0 cm, no knee/elbow over-bend.
Limit Rotation constraints on knees, elbows, wrists, neck, head, spine (`scripts/limits_nf.py`).

## How he was made (`scripts/`, run with bpy 4.2 + MPFB 2 + CC0 MakeHuman asset packs)
1. `fool_export.py` - The Fool's head (Catmull-Clark x2 = smooth), eye spheres, teeth ball -> `fool_head.npz`.
2. `build_newfool.py` (with `newfool_shape.json`) - MPFB MakeHuman man, mixamo rig, ARKit face units.
3. `fool_morph.py` - aligns The Fool to him at the eyes (Fool scaled to 1.78 m), projects the face onto the Fool's
   face, the skull 2.4 cm under the Fool's hair surface, moves lips/teeth rigidly into the grin -> MakeHuman target
   `foolhead.target` (+ `fool_parts/`: eye positions, hair shell, grin mask). Copy the target into MPFB's `data/custom/`.
4. `build_newfool.py` again (shape json lists `foolhead`), then `finalize_nf.py` with `NF_REF_BLEND=<build without foolhead>`
   (teeth/tongue from the un-morphed build) -> cartoon eyes/lids, grin, outfit colours, strand hair, limits, lift, pack.
5. `checks_face.py`, `walk_test.py`, `final_stills.py`, `clip_nf.py`, `side_by_side.py` (overlay with the real Fool).

## Licence - **CC BY 4.0 (credit required)**
His head shape, eyes, grin and hair shape are derived from "The Fool Character Model" (CC BY 4.0), so every video
using him must carry this credit line in its CREDITS.md:

`"The Fool Character Model" (https://skfb.ly/p9yHQ) by GrocLet is licensed under Creative Commons Attribution (http://creativecommons.org/licenses/by/4.0/). Modified: head shape, eyes, grin and hair shape transferred onto a MakeHuman/MPFB body (CC0), smoothed, recoloured, real strand hair, new face rig.`

Everything else is CC0 (no credit needed): MakeHuman base mesh, targets and mixamo rig (MPFB 2), MakeHuman system
assets (teeth_base, tongue01, male_casualsuit05, shoes05), faceunits01 (ARKit targets), skin
"toigo_light_skin_male_bronze" by MargaretToigo (skins02). The strand hair, eyes and lids are our own code.
