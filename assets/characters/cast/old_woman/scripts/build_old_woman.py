"""Build the cast OLD WOMAN (grandma, ~75, 1.58 m) with MPFB2 (MakeHuman for Blender, CC0 base):
body + 'default' rig with face bones + ARKit face-unit shape keys, body bones renamed to Mixamo names for
mocap/mocap.py, three swappable outfits (separate meshes, see outfits.py).
Run: ~/bpyenv/bin/python build_old_woman.py -- <out.blend> [height_macro]"""
import sys, os, importlib, bpy
import addon_utils
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np


def imp(mod, key):
    for m in list(sys.modules):
        if m.endswith(mod):
            return getattr(importlib.import_module(m), key)
    raise ValueError(mod)


HumanService = imp("mpfb.services.humanservice", "HumanService")
AssetService = imp("mpfb.services.assetservice", "AssetService")
FaceService = imp("mpfb.services.faceservice", "FaceService")

args = sys.argv[sys.argv.index("--") + 1:]
out = args[0]
HEIGHT = float(args[1]) if len(args) > 1 else 0.30
NAME = "OldWoman"
# MakeHuman age macro: 0.5 = 25 y, 1.0 = 90 y (linear) -> 75 y = 0.885
MACRO = {"gender": 0.0, "age": 0.885, "muscle": 0.38, "weight": 0.62, "proportions": 0.5, "height": HEIGHT,
         "cupsize": 0.2, "firmness": 0.0, "race": {"asian": 0.0, "caucasian": 1.0, "african": 0.0}}
# outfit pieces (each its own mesh). Licences: see ../README.md
import outfits
CLOTHES = []
for o in outfits.OUTFITS.values():
    for c in o["pieces"]:
        if c not in CLOTHES:
            CLOTHES.append(c)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

bm = HumanService.create_human(macro_detail_dict=MACRO)
bm.name = NAME
FaceService.load_targets(bm, load_microsoft_visemes=False, load_meta_visemes=False, load_arkit_faceunits=True)
rig = HumanService.add_builtin_rig(bm, "default")
rig.name = NAME + ".rig"


def P(name, sub):
    p = AssetService.find_asset_absolute_path(name, asset_subdir=sub)
    assert p, (name, sub)
    return p


HumanService.set_character_skin(P("old_caucasian_female.mhmat", "skins"), bm, skin_type="ENHANCED_SSS")
HumanService.add_mhclo_asset(P("high-poly.mhclo", "eyes"), bm, asset_type="Eyes", material_type="PROCEDURAL_EYES")
for f, sub, t in [("eyebrow010.mhclo", "eyebrows", "Eyebrows"), ("eyelashes01.mhclo", "eyelashes", "Eyelashes"),
                  ("teeth_base.mhclo", "teeth", "Teeth"), ("tongue01.mhclo", "tongue", "Tongue"),
                  (outfits.HAIR + ".mhclo", "hair", "Hair")]:
    HumanService.add_mhclo_asset(P(f, sub), bm, asset_type=t)


def take_delete_group(piece):
    """MPFB writes the 'hide the body under this garment' verts into one shared 'Delete' group + MASK modifier.
    Keep a per-garment copy so every outfit can hide only what its own garments cover."""
    vg = bm.vertex_groups.get("Delete")
    if vg is None:
        for m in list(bm.modifiers):
            if m.type == 'MASK' and m.vertex_group != 'body':
                bm.modifiers.remove(m)
        return
    idx = vg.index
    sel = [v.index for v in bm.data.vertices if any(g.group == idx and g.weight > 0.5 for g in v.groups)]
    g2 = bm.vertex_groups.new(name="Delete." + piece)
    if sel:
        g2.add(sel, 1.0, 'REPLACE')
    bm.vertex_groups.remove(vg)
    for m in list(bm.modifiers):
        if m.type == 'MASK' and m.vertex_group != 'body':
            bm.modifiers.remove(m)


take_delete_group("_base")
for c in CLOTHES:
    HumanService.add_mhclo_asset(P(c + ".mhclo", "clothes"), bm, asset_type="Clothes")
    take_delete_group(c)
FaceService.interpolate_targets(bm)

REN = {"root": "Hips", "spine05": "Spine", "spine03": "Spine1", "spine01": "Spine2", "neck01": "Neck", "head": "Head"}
for s, S in (("L", "Left"), ("R", "Right")):
    REN.update({f"clavicle.{s}": f"{S}Shoulder", f"upperarm01.{s}": f"{S}Arm",
                f"lowerarm01.{s}": f"{S}ForeArm", f"wrist.{s}": f"{S}Hand",
                f"upperleg01.{s}": f"{S}UpLeg", f"lowerleg01.{s}": f"{S}Leg", f"foot.{s}": f"{S}Foot"})
    for n, F in ((1, "Thumb"), (2, "Index"), (3, "Middle"), (4, "Ring"), (5, "Pinky")):
        for k in (1, 2, 3):
            REN[f"finger{n}-{k}.{s}"] = f"{S}Hand{F}{k}"
for a, b in REN.items():
    rig.data.bones[a].name = b

# soles on the floor: lowest point of the body mesh (barefoot); shoes add their own sole
dg = bpy.context.evaluated_depsgraph_get()


def zrange(o):
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
    c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
    e.to_mesh_clear()
    return c[:, 2].min(), c[:, 2].max()


z0, z1 = zrange(bm)
print("BODY_HEIGHT", round(z1 - z0, 4), "macro", HEIGHT)
shoe_objs = [o for o in bpy.data.objects if o.type == 'MESH' and any(s in o.name for s in outfits.SHOES)]
soles = min(zrange(o)[0] for o in shoe_objs) if shoe_objs else z0
# rig sits so the shoe soles touch z=0 (all outfit shoes are fitted to the same foot; take the lowest)
rig.location.z -= soles
# hair: trim the two long tendrils that hang in front of the ears (they read as stray wisps on a grandma bun)
import bmesh
_hair = [o for o in bpy.data.objects if o.name.startswith(NAME + ".") and outfits.HAIR in o.name][0]
_eL = rig.matrix_world @ rig.data.bones["eye.L"].head_local
_bm = bmesh.new(); _bm.from_mesh(_hair.data)
_mw = _hair.matrix_world
_kill = [v for v in _bm.verts if (_mw @ v.co).z < _eL.z + 0.005 and abs((_mw @ v.co).x) > 0.055 and (_mw @ v.co).y < _eL.y + 0.10]
print("TRIM hair verts", len(_kill))
bmesh.ops.delete(_bm, geom=_kill, context='VERTS')
_bm.to_mesh(_hair.data); _bm.free(); _hair.data.update()

# layering: skirt / slacks waistbands stay under the sweater / blouse
import fitcloth
_g = {o.name.split(".", 1)[1]: o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(NAME + ".")}
for outer, inner in (("mindfront_knitted_sweater_02", "elvs_pencil_skirt"),
                     ("mindfront_knitted_sweater_01", "mindfront_female_trousers_1"),
                     ("mindfront_knitted_sweater_02", "toigo_long_full_skirt")):
    if outer in _g and inner in _g:
        print("TUCK", inner, "under", outer, fitcloth.tuck(_g[inner], _g[outer], bm, rig))
# holiday: the long open cardigan hangs OVER the full ankle-length skirt
if "mindfront_cardigan_long_open_front" in _g and "toigo_long_full_skirt" in _g:
    print("DRAPE cardigan over long skirt", fitcloth.drape_over(_g["mindfront_cardigan_long_open_front"],
                                                                _g["toigo_long_full_skirt"], rig))
# hide every body vertex that sits under a garment (not only MakeHuman's delete groups)
import outfits as _of
for _p in [c for c in CLOTHES if c not in _of.SHOES]:
    if _p in _g:
        _v = fitcloth.covered_body_verts(bm, _g[_p], collar_z=(rig.matrix_world @ rig.data.bones['Spine2'].head_local).z)
        _vg = bm.vertex_groups.get("Delete." + _p) or bm.vertex_groups.new(name="Delete." + _p)
        if _v:
            _vg.add(_v, 1.0, 'REPLACE')
        print("COVER", _p, len(_v))
# layered outfits: the garment under an outer layer hides what the outer layer covers (holiday: pullover and long
# skirt under the open cardigan), switched by outfits.set_outfit via a Mask modifier named "Under.<outfit>"
for _out, _outer, _inners in outfits.LAYERS:
    for _inner in _inners:
        if _outer in _g and _inner in _g:
            _v = fitcloth.covered_body_verts(_g[_inner], _g[_outer], maxd=0.12, edge=(0.06, 0.04),
                                             collar_z=(rig.matrix_world @ rig.data.bones['Spine2'].head_local).z)
            # never mask the bottom 10 cm above the outer hem: that part of the inner garment shows below it
            _hem = fitcloth.rest_world(_g[_outer])[:, 2].min()
            _Wi = fitcloth.rest_world(_g[_inner])
            _v = [i for i in _v if _Wi[i, 2] > _hem + 0.10]
            _vg = _g[_inner].vertex_groups.new(name="Under." + _out)
            if _v:
                _vg.add(_v, 1.0, 'REPLACE')
            _m = _g[_inner].modifiers.new("Under." + _out, 'MASK')
            _m.vertex_group = _vg.name; _m.invert_vertex_group = True
            _g[_inner].modifiers.move(_g[_inner].modifiers.find(_m.name), 0)
            print("UNDER", _inner, "under", _outer, len(_v), "/", len(_g[_inner].data.vertices))
for o in bpy.data.objects:
    print("OBJ", o.name, o.type, len(o.data.vertices) if o.type == 'MESH' else '',
          [m.type for m in getattr(o, 'modifiers', [])])

import face
face.bake_units(rig)
face.set_expression(rig, "neutral")
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("BUILT", out)
