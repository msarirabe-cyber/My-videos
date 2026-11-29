# New Fool = The Fool's own model, made smooth, with a working face rig

**Use him ONLY as the idiot in the RUSSIAN-accent idiot videos** (UPDATES.md 2026-11-28 "NEW FOOL").

The owner asked for him to look **exactly like The Fool** (2026-11-29), so this is The Fool's own 3D model
(`assets/characters/the_fool`), with (owner, 2026-11-29) **normal brown hair** and **natural skin colour** on the face,
ears, neck and hands. Hair (`scripts/hair_fool.py`): the model's hair shape is coloured dark brown and covered with
~156k real Cycles hair strands (`NewFool.hair`, parented to the Head bone) combed up and back on top, down at the back;
the back of the head is covered down to the nape like a normal haircut. Skin (`scripts/skin_colour.py`: face attribute `nf_skin` = skin faces, split from the hair by a hairline
height because hair and face share one texture strip; the material tints the white texture there). It is no longer blocky: custom split
normals cleared and Catmull-Clark subdivision (render level 2) on every part.
His grin uses the model's real teeth texture. The pink grin in older renders of The Fool was Blender's
"missing texture" colour, not part of the design.

`new_fool.blend` (textures packed). Append every object whose name starts with `NewFool`.

| Object | What |
|---|---|
| `NewFool` | armature (The Fool's rig), facing -Y, 1.78 m. Spine bones renamed for mocap.py (Hips, Spine, Spine1, Spine2, Neck, Head) |
| `NewFool.body` | his body/clothes/hair mesh (one mesh), smooth |
| `NewFool.eye_L/_R` | his big round orange eyes (on the Eyeball bones) |
| `NewFool.grin` | his teeth grin (on the Jaw bone) |
| `NewFool.hair` | brown strand hair (Cycles hair curves) on the Head bone - Cycles only |
| `NewFool.lid_L/_R` | cartoon eyelids (domes that slide down over the eyes), skin colour, hidden when open |

## Face rig
Custom properties on the armature `NewFool`, wired with drivers: `blink_L`, `blink_R` (0..1), `jaw` (0..1 = 0..22 deg),
`grin` (size of the teeth grin, 1 = model), `eye_scale` (1 = model), `look_x`, `look_y` (-1..1).
The eyes are converged 6 deg (the model's eyes point outward), so both look at the same point.
`scripts/face_fool.py`:
```python
import face_fool
face_fool.set_values(face_fool.values(('shock',1.0)))                 # pose now
face_fool.key_expression_track([(0.0,{}),(0.9,{}),(1.2,{'shock':1}),  # (seconds, {expression: weight})
                                (2.0,{'shock':1}),(2.4,{})])          # eased Bezier keys
```
Expressions: `neutral, talk_open, talk_mid, blink, smile, shock, sad, bored_yawn, proud_grin`. Blink = 4 frames.

## Mocap
```python
res = mocap.apply(arm, seq, ...)
import fool_tools
fool_tools.arms_out(arm, res)   # his cartoon hips are wide: lift the arms 9 deg so the hands pass BESIDE the hips
fool_tools.ground(arm, res)     # sneaker soles exactly on the floor
```
Tested idle -> walk -> idle (`scripts/walk_test.py`): foot slide 0 cm, no floor penetration, no knee/elbow over-bend.

**Known limits:** he has NO finger bones (flat cartoon hands, as in the model). Grips need finger bones added first.
The memory note says an earlier tv_short script made 3-bone finger chains, but that script was never pushed.

## Rebuild
`build_fool_smooth.py -- fs1.blend`, then `rig_fool_face.py -- fs1.blend fs2.blend`, then `skin_colour.py -- fs2.blend fs3.blend`, then `hair_fool.py -- fs3.blend new_fool.blend`, then `face_test.py`,
`final_stills.py`, `walk_test.py`, `clip_fool.py`, and `fool_render.py` (the original model, for comparisons).

## Licence: CC BY 4.0 (credit required in every video's CREDITS.md)
`"The Fool Character Model" (https://skfb.ly/p9yHQ) by GrocLet is licensed under Creative Commons Attribution (http://creativecommons.org/licenses/by/4.0/). Modified: smoothed (subdivision, normals), rescaled, bones renamed, skin and hair recoloured, strand hair added, eyelids and face-rig drivers added.`
