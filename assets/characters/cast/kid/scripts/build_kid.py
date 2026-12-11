"""Build the cast KID (8-year-old boy, 1.28 m) with MPFB2 (MakeHuman for Blender, CC0).
Real child proportions come from MakeHuman's AGE macro (age 0.131 = 8 years: big head, short limbs,
~6 head-heights); the height macro sets the stature, then a tiny uniform scale lands exactly on 1.28 m.
Body + MPFB 'default' rig with face bones + ARKit face-unit shape keys + face pose units; body bones renamed
to Mixamo names so mocap/mocap.py maps them. Three outfits as separate meshes in their own collections:
  Outfit_tee_jeans   (male_casualsuit04 = tee + jeans, recoloured plain red tee; shoes06 sneakers)
  Outfit_hoodie_jeans(male_casualsuit02 = long-sleeve sweatshirt + jeans, recoloured; shoes02 sneakers)
  Outfit_school      (male_casualsuit03 = collared school shirt + trousers, recoloured; shoes04 black)
Run: ~/bpyenv/bin/python build_kid.py <out.blend>"""
import sys, os, importlib, bpy
import numpy as np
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

TARGET_H = 1.28            # barefoot, soles to top of skull
MACRO = {"gender": 1.0, "age": 0.1312, "muscle": 0.5, "weight": 0.5, "proportions": 0.5, "height": 0.64,
         "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.05, "caucasian": 0.85, "african": 0.10}}
OUTFITS = {
    "tee_jeans": ["male_casualsuit04.mhclo", "shoes06.mhclo"],
    "hoodie_jeans": ["male_casualsuit02.mhclo", "shoes02.mhclo"],
    "school": ["male_casualsuit03.mhclo", "shoes04.mhclo"],
}
HAIR = "short02.mhclo"

out = sys.argv[-1]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

bm = HumanService.create_human(macro_detail_dict=MACRO)
bm.name = "Kid"
FaceService.load_targets(bm, load_microsoft_visemes=False, load_meta_visemes=False, load_arkit_faceunits=True)
rig = HumanService.add_builtin_rig(bm, "default")
rig.name = "Kid.rig"


def P(name, sub):
    p = AssetService.find_asset_absolute_path(name, asset_subdir=sub)
    assert p, (name, sub)
    return p


HumanService.set_character_skin(P("young_caucasian_male.mhmat", "skins"), bm, skin_type="ENHANCED_SSS")
HumanService.add_mhclo_asset(P("high-poly.mhclo", "eyes"), bm, asset_type="Eyes", material_type="PROCEDURAL_EYES")
for f, sub, t in [("eyebrow010.mhclo", "eyebrows", "Eyebrows"), ("eyelashes01.mhclo", "eyelashes", "Eyelashes"),
                  ("teeth_base.mhclo", "teeth", "Teeth"), ("tongue01.mhclo", "tongue", "Tongue"),
                  (HAIR, "hair", "Hair")]:
    HumanService.add_mhclo_asset(P(f, sub), bm, asset_type=t)
before = set(bpy.data.objects)
outfit_objs = {}
for key, items in OUTFITS.items():
    b0 = set(bpy.data.objects)
    for c in items:
        HumanService.add_mhclo_asset(P(c, "clothes"), bm, asset_type="Clothes")
    outfit_objs[key] = [o for o in bpy.data.objects if o not in b0]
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
    if a in rig.data.bones:
        rig.data.bones[a].name = b

# ---- outfits into collections; masks (MPFB delete-group modifiers on the body) named per outfit
for key, objs in outfit_objs.items():
    col = bpy.data.collections.new("Outfit_" + key)
    bpy.context.scene.collection.children.link(col)
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        o["outfit"] = key
for md in bm.modifiers:
    print("BODYMOD", md.type, md.name, getattr(md, "vertex_group", ""))

# ---- exact height: uniform scale of the rig (children follow), then apply the scale on the armature
dg = bpy.context.evaluated_depsgraph_get()


def zr(obj):
    e = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
    c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
    c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
    e.to_mesh_clear()
    return c


# body mesh without helper geometry: MPFB hides helpers with a mask modifier; use the 'body' vertex group if present
for md in bm.modifiers:                     # clothes delete-masks hide the feet: measure the bare body
    if md.type == 'MASK' and md.name.startswith("Delete."):
        md.show_viewport = False
co = zr(bm)
H0 = co[:, 2].max() - co[:, 2].min()
print("HEIGHT before scale", H0)
s = TARGET_H / H0
rig.scale = (s, s, s)
bpy.context.view_layer.update()
co = zr(bm)
rig.location.z -= co[:, 2].min()
bpy.context.view_layer.update()
print("HEIGHT after", zr(bm)[:, 2].max() - zr(bm)[:, 2].min(), "scale", s)
# apply the scale so the rig is at scale 1 (mocap + constraints + face units in true metres)
for c in bpy.context.view_layer.layer_collection.children:
    c.exclude = False
bpy.ops.object.select_all(action='DESELECT')
for o in [rig] + list(rig.children):
    o.hide_set(False); o.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.context.view_layer.update()
print("RIG scale", tuple(rig.scale), "HEIGHT now", zr(bm)[:, 2].max() - zr(bm)[:, 2].min(), zr(bm)[:, 2].min())
for o in bpy.data.objects:
    print("OBJ", o.name, o.type, len(o.data.vertices) if o.type == 'MESH' else '',
          [m.type for m in getattr(o, 'modifiers', [])], [c.name for c in o.users_collection], tuple(o.scale))
for md in bm.modifiers:
    if md.type == 'MASK' and md.name.startswith("Delete."):
        md.show_viewport = True
# floor = shoe soles: all outfits' soles on one level (school shoes lowered to the sneakers' sole), rig raised so
# the soles touch z=0 (mocap foot planting keeps the rest ankle height above the floor)
soles = {o.name: zr(o)[:, 2].min() for o in bpy.data.objects if o.type == 'MESH' and "shoes" in o.name}
low = min(soles.values())
for n, z in soles.items():
    d = low - z
    if abs(d) > 1e-4:
        me = bpy.data.objects[n].data
        keys = me.shape_keys.key_blocks if me.shape_keys else [me]
        for kb in keys:
            dat = kb.data if me.shape_keys else me.vertices
            co = np.empty(len(dat) * 3); dat.foreach_get("co", co); co = co.reshape(-1, 3)
            co[:, 2] += d          # object space == world orientation here (no rotation)
            dat.foreach_set("co", co.ravel())
        me.update()
rig.location.z -= low
bpy.context.view_layer.update()
print("SOLES", {n: round(zr(bpy.data.objects[n])[:, 2].min(), 4) for n in soles}, "body min", zr(bm)[:, 2].min())
# clothes never inside the body: push any cloth vertex closer than CLEAR to the skin out along the skin normal
# (rest pose, masks off; armature off so we work in the bind shape)
from mathutils import Vector
from mathutils.bvhtree import BVHTree
CLEAR = 0.004
for md in bm.modifiers:
    if md.type == 'MASK' and md.name.startswith("Delete."):
        md.show_viewport = False
rig.data.pose_position = 'REST'
bpy.context.view_layer.update()
bc = zr(bm)
e = bm.evaluated_get(bpy.context.evaluated_depsgraph_get()); me_e = e.to_mesh()
tree = BVHTree.FromPolygons([tuple(v) for v in bc], [tuple(p.vertices) for p in me_e.polygons])
e.to_mesh_clear()
for o in bpy.data.objects:
    if o.type != 'MESH' or o.get("outfit") is None:
        continue
    me = o.data
    mw = o.matrix_world; mwi = mw.inverted()
    moved = 0
    keys = list(me.shape_keys.key_blocks) if me.shape_keys else [None]
    base = keys[0].data if keys[0] is not None else me.vertices
    for i, v in enumerate(base):
        w = mw @ v.co
        loc, nrm, _, d = tree.find_nearest(w)
        if loc is None:
            continue
        inside = (w - loc).dot(nrm) < 0
        if inside or d < CLEAR:
            nw = loc + nrm * CLEAR
            dl = (mwi @ nw) - v.co
            for kb in keys:
                dat = kb.data if kb is not None else me.vertices
                dat[i].co += dl
            moved += 1
    me.update()
    print("CLOTHFIT", o.name, "moved", moved)
rig.data.pose_position = 'POSE'
for md in bm.modifiers:
    if md.type == 'MASK' and md.name.startswith("Delete."):
        md.show_viewport = True
import face
face.bake_units(rig)
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("BUILT", out)
