"""Test A: build the MakeHuman (MPFB 2) man. Run with the bpy venv:
   python -c "import bpy,runpy;runpy.run_path('build_man.py')"
Needs MPFB installed as extension + makehuman_system_assets, faceunits01 in MPFB user data."""
import bpy, importlib, sys, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'makehuman_man.blend')

import addon_utils
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)

def imp(pkg, key):
    for m in list(sys.modules):
        if m.endswith(pkg):
            return getattr(importlib.import_module(m), key)
    raise ValueError(pkg)
HumanService = imp("mpfb.services.humanservice", "HumanService")
TargetService = imp("mpfb.services.targetservice", "TargetService")
AssetService = imp("mpfb.services.assetservice", "AssetService")
FaceService = imp("mpfb.services.faceservice", "FaceService")
HOP = imp("mpfb.entities.objectproperties", "HumanObjectProperties")

bm = HumanService.create_human()
# adult man ~30, normal build
for k, v in dict(gender=1.0, age=0.54, muscle=0.55, weight=0.52, height=0.55,
                 proportions=0.6, african=0.0, asian=0.0, caucasian=1.0).items():
    HOP.set_value(k, v, entity_reference=bm)
TargetService.reapply_macro_details(bm)
rig = HumanService.add_builtin_rig(bm, "default")
def add(sub, f, t):
    p = AssetService.find_asset_absolute_path(f, asset_subdir=sub)
    print("ASSET", sub, f, p)
    return HumanService.add_mhclo_asset(p, bm, asset_type=t)
add("eyes", "high-poly.mhclo", "Eyes")
add("eyebrows", "eyebrow001.mhclo", "Eyebrows")
add("eyelashes", "eyelashes01.mhclo", "Eyelashes")
add("teeth", "teeth_base.mhclo", "Teeth")
add("tongue", "tongue01.mhclo", "Tongue")
add("hair", "short02.mhclo", "Hair")
add("clothes", "male_casualsuit06.mhclo", "Clothes")
add("clothes", "shoes06.mhclo", "Clothes")
skin = AssetService.find_asset_absolute_path("young_caucasian_male.mhmat", asset_subdir="skins")
HumanService.set_character_skin(skin, bm, skin_type="ENHANCED_SSS")
FaceService.load_targets(bm, load_microsoft_visemes=False, load_arkit_faceunits=True)
print("SHAPEKEYS", len(bm.data.shape_keys.key_blocks) if bm.data.shape_keys else 0)
for o in bpy.data.objects: print("OBJ", o.name, o.type, o.parent.name if o.parent else None, [m.type for m in o.modifiers])
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT))
