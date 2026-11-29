"""Build lead_man with MPFB2 (MakeHuman for Blender, CC0): body + 'default' rig (face + finger bones)
+ ARKit face-unit shape keys + face pose units, body bones renamed to Mixamo names for mocap/mocap.py,
three swappable outfits (hoodie+jeans, jacket+tee+jeans, tee+jeans), CC0 glasses.
Run: ~/bpyenv/bin/python build_lead.py <out.blend> [height_macro]"""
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

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
out = args[0]
HM = float(args[1]) if len(args) > 1 else 0.562
NAME = "LeadMan"
# young (~25) East-Asian man, slim build, Cool Man look-alike
MACRO = {"gender": 1.0, "age": 0.5, "muscle": 0.47, "weight": 0.40, "proportions": 0.62, "height": HM,
         "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.9, "caucasian": 0.1, "african": 0.0}}
OUTFITS = {   # outfit -> clothes assets (mhclo names)
    "jacket": ["male_casualsuit05"],                      # padded jacket over a tee + trousers (Cool Man parka look)
    "hoodie": ["elvs_hooded_sweat_jacket1", "JEANS"],     # zip hoodie + jeans (jeans = tee suit with the top removed)
    "tee": ["male_casualsuit04"],                         # plain tee + jeans
}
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


HumanService.set_character_skin(P("young_asian_male.mhmat", "skins"), bm, skin_type="ENHANCED_SSS")
HumanService.add_mhclo_asset(P("high-poly.mhclo", "eyes"), bm, asset_type="Eyes", material_type="PROCEDURAL_EYES")
for f, sub, t in [("eyebrow002.mhclo", "eyebrows", "Eyebrows"), ("eyelashes01.mhclo", "eyelashes", "Eyelashes"),
                  ("teeth_base.mhclo", "teeth", "Teeth"), ("tongue01.mhclo", "tongue", "Tongue"),
                  ("short02.mhclo", "hair", "Hair"), ("shoes03.mhclo", "clothes", "Clothes"),
                  ("spamrakuen_tbm_glasses_frames_01.mhclo", "clothes", "Clothes"),
                  ("male_casualsuit05.mhclo", "clothes", "Clothes"), ("male_casualsuit04.mhclo", "clothes", "Clothes"),
                  ("elvs_hooded_sweat_jacket1.mhclo", "clothes", "Clothes")]:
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
          [(m.type, m.name) for m in getattr(o, 'modifiers', [])])
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("BUILT", out)
import numpy as np
dg = bpy.context.evaluated_depsgraph_get()
zt = []
for o in bpy.data.objects:
    if o.type == 'MESH' and ("short02" in o.name or o.name == NAME):
        e = o.evaluated_get(dg); m = e.to_mesh()
        zt.append(max((e.matrix_world @ v.co).z for v in m.vertices)); e.to_mesh_clear()
print("HEIGHT", HM, round(max(zt), 4))
