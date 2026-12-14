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
    '06': (-10.0, -50.0, 180), '08': (62.0, -46.0, 180), '09': (-48.0, -36.0, 180),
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
    south_row(roots)
    town(roots)
    street()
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


# ------------------------------------------------------------------ street furniture (owner: "the city looks too basic")
# street lamps, trees in concrete planters, a road along the open south side with kerbs, lane paint and parked cars,
# and the Manhattan skyline far off behind the north buildings. Models: Poly Haven street_lamp_01 / pachira_aquatica_01
# (copies kept in panther_short/set/ph, CC0), lowpoly cars (Wardster, CC BY), Police car (SpatialNeglect, CC BY),
# New York City. Manhattan (truekit, CC BY). Planters, kerbs and lane paint are small props built here.
PH = C.REPO + 'panther_short/set/ph'
_cache = {}


def _imp(fn, path):
    before = set(bpy.data.objects); fn(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def _bounds(objs):
    bpy.context.view_layer.update()
    vs = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    return (Vector([min(v[i] for v in vs) for i in range(3)]), Vector([max(v[i] for v in vs) for i in range(3)]))


def place(name, at, rot=0.0, s=1.0, pick=None):
    """a copy of a Poly Haven model's meshes (linked mesh data); pick = the object names to keep, re-centred"""
    if name not in _cache:
        objs = _imp(bpy.ops.import_scene.gltf, f'{PH}/{name}/{name}.gltf')
        for o in objs: o.hide_render = True; o.hide_viewport = True
        _cache[name] = objs
    src = [o for o in _cache[name] if o.type == 'MESH' and (pick is None or o.name in pick)]
    lo, hi = _bounds(src); cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    e = C.link(bpy.data.objects.new(f'{name}_inst', None))
    for o in src:
        c = o.copy(); C.link(c); c.hide_render = False; c.hide_viewport = False
        c.matrix_world = Matrix.Translation((-cx, -cy, -lo.z if pick else 0)) @ o.matrix_world
        c.parent = e
    e.location = at; e.rotation_euler[2] = rot; e.scale = (s, s, s)
    return e


def _mat(name, rgb, rough=0.8, noise=0.0, scale=40.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    if noise:
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 8
        cr = nt.nodes.new('ShaderNodeValToRGB')
        cr.color_ramp.elements[0].color = (*[c * (1 - noise) for c in rgb], 1); cr.color_ramp.elements[1].color = (*[min(1, c * (1 + noise)) for c in rgb], 1)
        nt.links.new(nz.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.2
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def _box(name, size, at, mat, bevel=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=at); o = bpy.context.active_object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(scale=True)
    bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = bevel; bv.segments = 3
    o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    return o


LAMPS = [(x, y) for x in (-21.0, 21.0) for y in (-14.0, -6.0, 2.0, 10.0, 18.0)] + [(x, 21.3) for x in (-14.0, -6.0, 6.0, 14.0)] + \
        [(x, -16.6) for x in (-30.0, -16.0, 16.0, 30.0)]
TREES = [(x, -13.4) for x in (-15.0, -9.0, 9.0, 15.0)] + [(-5.2, -15.2), (4.6, -15.2)] + [(x, y) for x in (-21.0, 21.0) for y in (-10.0, 6.0, 14.0)]


def street():
    concrete = _mat('planter_concrete', (0.46, 0.45, 0.42), 0.9, noise=0.18, scale=25.0)
    soil = _mat('planter_soil', (0.10, 0.07, 0.05), 1.0, noise=0.35, scale=120.0)
    for i, (x, y) in enumerate(LAMPS):
        place('street_lamp_01', (x, y, 0.0), rot=math.radians(90 if abs(x) > 20 and y > -16 else 0))
    picks = [('pachira_aquatica_01_bark_' + k, 'pachira_aquatica_01_leaves_' + k) for k in 'abcd']
    for i, (x, y) in enumerate(TREES):
        _box(f'planter_{i}', (1.5, 1.5, 0.55), (x, y, 0.275), concrete, 0.05)
        _box(f'planter_soil_{i}', (1.32, 1.32, 0.04), (x, y, 0.52), soil, 0.005)
        place('pachira_aquatica_01', (x, y, 0.5), rot=math.radians(37 * i), s=2.8, pick=list(picks[i % 4]))
    road()
    cars()
    # skyline()   # off: from space and the dive it showed as a black block on the Earth and a broken panel in the sky


def road(y0=-27.5, y1=-18.6, x0=-90.0, x1=90.0):
    asphalt = _mat('asphalt', (0.07, 0.07, 0.075), 0.75, noise=0.4, scale=60.0)
    kerb = _mat('kerb', (0.55, 0.54, 0.51), 0.85, noise=0.12, scale=20.0)
    paint = _mat('lane_paint', (0.85, 0.85, 0.82), 0.6)
    me = bpy.data.meshes.new('road'); me.from_pydata([(x0, y0, 0.004), (x1, y0, 0.004), (x1, y1, 0.004), (x0, y1, 0.004)], [], [(0, 1, 2, 3)])
    r = C.link(bpy.data.objects.new('road', me)); r.data.materials.append(asphalt)
    for y in (y1, y0):
        _box(f'kerb_{y}', (x1 - x0, 0.3, 0.16), (0, y, 0.08), kerb, 0.03)
    ym = (y0 + y1) / 2; x = x0 + 2
    while x < x1 - 2:
        p = bpy.data.meshes.new('lane'); p.from_pydata([(x, ym - 0.07, 0.008), (x + 3, ym - 0.07, 0.008), (x + 3, ym + 0.07, 0.008), (x, ym + 0.07, 0.008)], [], [(0, 1, 2, 3)])
        o = C.link(bpy.data.objects.new('lane', p)); o.data.materials.append(paint); x += 7.0


CAR_COLS = [(0.55, 0.05, 0.05), (0.05, 0.16, 0.42), (0.75, 0.74, 0.70), (0.10, 0.30, 0.18)]


def cars():
    objs = _imp(bpy.ops.import_scene.fbx, C.REPO + 'assets/vehicles/lowpoly_cars/source/characters.fbx')
    ms = [o for o in objs if o.type == 'MESH']
    for o in objs:
        if o.type != 'MESH': o.hide_render = True
    spots = [(-24.0, -20.2, 90), (-8.5, -20.2, 90), (12.0, -20.2, 90), (27.0, -20.2, 90), (-36.0, -20.2, 90)]
    for i, (x, y, yaw) in enumerate(spots):
        src = ms[i % len(ms)]
        c = src.copy(); c.data = src.data.copy(); C.link(c)
        lo, hi = _bounds([src]); cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
        long_ = max(hi.x - lo.x, hi.y - lo.y); s = 4.4 / long_
        c.parent = None
        c.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(yaw if (hi.y - lo.y) > (hi.x - lo.x) else 0), 4, 'Z') \
            @ Matrix.Scale(s, 4) @ Matrix.Translation((-cx, -cy, -lo.z)) @ src.matrix_world
    for o in ms: o.hide_render = True; o.hide_viewport = True
    _relink(C.REPO + 'assets/vehicles/lowpoly_cars/textures')
    pol = _imp(bpy.ops.wm.usd_import, C.REPO + 'assets/vehicles/police_car_modern/Police_car.usdz')
    body = [o for o in pol if o.type == 'MESH']
    lo, hi = _bounds(body); s = 5.1 / max(hi.x - lo.x, hi.y - lo.y)
    e = C.link(bpy.data.objects.new('police_car', None))
    for o in pol:
        if o.parent is None: o.parent = e
    e.matrix_world = Matrix.Translation((2.0, -25.8, 0)) @ Matrix.Rotation(math.radians(90), 4, 'Z') @ Matrix.Scale(s, 4) @ \
        Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))


def skyline():
    objs = _imp(bpy.ops.import_scene.gltf, C.REPO + 'assets/buildings/nyc_manhattan/scene.gltf')
    lo, hi = _bounds(objs); s = 110.0
    e = C.link(bpy.data.objects.new('skyline', None))
    for o in objs:
        if o.parent is None: o.parent = e
    e.matrix_world = Matrix.Translation((0, 760, 0)) @ Matrix.Scale(s, 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))


# copies of three north buildings across the road on the south side, fronts facing the square. The gap between
# x -18.5 and -1.5 is left open on purpose: it is the sun's line from Jake (shot 1 sees the sun over low buildings).
SOUTH = [('01', -30.0, -36.2), ('00', 8.0, -36.2), ('02', 34.0, -36.8)]


def south_row(roots):
    for g, x, y in SOUTH:
        src = roots[g]; e = C.link(bpy.data.objects.new(f'bld_{g}_south', None))
        for o in src.children:
            c = o.copy(); C.link(c); c.parent = e; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        e.scale = src.scale; e.rotation_euler = (0, 0, math.radians(180)); e.location = (x, y, 0)


def town(roots, step=34.0, reach=300.0, seed=3):
    """blocks of the same buildings all round the square, so on the way down from space the square sits in a town
    (not a set on a plate). The square, the road and the south row stay clear, and so does the low sun's line."""
    import random
    rnd = random.Random(seed); keys = sorted(roots)
    sd = C.sun_dir(); az = math.atan2(sd.y, sd.x)
    n = 0; k = int(reach // step)
    for i in range(-k, k + 1):
        for j in range(-k, k + 1):
            x = i * step + rnd.uniform(-3, 3); y = j * step + rnd.uniform(-3, 3)
            if -64 < x < 64 and -60 < y < 54: continue
            a = math.atan2(y + 5.0, x)
            if abs((a - az + math.pi) % (2 * math.pi) - math.pi) < math.radians(22): continue
            src = roots[rnd.choice(keys)]; e = C.link(bpy.data.objects.new(f'town_{n}', None))
            for o in src.children:
                c = o.copy(); C.link(c); c.parent = e; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
            e.scale = src.scale; e.rotation_euler = (0, 0, math.radians(90 * rnd.randrange(4)))
            # off the 220 m paving the ground is the small Earth (radius 2500, top at -0.6): sit on its curve, base a
            # little into it so nothing hovers
            z = 0.0 if max(abs(x), abs(y)) < 100 else -0.6 - (x * x + y * y) / (2 * 2500.0) - 0.4
            e.location = (x, y, z)
            n += 1
    print('TOWN buildings', n)


def _relink(folder):
    """images whose file is missing (the FBX's own paths) are pointed at the same file name in `folder`"""
    import os
    files = {f.lower(): os.path.join(folder, f) for f in os.listdir(folder)}
    for im in bpy.data.images:
        if im.filepath and not os.path.exists(bpy.path.abspath(im.filepath)):
            k = os.path.basename(im.filepath.replace('\\', '/')).lower()
            if k in files: im.filepath = files[k]; im.reload(); print('RELINK', im.name, '->', files[k])
