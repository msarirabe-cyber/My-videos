"""iq30 scenes 3-4 sets: the street (road tiles + Buildings rows on both sides + old apartment building),
a cross street with the stop-sign corner, the highway (modular bridge, lined with buildings), the bank, the empty lot.
Owner (PROMPT.md 2026-12-02): NO BARE ROADS - every road has buildings on BOTH sides."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build34 import *          # noqa
import build, build34

BLD_DIR = A + '/buildings/elbolillo_buildings'
BLD_SCALE = 0.075

# ---------------- Buildings.usdz ----------------
_BLD_CACHE = {}
def _load_buildings_once():
    """import Buildings.usdz once; returns {name: (objs, footprint lo, hi)} with blanked shop signs."""
    if _BLD_CACHE: return _BLD_CACHE
    objs = build._new_objs(lambda: bpy.ops.wm.usd_import(filepath=BLD_DIR + '/Buildings.usdz', import_textures_mode='IMPORT_PACK'))
    blank = {f.split('_baseColor')[0]: f for f in os.listdir(BLD_DIR + '/blank_signs')}
    for o in objs:
        if o.type != 'MESH': continue
        for s in o.material_slots:
            m = s.material
            if not m or not m.node_tree: continue
            for n in m.node_tree.nodes:
                if n.type == 'UVMAP': n.uv_map = o.data.uv_layers[0].name if o.data.uv_layers else ''
                if n.type == 'TEX_IMAGE' and n.image:
                    n.interpolation = 'Closest'
                    key = m.name.split('.')[0]
                    if key.startswith('Shops'):
                        if key not in blank: raise RuntimeError('no blanked texture for ' + key)
                        n.image = bpy.data.images.load(BLD_DIR + '/blank_signs/' + blank[key], check_existing=True)
            for l in list(m.node_tree.links):
                if l.to_socket.name == 'Alpha': m.node_tree.links.remove(l)
    groups = {}
    for o in objs:
        if o.type == 'MESH' and o.parent and o.parent.name.startswith('Building'):
            groups.setdefault(o.parent.name, []).append(o)
    for k, ms in groups.items():
        lo, hi = bbox(ms); _BLD_CACHE[k] = (ms, lo, hi)
    # hide the originals far away; copies are placed with place_building()
    holder = bpy.data.objects.new('BLD_SOURCE', None); bpy.context.scene.collection.objects.link(holder)
    for o in objs:
        if o.parent is None and o is not holder: o.parent = holder
    holder.location = (0, 0, -5000); holder.hide_render = True; bpy.context.view_layer.update()
    for o in objs: o.hide_render = True; o.hide_viewport = True
    return _BLD_CACHE

def building_names(): return sorted(_load_buildings_once().keys())

def building_size(name):
    ms, lo, hi = _load_buildings_once()[name]
    return (hi.x - lo.x) * BLD_SCALE, (hi.y - lo.y) * BLD_SCALE, (hi.z - lo.z) * BLD_SCALE

def place_building(name, front_mid, facing, hue=0.0, val=1.0, tag=''):
    """copy building `name` so the middle of its shop front sits at front_mid (x, y, z=ground) and its shop front
    faces direction `facing` (degrees: 0 = -Y, 90 = +X, -90 = -X, 180 = +Y). hue/val: recolour the upper floors
    (not the shop fronts) so repeated copies don't look copy-pasted. Returns the new mesh objects."""
    src, lo, hi = _load_buildings_once()[name]
    root = bpy.data.objects.new('B_' + name + tag, None); bpy.context.scene.collection.objects.link(root)
    out = []
    c = Vector(((lo.x + hi.x) / 2, lo.y, lo.z))      # shop front faces -Y: front middle at min-y
    for o in src:
        n = o.copy(); n.data = o.data; bpy.context.scene.collection.objects.link(n)
        n.parent = None; n.hide_render = False; n.hide_viewport = False
        mw_src = Matrix.Translation(-c) @ (Matrix.Translation(Vector((0, 0, 5000))) @ o.matrix_world)
        n.matrix_world = mw_src; n.parent = root; n.matrix_parent_inverse = Matrix()
        n.matrix_world = mw_src
        if hue or val != 1.0:
            for s in n.material_slots:
                m = s.material
                if m and not m.name.startswith(('Shops', 'Roof', 'Concrete')):
                    key = '%s_h%.2f_v%.2f' % (m.name, hue, val)
                    nm = bpy.data.materials.get(key)
                    if nm is None:
                        nm = m.copy(); nm.name = key; nt = nm.node_tree
                        b = [x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'][0]
                        if b.inputs['Base Color'].is_linked:
                            src_s = b.inputs['Base Color'].links[0].from_socket
                            hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value = 0.5 + hue; hs.inputs['Value'].default_value = val
                            nt.links.new(src_s, hs.inputs['Color']); nt.links.new(hs.outputs[0], b.inputs['Base Color'])
                    s.link = 'OBJECT'; s.material = nm
        out.append(n)
    # undo the holder offset: o.matrix_world already includes it (z -5000)
    root.scale = (BLD_SCALE,) * 3; root.rotation_euler.z = math.radians(facing); root.location = Vector(front_mid)
    bpy.context.view_layer.update()
    return out

def building_row(start, direction, length, facing, seed=0, gap=(0.0, 1.2), avoid=(), names=None):
    """line one side of a road: buildings shoulder to shoulder along `direction` (unit (dx,dy)) from `start`,
    shop fronts facing `facing`. avoid: list of (from_dist, to_dist) stretches to leave open (cross streets).
    Returns all mesh objects."""
    rnd = random.Random(seed); names = names or building_names(); d = Vector((direction[0], direction[1], 0)).normalized()
    s = 0.0; objs = []; i = 0
    while s < length:
        nm = rnd.choice(names); w = building_size(nm)[0]
        blocked = next(((a, b) for a, b in avoid if s + w > a and s < b), None)
        if blocked: s = blocked[1] + rnd.uniform(*gap) * 0.3; continue
        mid = Vector((start[0], start[1], 0)) + d * (s + w / 2)
        objs += place_building(nm, (mid.x, mid.y, 0.0), facing, hue=rnd.uniform(-0.04, 0.04), val=rnd.uniform(0.85, 1.1), tag='_%d_%d' % (seed, i))
        s += w + rnd.uniform(*gap); i += 1
    return objs

# ---------------- road pieces (low_road tiles) ----------------
ROAD_TILE = {'dashed': 'Plane_001', 'asphalt': 'Plane_002', 'paving': 'Plane_003', 'solid': 'Plane_004', 'crosswalk': 'Plane_005', 'gravel': 'Plane_006', 'patched': 'Plane_Material'}
_ROAD_MATS = {}
def _road_mats():
    if _ROAD_MATS: return _ROAD_MATS
    root, ms = load_road()
    for o in ms:
        for k, v in ROAD_TILE.items():
            if o.name.startswith(v + '_') or (v == 'Plane_Material' and o.name.startswith('Plane_Material')):
                _ROAD_MATS[k] = o.material_slots[0].material
    for m in _ROAD_MATS.values():
        for n in m.node_tree.nodes:
            if n.type == 'UVMAP': n.uv_map = 'UVMap'
    for o in ms: bpy.data.objects.remove(o)
    return _ROAD_MATS

def road_strip(name, kind, center, along, length, width, z=0.0, tile_len=None, rot_uv=False):
    """a flat strip of tile `kind` (repeating texture), centred at center, running along `along` (deg: 0 = +Y)."""
    m = _road_mats()[kind]
    tile_len = tile_len or width * 5.95 / 3.97
    n = max(1, round(length / tile_len))
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    for i in range(n):
        y0 = -length / 2 + i * length / n; y1 = y0 + length / n
        vs = [bm.verts.new(p) for p in ((-width / 2, y0, 0), (width / 2, y0, 0), (width / 2, y1, 0), (-width / 2, y1, 0))]
        f = bm.faces.new(vs)
        for l, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = (u, v)
    o = obj_from_bm(bm, name, m); o.location = (center[0], center[1], z); o.rotation_euler.z = math.radians(-along)
    for p in o.data.polygons: p.use_smooth = False
    return o

def curb(name, center, along, length, height=0.15, width=0.25):
    m = mat('curb_concrete', (0.6, 0.6, 0.58), rough=0.8, img=noise_image('curb_tex', (0.6, 0.6, 0.58), 0.04, 16, 21))
    bm = build34._bev_box((width, length, height), 0.02, 1); bmesh.ops.translate(bm, vec=(0, 0, height / 2), verts=bm.verts)
    o = obj_from_bm(bm, name, m); o.location = (center[0], center[1], 0); o.rotation_euler.z = math.radians(-along)
    return o

def sidewalk(name, center, along, length, width, height=0.15):
    """raised paving slab (top at `height`) with the paving tile on top."""
    m = _road_mats()['paving']
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(width, length, height), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, height / 2), verts=bm.verts)
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops:
            co = l.vert.co; l[uv].uv = ((co.x + co.z) / 3.0, (co.y + co.z) / 3.0)
    o = obj_from_bm(bm, name, m); o.location = (center[0], center[1], 0); o.rotation_euler.z = math.radians(-along)
    for p in o.data.polygons: p.use_smooth = False
    return o

def ground_plane(center, size, z=0.0, kind='asphalt', uv_m=6.0):
    m = _road_mats()[kind]
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size / 2)
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / uv_m, l.vert.co.y / uv_m)
    o = obj_from_bm(bm, 'GROUND', m); o.location = (center[0], center[1], z)
    return o

# ---------------- the street ----------------
ROAD_W = 7.0; WALK_W = 3.6; CURB_H = 0.15
BANK_Y = 108.0; LOT_Y = 100.0; LOT_W = 18.0
STREET_LEN = 150.0           # y from -30 to 120
CROSS_Y = 72.0               # cross street (stop-sign corner) centre
def build_street(seed=1):
    """one-way street along Y (x = 0), sidewalks both sides, building rows both sides (shop fronts face the road),
    the old apartment building at the start (right side, y ~ -8), a cross street at CROSS_Y."""
    y0, y1 = -30.0, -30.0 + STREET_LEN
    objs = []
    ycs = [y0 + (CROSS_Y - ROAD_W / 2 - y0) / 2, CROSS_Y + ROAD_W / 2 + (y1 - CROSS_Y - ROAD_W / 2) / 2]
    lens = [CROSS_Y - ROAD_W / 2 - y0, y1 - CROSS_Y - ROAD_W / 2]
    for k, (yc, L) in enumerate(zip(ycs, lens)):
        objs.append(road_strip('ROAD_%d' % k, 'dashed', (0, yc), 0, L, ROAD_W))
        for sx in (-1, 1):
            objs.append(sidewalk('WALK_%d_%d' % (k, sx), (sx * (ROAD_W / 2 + WALK_W / 2), yc), 0, L - (0 if k == 0 and False else 0), WALK_W))
    # intersection + cross street (along X), crosswalks on the main road at both sides of the junction
    objs.append(road_strip('JUNCTION', 'asphalt', (0, CROSS_Y), 0, ROAD_W, ROAD_W, z=-0.001))
    for sx in (-1, 1):
        objs.append(road_strip('CROSS_%d' % sx, 'dashed', (sx * (ROAD_W / 2 + 40 / 2), CROSS_Y), 90, 40, ROAD_W))
        for sy in (-1, 1):
            objs.append(sidewalk('CWALK_%d_%d' % (sx, sy), (sx * (ROAD_W / 2 + WALK_W + 40 / 2 - WALK_W / 2 + 0.0), CROSS_Y + sy * (ROAD_W / 2 + WALK_W / 2)), 90, 40 - WALK_W, WALK_W))
        objs.append(road_strip('ZEBRA_%d' % sx, 'crosswalk', (0, CROSS_Y + sx * (ROAD_W / 2 + 1.6)), 90, ROAD_W, 3.0, z=0.002, tile_len=ROAD_W))
    # corner squares of sidewalk
    for sx in (-1, 1):
        for sy in (-1, 1):
            objs.append(sidewalk('CORNER_%d_%d' % (sx, sy), (sx * (ROAD_W / 2 + WALK_W / 2), CROSS_Y + sy * (ROAD_W / 2 + WALK_W / 2)), 0, WALK_W, WALK_W))
    # ground under everything (beyond the buildings)
    objs.append(ground_plane((0, 45), 400, -0.02))
    # building rows: fronts at x = +-(ROAD_W/2 + WALK_W); left side faces +X, right side faces -X
    fx = ROAD_W / 2 + WALK_W
    open_ = [(CROSS_Y - ROAD_W / 2 - WALK_W - y0 - 0.5, CROSS_Y + ROAD_W / 2 + WALK_W - y0 + 0.5)]
    bl = building_row((-fx, y0), (0, 1), STREET_LEN, 90, seed=seed, avoid=open_ + [(BANK_Y - 7.5 - y0, BANK_Y + 7.5 - y0)])
    # right side: the old apartment building where he starts (y -26..6), then the Buildings rows
    apt_root, apt = build.load_set('street')
    for o in [o for o in apt if o.material_slots and o.material_slots[0].material and o.material_slots[0].material.name.startswith('Ground')]:
        apt.remove(o); bpy.data.objects.remove(o)        # drop its own lawn plate; it stands on our sidewalk
    alo, ahi = bbox(apt)
    # its door faces -Y in the source: turn it to face -X and put its front on the building line
    apt_root.rotation_euler.z = math.radians(-90); bpy.context.view_layer.update()
    alo, ahi = bbox(apt); apt_root.location += Vector((fx - alo.x, -24 - alo.y, CURB_H - alo.z)); bpy.context.view_layer.update()
    alo, ahi = bbox(apt)
    s0 = ahi.y + 0.6
    br = building_row((fx, s0), (0, 1), y1 - s0, -90, seed=seed + 7, avoid=[(a - (s0 - y0), b - (s0 - y0)) for a, b in open_] + [(LOT_Y - LOT_W / 2 - s0, LOT_Y + LOT_W / 2 - s0)])
    br += building_row((fx, y0), (0, 1), -24 - y0 - 0.5, -90, seed=seed + 3)
    # cross street building rows (both sides, both directions from the corner)
    cr = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            start = (sx * (fx + 0.5), CROSS_Y + sy * fx)
            cr += building_row(start, (sx, 0), 36, 180 if sy > 0 else 0, seed=seed + 20 + sx * 3 + sy)
    return {'ground': objs, 'buildings': bl + br + cr, 'apt': apt, 'apt_root': apt_root, 'front_x': fx}

# ---------------- the highway ----------------
HW_XY, HW_Z = 5.5, 1.4          # bridge piece: 1.8 m carriageways -> 10 m (3 lanes x 3.3 m); barriers ~1 m
def build_highway(pieces=3, seed=40):
    """straight dual carriageway along +Y (centre x = 0, deck at z = 0), 110 m per piece,
    service strips + building rows on both sides (owner: no bare roads)."""
    src = [o for o in load_bridge()]
    keep = [o for o in src if o.name == 'Plane.001'][0]
    for o in src:
        if o is not keep: bpy.data.objects.remove(o)
    mw = keep.matrix_world.copy(); keep.data.transform(mw); keep.matrix_world = Matrix()
    # centre: x 0.52..20.52 (length), y 10.69..14.61 (width), deck z ~ -0.01
    keep.data.transform(Matrix.Translation((-10.52, -12.65, 0.01)))
    keep.data.transform(Matrix.Diagonal((HW_XY, HW_XY, HW_Z, 1)))
    keep.data.transform(Matrix.Rotation(math.radians(90), 4, 'Z'))      # run along +Y
    for m in keep.data.materials:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE': n.interpolation = 'Closest'
    L = 20.0 * HW_XY; W = 3.92 * HW_XY
    deck = [keep]; keep.name = 'HIGHWAY_0'; keep.location = (0, 0, 0)
    for i in range(1, pieces):
        c = keep.copy(); c.name = 'HIGHWAY_%d' % i; bpy.context.scene.collection.objects.link(c); c.location = (0, i * L, 0); deck.append(c)
    y0, y1 = -L / 2, -L / 2 + pieces * L
    g = [ground_plane((0, (y0 + y1) / 2), 600, -0.02, 'gravel', 4.0)]
    fx = W / 2 + 6.0
    for sx in (-1, 1):
        g.append(sidewalk('HW_WALK_%d' % sx, (sx * (W / 2 + 3.0), (y0 + y1) / 2), 0, y1 - y0, 6.0, 0.12))
    b = building_row((-fx, y0), (0, 1), y1 - y0, 90, seed=seed) + building_row((fx, y0), (0, 1), y1 - y0, -90, seed=seed + 1)
    return {'deck': deck, 'ground': g, 'buildings': b, 'lane_x': (W / 4 * 0.98, -W / 4 * 0.98), 'width': W, 'y': (y0, y1)}

# ---------------- bank + empty lot (both on the main street) ----------------
def place_bank(street, y=BANK_Y):
    """the low poly bank on the LEFT side of the street (front faces +X = the road), its sign letters removed;
    its own far plaza, fences and outer planters are dropped so it sits in the building row on our sidewalk."""
    objs = load_bank()
    keep = []
    for o in objs:
        if o.name.startswith('Cube.0') or o.name in ('Plane', 'Plane.001', 'Plane.002') or o.name.startswith(('cespugli.00', 'piante.00')):
            bpy.data.objects.remove(o); continue
        keep.append(o)
    steps = [o for o in keep if o.name.startswith('GRADINI')]
    lo, hi = bbox(steps)                                   # the front of the steps sits on the building line
    root = bpy.data.objects.new('BANK', None); bpy.context.scene.collection.objects.link(root)
    for o in keep: o.parent = root
    root.location = (-street['front_x'] - hi.x, y - (lo.y + hi.y) / 2, CURB_H - lo.z)
    bpy.context.view_layer.update()
    return keep

def lot_ground(center, size, seed=5):
    """trampled-earth lot patch with tall PS1 grass (built: no grass model in assets/Poly Haven fits the PS1 look)."""
    img = noise_image('dirt_tex', (0.36, 0.29, 0.2), 0.05, 32, 31)
    m = mat('lot_dirt', (0.36, 0.29, 0.2), rough=0.95, img=img)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=(size[0], size[1], 1), verts=bm.verts)
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / 3, l.vert.co.y / 3)
    o = obj_from_bm(bm, 'LOT_DIRT', m); o.location = (center[0], center[1], 0.005)
    return o
