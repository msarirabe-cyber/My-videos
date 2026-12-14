"""One in a million - the set: a sunny town square.
Buildings: elbolillo Buildings.usdz (CC BY, credit in CREDITS.md), 10 buildings that import as a catalog grid in
centimetre-ish units (scale 0.06 -> ground floor about 3.6 m, shop fronts at -Y). They are grouped per building and
placed round the square: north side faces south (-Y), west side faces east, east side faces west. The south side stays
open so the low afternoon sun (om_common.SUN_ELEV 24 deg, toward -Y) is in shot 1; three low buildings sit far off
to the south as a skyline under the sun.
Ground: square paving from the repo's Sidewalk texture (3x3 slabs per tile, 0.6 m slabs).
Layout (metres): square is x -22..22, y -20..22. Jake stands at (0,0) facing -Y (toward the sun)."""
import bpy, math, collections, sys
from mathutils import Vector, Matrix
sys.path.insert(0, '/home/user/My-videos/one_in_a_million_short/scripts')
import om_common as C

USDZ = C.REPO + 'assets/buildings/elbolillo_buildings/Buildings.usdz'
PAVE = C.REPO + 'assets/buildings/skyscraper/textures/Sidewalk.jpeg'
S = 0.06
# building id -> (centre x, centre y, facing yaw deg). yaw 0 = shop front toward -Y.
LAYOUT = {
    '01': (-13.0, 29.0, 0), '00': (8.5, 28.5, 0), '02': (33.0, 30.5, 0),
    '04': (-29.5, 10.0, 90), '05': (-30.5, -9.0, 90),
    '03': (29.0, 9.0, -90), '07': (28.5, -9.5, -90),
    '06': (-24.0, -40.0, 180), '08': (2.0, -42.0, 180), '09': (26.0, -40.0, 180),
}


def _gid(name):
    p = name.split('_')
    if p[0] != 'Building': return None
    return p[1] if p[1].isdigit() else '00'


def buildings():
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=USDZ)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    groups = collections.defaultdict(list)
    for o in new:
        if o.type == 'MESH':
            g = _gid(o.name)
            if g: groups[g].append(o)
    roots = {}
    for g, obs in groups.items():
        vs = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
        cx = (min(v.x for v in vs) + max(v.x for v in vs)) / 2; cy = (min(v.y for v in vs) + max(v.y for v in vs)) / 2
        root = C.link(bpy.data.objects.new(f'bld_{g}', None))
        for o in obs:
            mw = o.matrix_world.copy(); o.parent = None
            o.matrix_world = Matrix.Translation((-cx, -cy, 0)) @ mw
            o.parent = root
        roots[g] = root
    for o in new:                                   # drop the empty hierarchy the file came with
        if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
    for g, root in roots.items():
        x, y, yaw = LAYOUT.get(g, (0, 200, 0))
        root.scale = (S, S, S); root.rotation_euler = (0, 0, math.radians(yaw)); root.location = (x, y, 0)
    bpy.context.view_layer.update()
    return roots


def paving(size=220.0, tile=1.8):
    me = bpy.data.meshes.new('paving'); h = size / 2
    me.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(); n = size / tile
    for li, (u, v) in zip(range(4), ((0, 0), (n, 0), (n, n), (0, n))): uv.data[li].uv = (u, v)
    ob = C.link(bpy.data.objects.new('paving', me))
    m = bpy.data.materials.new('paving'); m.use_nodes = True; nt = m.node_tree
    bs = nt.nodes['Principled BSDF']; tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(PAVE, check_existing=True)
    hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Value'].default_value = 1.05
    nt.links.new(tx.outputs['Color'], hsv.inputs['Color']); nt.links.new(hsv.outputs['Color'], bs.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.25
    nt.links.new(tx.outputs['Color'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], bs.inputs['Normal'])
    bs.inputs['Roughness'].default_value = 0.85
    ob.data.materials.append(m)
    return ob


def build():
    C.sunny_world()
    pav = paving()
    roots = buildings(); use_clean_shops()
    return dict(paving=pav, buildings=roots)


# ---- no words on screen (owner: "no text except subtitles"): shop sign bands painted one flat colour ----
CLEAN = C.REPO + 'one_in_a_million_short/textures/shops_clean/'
# image rows (fractions, top=0) that hold sign lettering. The textures are stored upside down (the file's bottom rows
# are the top of the shop front), so most signs are in the last third of the file.
BANDS = {'default': [(0.68, 1.0)], 'Shops_06': [(0.26, 0.56), (0.68, 1.0)]}
for _k in (10, 11, 12, 13, 23, 24, 25, 26, 28, 30): BANDS[f'Shops_{_k:02d}'] = [(0.595, 1.0)]   # taller signs


def clean_shop_textures():
    """write copies of the Shops_* textures with their sign bands flattened (run once; outputs are committed)"""
    import zipfile, io, os
    import numpy as np
    from PIL import Image
    os.makedirs(CLEAN, exist_ok=True)
    z = zipfile.ZipFile(USDZ)
    for n in z.namelist():
        base = n.split('/')[-1]
        if not (base.startswith('Shops') and 'baseColor' in base): continue
        key = base.replace('_baseColor.jpg', '')
        a = np.asarray(Image.open(io.BytesIO(z.read(n))).convert('RGB')).astype(np.float32)
        h = a.shape[0]
        for f0, f1 in BANDS.get(key, BANDS['default']):
            r0, r1 = int(f0 * h), int(f1 * h)
            band = a[r0:r1]
            col = np.median(band.reshape(-1, 3), axis=0)
            col = col * 0.85 + band.reshape(-1, 3).mean(0) * 0.15
            ramp = np.linspace(1.04, 0.92, r1 - r0)[:, None, None]       # a little shading so it reads as a panel
            a[r0:r1] = np.clip(col[None, None, :] * ramp, 0, 255)
            a[r0:r0 + 2] *= 0.7; a[r1 - 2:r1] *= 0.7                    # thin edges top and bottom
        Image.fromarray(a.astype(np.uint8)).save(CLEAN + key + '.png')


def use_clean_shops():
    for m in bpy.data.materials:
        if not m.name.startswith('Shops') or not m.use_nodes: continue
        for nd in m.node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image and nd.image.name.startswith('Shops'):
                key = m.name.split('.')[0]
                try: nd.image = bpy.data.images.load(CLEAN + key + '.png', check_existing=True)
                except RuntimeError: print('NO CLEAN TEXTURE', key)
