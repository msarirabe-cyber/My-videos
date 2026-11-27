"""Build the MakeHuman (MPFB2) test man: adult male ~30, normal build, white tee + jeans,
short hair, 'default' rig (with face bones) + ARKit face-unit shape keys.
Run: ~/bvenv/bin/python build_man.py <out.blend>   (MPFB installed as bl_ext.user_default.mpfb)"""
import sys, os, importlib, bpy
import addon_utils
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)

def imp(mod, key):
    for m in list(sys.modules):
        if m.endswith(mod):
            return getattr(importlib.import_module(m), key)
    raise ValueError(mod)
HumanService = imp("mpfb.services.humanservice", "HumanService")
AssetService = imp("mpfb.services.assetservice", "AssetService")
FaceService = imp("mpfb.services.faceservice", "FaceService")
ObjectService = imp("mpfb.services.objectservice", "ObjectService")

out = sys.argv[-1]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

macro = {"gender": 1.0, "age": 0.58,   # 0.5 = 25 y, 1.0 = 90 y; 0.58 reads as ~30 on this face
         "muscle": 0.56, "weight": 0.52, "proportions": 0.65, "height": 0.55,
         "cupsize": 0.5, "firmness": 0.5,
         "race": {"asian": 0.1, "caucasian": 0.8, "african": 0.1}}
bm = HumanService.create_human(macro_detail_dict=macro)
bm.name = "MH_Man"

# ARKit face units (faceunits01 pack, CC0) as shape keys !ex-*
FaceService.load_targets(bm, load_microsoft_visemes=False, load_meta_visemes=False, load_arkit_faceunits=True)

rig = HumanService.add_builtin_rig(bm, "default")
rig.name = "MH_Man.rig"

def P(name, sub):
    p = AssetService.find_asset_absolute_path(name, asset_subdir=sub)
    assert p, (name, sub)
    return p

HumanService.set_character_skin(P("young_caucasian_male.mhmat", "skins"), bm, skin_type="ENHANCED_SSS")
HumanService.add_mhclo_asset(P("high-poly.mhclo", "eyes"), bm, asset_type="Eyes", material_type="PROCEDURAL_EYES")
for f, sub, t in [("eyebrow001.mhclo", "eyebrows", "Eyebrows"), ("eyelashes01.mhclo", "eyelashes", "Eyelashes"),
                  ("teeth_base.mhclo", "teeth", "Teeth"), ("tongue01.mhclo", "tongue", "Tongue"),
                  ("short02.mhclo", "hair", "Hair"),
                  ("male_casualsuit06.mhclo", "clothes", "Clothes"), ("shoes06.mhclo", "clothes", "Clothes")]:
    HumanService.add_mhclo_asset(P(f, sub), bm, asset_type=t)

# copy the face-unit shape keys onto the eyebrows/eyelashes etc. so they follow expressions
FaceService.interpolate_targets(bm)

for o in bpy.data.objects:
    print("OBJ", o.name, o.type, len(o.data.vertices) if o.type == 'MESH' else '',
          [m.type for m in getattr(o, 'modifiers', [])],
          len(o.data.shape_keys.key_blocks) if o.type == 'MESH' and o.data.shape_keys else 0)
print("BONES", len(rig.data.bones))
bpy.ops.wm.save_as_mainfile(filepath=out)

# ---- rename body bones to Mixamo-style names so mocap/mocap.py maps them ----
# (face bones keep their MakeHuman names; the face pose units use them)
REN = {"root": "Hips", "spine05": "Spine", "spine03": "Spine1", "spine01": "Spine2",
       "neck01": "Neck", "head": "Head"}
for s, S in (("L", "Left"), ("R", "Right")):
    REN.update({f"clavicle.{s}": f"{S}Shoulder", f"upperarm01.{s}": f"{S}Arm",
                f"lowerarm01.{s}": f"{S}ForeArm", f"wrist.{s}": f"{S}Hand",
                f"upperleg01.{s}": f"{S}UpLeg", f"lowerleg01.{s}": f"{S}Leg", f"foot.{s}": f"{S}Foot"})
    for n, F in ((1, "Thumb"), (2, "Index"), (3, "Middle"), (4, "Ring"), (5, "Pinky")):
        for k in (1, 2, 3):
            REN[f"finger{n}-{k}.{s}"] = f"{S}Hand{F}{k}"
for a, b in REN.items():
    rig.data.bones[a].name = b          # Blender renames the vertex groups too
for o in bpy.data.objects:
    if o.type == 'MESH' and o.parent == rig:
        miss = [b for b in REN.values() if b in rig.data.bones and o.name == "MH_Man" and b not in o.vertex_groups and b != "Hips"]
        if miss: print("WARN vgroups missing", o.name, miss[:5])
# shoe soles sit below the body's feet: lift the whole character so they rest on z=0
dg = bpy.context.evaluated_depsgraph_get()
shoes = [o for o in bpy.data.objects if "shoes" in o.name][0]
e = shoes.evaluated_get(dg)
zmin = min((e.matrix_world @ v.co).z for v in e.to_mesh().vertices)
rig.location.z -= zmin
print("LIFT", -zmin)
bpy.ops.wm.save_as_mainfile(filepath=out)
print("RENAMED", len(REN))

# face pose units -> local rotations of this rig's face bones (face/face_units.json)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import face
face.bake_units(rig)
face.set_expression(rig, "neutral")
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out)
print("FACE UNITS BAKED")
