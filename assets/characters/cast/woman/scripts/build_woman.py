"""Build cast/woman with MPFB2 (MakeHuman for Blender, CC0): ~30-year-old woman, 1.66 m, shoulder-length brown bob.
body + 'default' rig with face bones + ARKit face-unit shape keys + face pose units, body bones renamed to Mixamo
names for mocap/mocap.py, three swappable outfits (each a separate clothes mesh + shoes, own body-mask modifier).
Run: ~/bpyenv/bin/python build_woman.py <out.blend> [height_macro]"""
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

out = sys.argv[-2] if sys.argv[-1].replace(".", "").isdigit() else sys.argv[-1]
HM = float(sys.argv[-1]) if sys.argv[-1].replace(".", "").isdigit() else 0.54

# age 0.5 = 25 y, 1.0 = 90 y in MakeHuman -> 30 y ~ 0.54
MACRO = {"gender": 0.0, "age": 0.54, "muscle": 0.5, "weight": 0.5, "proportions": 0.65, "height": HM,
         "cupsize": 0.5, "firmness": 0.55, "race": {"asian": 0.05, "caucasian": 0.9, "african": 0.05}}
# outfits: name -> clothes .mhclo list (each becomes its own mesh; only one outfit visible at a time)
OUTFITS = {
    "casual": ["female_casualsuit01.mhclo", "shoes05.mhclo"],      # plain tee + jeans + sneakers
    "work": ["male_casualsuit01.mhclo", "shoes04.mhclo"],          # button blouse + trousers + flat shoes
    "jacket": ["male_casualsuit05.mhclo", "shoes03.mhclo"],        # casual jacket over a tee + jeans + ankle boots
}

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

bm = HumanService.create_human(macro_detail_dict=MACRO)
bm.name = "Woman"
FaceService.load_targets(bm, load_microsoft_visemes=False, load_meta_visemes=False, load_arkit_faceunits=True)
rig = HumanService.add_builtin_rig(bm, "default")
rig.name = "Woman.rig"


def P(name, sub):
    p = AssetService.find_asset_absolute_path(name, asset_subdir=sub)
    assert p, (name, sub)
    return p


HumanService.set_character_skin(P("young_caucasian_female.mhmat", "skins"), bm, skin_type="ENHANCED_SSS")
HumanService.add_mhclo_asset(P("high-poly.mhclo", "eyes"), bm, asset_type="Eyes", material_type="PROCEDURAL_EYES")
for f, sub, t in [("eyebrow010.mhclo", "eyebrows", "Eyebrows"), ("eyelashes02.mhclo", "eyelashes", "Eyelashes"),
                  ("teeth_base.mhclo", "teeth", "Teeth"), ("tongue01.mhclo", "tongue", "Tongue"),
                  (os.environ.get("WOMAN_HAIR", "long01") + ".mhclo", "hair", "Hair")]:
    try:
        HumanService.add_mhclo_asset(P(f, sub), bm, asset_type=t)
    except AssertionError:
        HumanService.add_mhclo_asset(P(f.replace("02", "01"), sub), bm, asset_type=t)

# outfits: remember which objects / masks each one adds
outfit_objs, outfit_masks = {}, {}
for name, files in OUTFITS.items():
    for f in files:
        before_o = set(bpy.data.objects)
        before_m = {m.name for m in bm.modifiers}
        HumanService.add_mhclo_asset(P(f, "clothes"), bm, asset_type="Clothes")
        new = [o for o in bpy.data.objects if o not in before_o]
        outfit_objs.setdefault(name, []).extend(o.name for o in new)
        outfit_masks.setdefault(name, []).extend(m.name for m in bm.modifiers if m.name not in before_m)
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

# outfit bookkeeping on the rig (outfits.py set_outfit uses it)
import json
rig["outfits"] = json.dumps({"objects": outfit_objs, "masks": outfit_masks})
dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    print("OBJ", o.name, o.type, len(o.data.vertices) if o.type == 'MESH' else '',
          [(m.type, m.name) for m in getattr(o, 'modifiers', [])])
print("OUTFITS", rig["outfits"])
import outfits
outfits.set_outfit(rig, "casual")
bpy.context.view_layer.update()
shoes = [o for o in bpy.data.objects if "shoes05" in o.name][0]
e = shoes.evaluated_get(bpy.context.evaluated_depsgraph_get())
zmin = min((e.matrix_world @ v.co).z for v in e.to_mesh().vertices)
rig.location.z -= zmin
bpy.context.view_layer.update()

hair = [o for o in bpy.data.objects if o.name.startswith("Woman.long01")]
if hair:
    import trim_hair
    print("TRIM removed", trim_hair.trim(hair[0], rig))
import face
face.bake_units(rig)
face.set_expression(rig, "neutral")
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("BUILT", out)
