"""Build cast/friend_man with MPFB2 (MakeHuman for Blender, CC0):
Black adult man ~28, 1.78 m, short curly hair, 3 swappable outfits.
body + 'default' rig (face bones + full finger bones) + ARKit face units + Meta visemes (shape keys),
body bones renamed to Mixamo names for mocap/mocap.py.
Run: ~/bpyenv/bin/python build_friend.py <out.blend> [height_macro]"""
import sys, os, importlib, json, bpy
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
HEIGHT = float(args[1]) if len(args) > 1 else 0.455     # -> 1.78 m barefoot (measured)
NAME = "FriendMan"
MACRO = {"gender": 1.0, "age": 0.53, "muscle": 0.58, "weight": 0.5, "proportions": 0.68, "height": HEIGHT,
         "cupsize": 0.5, "firmness": 0.5, "race": {"african": 0.92, "caucasian": 0.05, "asian": 0.03}}
# outfits: name -> (suit mhclo, shoes mhclo)
OUTFITS = {
    "casual": ("male_casualsuit06.mhclo", "shoes06.mhclo"),     # t-shirt + jeans + sneakers
    "shirt": ("male_casualsuit03.mhclo", "shoes03.mhclo"),      # button shirt + chinos + leather shoes
    "jacket": ("male_casualsuit05.mhclo", "shoes04.mhclo"),     # jacket over shirt + dark jeans + boots
}

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

bm = HumanService.create_human(macro_detail_dict=MACRO)
bm.name = NAME
FaceService.load_targets(bm, load_microsoft_visemes=False, load_meta_visemes=True, load_arkit_faceunits=True)
rig = HumanService.add_builtin_rig(bm, "default")
rig.name = NAME + ".rig"


def P(name, sub):
    p = AssetService.find_asset_absolute_path(name, asset_subdir=sub)
    assert p, (name, sub)
    return p


HumanService.set_character_skin(P("young_african_male.mhmat", "skins"), bm, skin_type="ENHANCED_SSS")
HumanService.add_mhclo_asset(P("high-poly.mhclo", "eyes"), bm, asset_type="Eyes", material_type="PROCEDURAL_EYES")
for f, sub, t in [("eyebrow001.mhclo", "eyebrows", "Eyebrows"), ("eyelashes01.mhclo", "eyelashes", "Eyelashes"),
                  ("teeth_base.mhclo", "teeth", "Teeth"), ("tongue01.mhclo", "tongue", "Tongue"),
                  ("short01.mhclo", "hair", "Hair")]:
    HumanService.add_mhclo_asset(P(f, sub), bm, asset_type=t)
before = set(bpy.data.objects)
outfit_objs = {}
for oname, (suit, shoes) in OUTFITS.items():
    objs = []
    for c in (suit, shoes):
        b0 = set(bpy.data.objects)
        HumanService.add_mhclo_asset(P(c, "clothes"), bm, asset_type="Clothes")
        new = [o for o in bpy.data.objects if o not in b0]
        objs += new
    outfit_objs[oname] = [o.name for o in objs]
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

for o in bpy.data.objects:
    print("OBJ", o.name, o.type, len(o.data.vertices) if o.type == 'MESH' else '',
          [(m.type, m.name, getattr(m, 'vertex_group', '')) for m in getattr(o, 'modifiers', [])])
rig["outfits"] = json.dumps(outfit_objs)
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out)
print("BUILT", out, outfit_objs)
