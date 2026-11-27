"""Test A step 2: look upgrades on the MPFB man (run after build_man.py).
- Margaret Toigo 'light skin male bronze' CC0 skin with MPFB's subsurface skin shader
- plain solid t-shirt (MakeHuman logo removed), eyebrows/eyelashes follow the face shape keys
"""
import bpy, os, sys, importlib, addon_utils, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(HERE, '..', 'makehuman_man.blend')
SHIRT_RGB = (0.50, 0.075, 0.06)          # solid brick-red t-shirt
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(BLEND))
def imp(pkg, key):
    for m in list(sys.modules):
        if m.endswith(pkg):
            return getattr(importlib.import_module(m), key)
HumanService = imp("mpfb.services.humanservice", "HumanService")
AssetService = imp("mpfb.services.assetservice", "AssetService")
body = bpy.data.objects['Human']; rig = bpy.data.objects['Human.rig']

# 1. skin
skin = AssetService.find_asset_absolute_path("toigo_light_skin_male_bronze.mhmat", asset_subdir="skins")
HumanService.set_character_skin(skin, body, skin_type="ENHANCED_SSS")

# 2. t-shirt: solid colour where the texture is the shirt (not blue denim)
from PIL import Image, ImageFilter, ImageDraw
suit = bpy.data.objects['Human.male_casualsuit06']
mat = suit.active_material
tex = [n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and 'diffuse' in n.image.name.lower()][0]
src = bpy.path.abspath(tex.image.filepath)
im = Image.open(src).convert('RGB'); W, H = im.size; arr = np.asarray(im).astype(float) / 255
ao_path = src.replace('_diffuse', '_ao')
ao = np.asarray(Image.open(ao_path).convert('L').resize((W, H))).astype(float) / 255 if os.path.exists(ao_path) else np.ones((H, W))
me = suit.data; uv = me.uv_layers.active.data
mask = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(mask)
for p in me.polygons:
    pts = [(uv[li].uv[0] * W, (1 - uv[li].uv[1]) * H) for li in p.loop_indices]
    cx = int(min(W - 1, max(0, sum(x for x, _ in pts) / len(pts)))); cy = int(min(H - 1, max(0, sum(y for _, y in pts) / len(pts))))
    r, g, b = arr[cy, cx]
    if not (b > r + 0.08):                       # not denim -> shirt
        dr.polygon(pts, fill=255)
mask = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.5))
m = np.asarray(mask).astype(float)[..., None] / 255
shade = (0.55 + 0.45 * ao)[..., None]
new = arr * (1 - m) + np.array(SHIRT_RGB) * shade * m
out = os.path.join(HERE, '..', 'textures'); os.makedirs(out, exist_ok=True)
fn = os.path.abspath(os.path.join(out, 'male_casualsuit06_diffuse_plainred.png'))
Image.fromarray((new * 255).clip(0, 255).astype(np.uint8)).save(fn)
tex.image = bpy.data.images.load(fn)

# 3. eyebrows + eyelashes ride on the face surface (so brow/lid shape keys move them)
for name in ('Human.eyebrow001', 'Human.eyelashes01'):
    o = bpy.data.objects[name]
    for md in list(o.modifiers):
        if md.type == 'ARMATURE':
            o.modifiers.remove(md)
    sd = o.modifiers.new('FollowFace', 'SURFACE_DEFORM'); sd.target = body
    while o.modifiers[0] != sd:
        bpy.ops.object.modifier_move_up({'object': o}, modifier=sd.name) if False else o.modifiers.move(o.modifiers.find(sd.name), 0)
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.surfacedeform_bind(modifier=sd.name)
    print('BOUND', name, sd.is_bound)

# 4. eyes: light-brown iris, glossy cornea
EYE = AssetService.find_asset_absolute_path("brownlight.mhmat", asset_subdir="eyes/materials") or ''
for mt in bpy.data.materials:
    if 'high-poly' in mt.name and mt.use_nodes:
        for n in mt.node_tree.nodes:
            if n.type == 'TEX_IMAGE':
                n.image = bpy.data.images.load(os.path.join(os.path.dirname(EYE), 'brownlight_eye.png'))
            if n.type == 'BSDF_PRINCIPLED':
                n.inputs['Roughness'].default_value = 0.15
                n.inputs['Coat Weight'].default_value = 1.0; n.inputs['Coat Roughness'].default_value = 0.02
# 5. hair: darker brown (multiply the texture colour)
hm = bpy.data.objects['Human.short02'].active_material
nt = hm.node_tree
bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
lk = bsdf.inputs['Base Color'].links[0]
mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs['Fac'].default_value = 1.0
mix.inputs['Color2'].default_value = (0.42, 0.30, 0.22, 1)
nt.links.new(lk.from_socket, mix.inputs['Color1']); nt.links.new(mix.outputs[0], bsdf.inputs['Base Color'])
for o in bpy.data.objects:
    if o.type == 'MESH':
        for md in o.modifiers:
            if md.type == 'SUBSURF': md.levels = 1; md.render_levels = 1
bpy.ops.file.pack_all() if False else None
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(BLEND))
print('SAVED')
