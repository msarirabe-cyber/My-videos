"""Build the cast OFFICER with MPFB2 (MakeHuman for Blender, CC0): ~35 y, fit, clean-shaven, short brown hair,
'default' rig with face bones + finger bones, ARKit face shape keys, body bones renamed to Mixamo names (mocap.py).
All three outfits are loaded as separate meshes (outfit.py swaps them):
  police : male_casualsuit01 (navy uniform shirt + trousers) + shoes04 (black)
  fire   : male_casualsuit01 copy (turnout coat + trousers, reworked in look.py) + shoes04 copy (black boots)
  casual : male_casualsuit06 (plain tee + jeans) + shoes04 (brown leather)
Run: ~/bpyenv/bin/python build.py <out.blend>"""
import sys, os, importlib, bpy
import addon_utils
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def imp(mod, key):
    for m in list(sys.modules):
        if m.endswith(mod):
            return getattr(importlib.import_module(m), key)
    raise ValueError(mod)


HumanService = imp("mpfb.services.humanservice", "HumanService")
AssetService = imp("mpfb.services.assetservice", "AssetService")
FaceService = imp("mpfb.services.faceservice", "FaceService")

# age macro: 0.5 = 25 y, 1.0 = 90 y  ->  35 y = 0.577
MACRO = {"gender": 1.0, "age": 0.577, "muscle": 0.68, "weight": 0.5, "proportions": 0.75, "height": 0.62,
         "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.0, "caucasian": 0.92, "african": 0.08}}
OUTFITS = {"police": ["male_casualsuit01.mhclo", "shoes04.mhclo"],
           "fire": ["male_casualsuit01.mhclo", "shoes04.mhclo"],
           "casual": ["male_casualsuit06.mhclo", "shoes04.mhclo"]}

out = sys.argv[-1]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

bm = HumanService.create_human(macro_detail_dict=MACRO)
bm.name = "Officer"
FaceService.load_targets(bm, load_microsoft_visemes=False, load_meta_visemes=False, load_arkit_faceunits=True)
rig = HumanService.add_builtin_rig(bm, "default")
rig.name = "Officer.rig"


def P(name, sub):
    p = AssetService.find_asset_absolute_path(name, asset_subdir=sub)
    assert p, (name, sub)
    return p


HumanService.set_character_skin(P("young_caucasian_male.mhmat", "skins"), bm, skin_type="ENHANCED_SSS")
HumanService.add_mhclo_asset(P("high-poly.mhclo", "eyes"), bm, asset_type="Eyes", material_type="PROCEDURAL_EYES")
for f, sub, t in [("eyebrow001.mhclo", "eyebrows", "Eyebrows"), ("eyelashes01.mhclo", "eyelashes", "Eyelashes"),
                  ("teeth_base.mhclo", "teeth", "Teeth"), ("tongue01.mhclo", "tongue", "Tongue"),
                  ("short01.mhclo", "hair", "Hair")]:
    HumanService.add_mhclo_asset(P(f, sub), bm, asset_type=t)

# outfits: load each piece, rename to Officer.<outfit>.<piece>, remember its body-mask modifier
for outfit, pieces in OUTFITS.items():
    for f in pieces:
        before = set(bpy.data.objects)
        mods_before = {m.name for m in bm.modifiers}
        o = HumanService.add_mhclo_asset(P(f, "clothes"), bm, asset_type="Clothes")
        piece = "suit" if "suit" in f else "shoes"
        o.name = f"Officer.{outfit}.{piece}"
        o["outfit"] = outfit
        o["src_asset"] = f.replace(".mhclo", "")
        new = [m for m in bm.modifiers if m.name not in mods_before]
        for m in new:   # mask modifier for the body under this piece (re-created per outfit, see outfit.py)
            m.name = f"Mask.{outfit}.{piece}"
            vg = bm.vertex_groups[m.vertex_group]
            vg.name = f"Delete.{outfit}.{piece}"
            m.vertex_group = vg.name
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

dg = bpy.context.evaluated_depsgraph_get()
shoes = bpy.data.objects["Officer.police.shoes"]
e = shoes.evaluated_get(dg)
zmin = min((e.matrix_world @ v.co).z for v in e.to_mesh().vertices)
rig.location.z -= zmin
for o in bpy.data.objects:
    print("OBJ", o.name, o.type, o.parent.name if o.parent else None,
          len(o.data.vertices) if o.type == 'MESH' else '', [m.type + ":" + m.name for m in getattr(o, 'modifiers', [])])

import face
face.bake_units(rig)
face.set_expression(rig, "neutral")
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("BUILT", out)
