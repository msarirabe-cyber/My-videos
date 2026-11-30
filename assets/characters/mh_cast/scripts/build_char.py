"""Build a copcar cast member with MPFB2 (MakeHuman for Blender, CC0): body + 'default' rig with face bones
+ ARKit face-unit shape keys + face pose units, body bones renamed to Mixamo names for mocap/mocap.py.
Run: ~/bvenv/bin/python build_char.py <idiot|officer> <out.blend>   (MPFB installed as bl_ext.user_default.mpfb)"""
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

CAST = {
    # the idiot: styled like Cool Man - young East-Asian man, slim, black swept hair, round glasses (look_cast.py),
    # dark jacket over a dark tee, dark jeans, dark boots
    "idiot": dict(
        name="Idiot",
        macro={"gender": 1.0, "age": 0.5, "muscle": 0.5, "weight": 0.45, "proportions": 0.62, "height": 0.48,
               "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.85, "caucasian": 0.15, "african": 0.0}},
        skin="young_asian_male.mhmat", brows="eyebrow002.mhclo", hair="short02.mhclo",
        clothes=["male_casualsuit05.mhclo", "shoes03.mhclo"]),
    # same idiot at home (oven_phone_short): plain grey t-shirt, dark sweatpants, low soft shoes as house slippers
    "idiot_home": dict(
        name="Idiot",
        macro={"gender": 1.0, "age": 0.5, "muscle": 0.5, "weight": 0.45, "proportions": 0.62, "height": 0.48,
               "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.85, "caucasian": 0.15, "african": 0.0}},
        skin="young_asian_male.mhmat", brows="eyebrow002.mhclo", hair="short02.mhclo",
        clothes=["male_casualsuit06.mhclo", "shoes04.mhclo"]),
    # the officer: adult (~40), taller and a bit heavier, very short hair, navy uniform shirt + trousers, black shoes
    "officer": dict(
        name="Officer",
        macro={"gender": 1.0, "age": 0.8, "muscle": 0.62, "weight": 0.58, "proportions": 0.7, "height": 0.66,
               "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.05, "caucasian": 0.9, "african": 0.05}},
        skin="middleage_caucasian_male.mhmat", brows="eyebrow001.mhclo", hair="short01.mhclo",
        clothes=["male_casualsuit01.mhclo", "shoes04.mhclo"]),
}

who, out = sys.argv[-2], sys.argv[-1]
C = CAST[who]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

bm = HumanService.create_human(macro_detail_dict=C["macro"])
bm.name = C["name"]
FaceService.load_targets(bm, load_microsoft_visemes=False, load_meta_visemes=False, load_arkit_faceunits=True)
rig = HumanService.add_builtin_rig(bm, "default")
rig.name = C["name"] + ".rig"


def P(name, sub):
    p = AssetService.find_asset_absolute_path(name, asset_subdir=sub)
    assert p, (name, sub)
    return p


HumanService.set_character_skin(P(C["skin"], "skins"), bm, skin_type="ENHANCED_SSS")
HumanService.add_mhclo_asset(P("high-poly.mhclo", "eyes"), bm, asset_type="Eyes", material_type="PROCEDURAL_EYES")
for f, sub, t in [(C["brows"], "eyebrows", "Eyebrows"), ("eyelashes01.mhclo", "eyelashes", "Eyelashes"),
                  ("teeth_base.mhclo", "teeth", "Teeth"), ("tongue01.mhclo", "tongue", "Tongue"),
                  (C["hair"], "hair", "Hair")] + [(c, "clothes", "Clothes") for c in C["clothes"]]:
    HumanService.add_mhclo_asset(P(f, sub), bm, asset_type=t)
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
shoes = [o for o in bpy.data.objects if "shoes" in o.name][0]
e = shoes.evaluated_get(dg)
zmin = min((e.matrix_world @ v.co).z for v in e.to_mesh().vertices)
rig.location.z -= zmin
for o in bpy.data.objects:
    print("OBJ", o.name, o.type, len(o.data.vertices) if o.type == 'MESH' else '',
          [m.type for m in getattr(o, 'modifiers', [])])

import face
face.bake_units(rig)
face.set_expression(rig, "neutral")
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out)
print("BUILT", who, out)
