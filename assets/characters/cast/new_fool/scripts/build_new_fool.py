"""Build the New Fool (Russian-video idiot) with MPFB2 = MakeHuman for Blender (CC0):
body shaped like The Fool (long face, big pointed nose, big ears, strong chin, big eyes, long neck, slim build, 1.78 m),
'default' rig (163 bones, face bones + 3-joint fingers) renamed to Mixamo names for mocap/mocap.py,
ARKit face-unit shape keys (faceunits01, CC0) + MakeHuman face pose units, three outfits as separate meshes.
    ~/bpyenv/bin/python build_new_fool.py -- <out.blend>"""
import sys, os, importlib, json, bpy
import addon_utils
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
out = sys.argv[sys.argv.index("--") + 1]


def imp(mod, key):
    for m in list(sys.modules):
        if m.endswith(mod):
            return getattr(importlib.import_module(m), key)
    raise ValueError(mod)


HumanService = imp("mpfb.services.humanservice", "HumanService")
AssetService = imp("mpfb.services.assetservice", "AssetService")
FaceService = imp("mpfb.services.faceservice", "FaceService")
TargetService = imp("mpfb.services.targetservice", "TargetService")

NAME = "NewFool"
MACRO = {"gender": 1.0, "age": 0.5, "muscle": 0.42, "weight": 0.38, "proportions": 0.55, "height": 0.43,
         "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.0, "caucasian": 1.0, "african": 0.0}}
# The Fool's face, in MakeHuman modifier targets (values tuned by comparing renders side by side, see compare.png)
TARGETS = json.load(open(os.environ.get("FOOL_TARGETS", os.path.join(HERE, "fool_targets.json"))))

# outfits: name -> (clothes, shoes). Each outfit is a separate set of meshes; see outfits.py to switch.
OUTFITS = {
    "fool": ["male_casualsuit05.mhclo", "shoes02.mhclo"],     # Fool look-alike: open jacket (light denim) over olive tee, dark grey jeans, tan sneakers
    "tee": ["male_casualsuit04.mhclo", "shoes06.mhclo"],      # olive tee + dark jeans + sneakers (no jacket)
    "guard": ["male_casualsuit01.mhclo", "shoes04.mhclo"],    # museum-guard uniform: grey-blue shirt, dark trousers, black shoes
}

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

bm = HumanService.create_human(macro_detail_dict=MACRO)
bm.name = NAME
for t, v in TARGETS.items():
    p = TargetService.target_full_path(t)
    assert p, t
    kb = TargetService.load_target(bm, p, weight=0.0, name=t)
    kb.slider_max = 3.0; kb.value = float(v)
FaceService.load_targets(bm, load_microsoft_visemes=False, load_meta_visemes=False, load_arkit_faceunits=True)
rig = HumanService.add_builtin_rig(bm, "default")
rig.name = NAME + ".rig"


def P(name, sub):
    p = AssetService.find_asset_absolute_path(name, asset_subdir=sub)
    assert p, (name, sub)
    return p


HumanService.set_character_skin(P("young_caucasian_male.mhmat", "skins"), bm, skin_type="ENHANCED_SSS")
HumanService.add_mhclo_asset(P("high-poly.mhclo", "eyes"), bm, asset_type="Eyes", material_type="PROCEDURAL_EYES")
for f, sub, t in [("eyebrow001.mhclo", "eyebrows", "Eyebrows"), ("eyelashes01.mhclo", "eyelashes", "Eyelashes"),
                  ("teeth_base.mhclo", "teeth", "Teeth"), ("tongue01.mhclo", "tongue", "Tongue"),
                  ("short02.mhclo", "hair", "Hair")]:
    HumanService.add_mhclo_asset(P(f, sub), bm, asset_type=t)
for oname, items in OUTFITS.items():
    for c in items:
        before = set(bpy.data.objects)
        HumanService.add_mhclo_asset(P(c, "clothes"), bm, asset_type="Clothes")
        for o in set(bpy.data.objects) - before:
            o["outfit"] = oname
FaceService.interpolate_targets(bm)
# refit every proxy (eyes, lashes, brows, hair, clothes) to the final mixed shape
ClothesService = imp("mpfb.services.clothesservice", "ClothesService")
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o is not bm and o.parent in (bm, rig):
        try:
            ClothesService.fit_clothes_to_human(o, bm, set_parent=False)
        except Exception as ex:
            print("REFIT FAIL", o.name, ex)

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

# feet on the floor: lowest shoe vertex of the Fool outfit at z = 0
dg = bpy.context.evaluated_depsgraph_get()
shoes = [o for o in bpy.data.objects if o.name.endswith("shoes02")][0]
e = shoes.evaluated_get(dg)
zmin = min((e.matrix_world @ v.co).z for v in e.to_mesh().vertices)
rig.location.z -= zmin
for o in bpy.data.objects:
    print("OBJ", o.name, o.type, len(o.data.vertices) if o.type == 'MESH' else '',
          [m.type for m in getattr(o, 'modifiers', [])], o.get("outfit", ""))
import hair_quiff
hair_quiff.quiff(rig, [o for o in bpy.data.objects if o.name.endswith("short02")][0])
# total height (rest pose): sole to top of hair
dg = bpy.context.evaluated_depsgraph_get()
zs = []
for o in bpy.data.objects:
    if o.type == 'MESH' and (o.name in (NAME,) or o.name.endswith(("short02", "shoes02"))):
        e = o.evaluated_get(dg); me = e.to_mesh()
        zs += [(e.matrix_world @ v.co).z for v in me.vertices]
print("HEIGHT", round(max(zs) - min(zs), 3), "eyes", round((rig.matrix_world @ rig.data.bones["eye.L"].head_local).z, 3))
import face
face.bake_units(rig)
face.set_expression(rig, "neutral")
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out)
print("BUILT", out)
