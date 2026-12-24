"""ring_finger_short - the backdrop: a sunny suburban street (NEW for this Short; the earlier 1 in N Shorts used the
town square). Repo models only:
  houses   "Suburban House" (mbuannoart) and "Suburban shabby house low poly" (Simlion), CC BY 4.0, along both sides
  trees    "Pine Forest" (fangzhangmnm, CC BY 4.0) behind the houses; Poly Haven shrubs and street lamps (CC0)
  street   asphalt road with kerbs, sidewalks, lane paint, grass lawns (materials only, flat surfaces)
  table    a tall wooden garden table (a small prop built here: bevelled planks, wood grain) for the ring finger hand
The cast stands in a line on the front lawn (y = Y0), facing the camera (-Y, the low sun behind the camera); the crowd
fills the road and the lawn behind them."""
import bpy, math, os, sys
from mathutils import Vector, Matrix
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'one_in_a_million_short/scripts']
import om_common as C, om_set
PH = REPO + 'panther_short/set/ph'
om_set.PH = PH
ROAD = (1.0, 9.0)                # y range of the asphalt
FAR_Y, NEAR_Y = 31.0, -27.0      # house front lines


def _imp(fn, path, **kw):
    before = set(bpy.data.objects); fn(filepath=path, **kw)
    return [o for o in bpy.data.objects if o not in before]


def _bounds(objs):
    bpy.context.view_layer.update()
    vs = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    return (Vector([min(v[i] for v in vs) for i in range(3)]), Vector([max(v[i] for v in vs) for i in range(3)]))


def _proto(name, path, fn, size_x=None, scale=None, ground=True, keep=None):
    """import once into a hidden collection, re-centred on its base (x, y centre, lowest point at z=0 unless the model
    has a basement under its floor), scaled so its width is size_x; returns the collection to instance"""
    objs = _imp(fn, path)
    if keep:
        for o in [o for o in objs if o.type == 'MESH' and not o.name.startswith(keep)]:
            objs.remove(o); bpy.data.objects.remove(o)
    coll = bpy.data.collections.new(name)
    lo, hi = _bounds(objs); cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    s = scale or (size_x / (hi.x - lo.x))
    root = bpy.data.objects.new(name + '_root', None)
    for o in objs:
        for c in list(o.users_collection): c.objects.unlink(o)
        coll.objects.link(o)
        if o.parent is None: o.parent = root
    coll.objects.link(root)
    root.matrix_world = Matrix.Scale(s, 4) @ Matrix.Translation((-cx, -cy, -lo.z if ground else 0))
    print('PROTO', name, 'size', [round((hi[i] - lo[i]) * s, 2) for i in range(3)], flush=True)
    return coll


def _inst(coll, at, yaw, name):
    e = bpy.data.objects.new(name, None); e.instance_type = 'COLLECTION'; e.instance_collection = coll
    e.location = at; e.rotation_euler = (0, 0, yaw); C.link(e); return e


def _plane(name, x0, x1, y0, y1, z, mat):
    me = bpy.data.meshes.new(name); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    o = C.link(bpy.data.objects.new(name, me)); o.data.materials.append(mat); return o


def grass_mat():
    m = bpy.data.materials.new('lawn'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = 0.92
    tc = N.new('ShaderNodeTexCoord')
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 0.35; n1.inputs['Detail'].default_value = 6
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 140.0; n2.inputs['Detail'].default_value = 3
    for n in (n1, n2): L.new(tc.outputs['Object'], n.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.055, 0.15, 0.03, 1); cr.color_ramp.elements[1].color = (0.16, 0.30, 0.06, 1)
    mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 0.55
    L.new(n1.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], mx.inputs[1]); L.new(n2.outputs['Color'], mx.inputs[2])
    L.new(mx.outputs['Color'], b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.01
    L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def street(x0=-140.0, x1=140.0):
    asphalt = om_set._mat('rf_asphalt', (0.085, 0.085, 0.09), 0.8, noise=0.4, scale=60.0)
    walk = om_set._mat('rf_sidewalk', (0.50, 0.49, 0.46), 0.85, noise=0.15, scale=18.0)
    kerb = om_set._mat('rf_kerb', (0.60, 0.59, 0.56), 0.85, noise=0.12, scale=20.0)
    paint = om_set._mat('rf_lane', (0.88, 0.80, 0.30), 0.6)
    y0, y1 = ROAD
    _plane('rf_road', x0, x1, y0, y1, 0.004, asphalt)
    for ya, yb in ((y0 - 1.8, y0 - 0.15), (y1 + 0.15, y1 + 1.8)):
        _plane('rf_walk', x0, x1, ya, yb, 0.02, walk)
    for y in (y0 - 0.075, y1 + 0.075):
        om_set._box(f'rf_kerb_{y}', (x1 - x0, 0.15, 0.12), (0, y, 0.06), kerb, 0.02)
    ym = (y0 + y1) / 2; x = x0 + 2
    while x < x1 - 2:
        _plane('rf_lane', x, x + 3, ym - 0.06, ym + 0.06, 0.008, paint); x += 7.0


def houses():
    sub = _proto('rf_house_a', REPO + 'assets/buildings/suburban_house/Suburban_House.usdz', bpy.ops.wm.usd_import, size_x=12.5)
    shab = _proto('rf_house_b', REPO + 'assets/buildings/suburban_shabby_house/Suburban_shabby_house.usdz', bpy.ops.wm.usd_import, size_x=8.5)
    out = []
    for i, x in enumerate(range(-96, 97, 16)):
        c = sub if i % 2 == 0 else shab
        out.append(_inst(c, (x + (1.5 if i % 3 == 1 else 0), FAR_Y + 6.0, 0), math.radians(float(os.environ.get('HOUSE_YAW', '0'))), f'rf_far_{i}'))
        out.append(_inst(shab if i % 2 == 0 else sub, (x + 8, NEAR_Y - 6.0, 0), math.radians(180 + float(os.environ.get('HOUSE_YAW', '0'))), f'rf_near_{i}'))
    return out


def trees():
    pine = _proto('rf_pines', REPO + 'assets/nature/pine_forest/source/pine.glb', bpy.ops.import_scene.gltf, scale=1.0, keep='pine1')
    for i, x in enumerate(range(-150, 151, 50)):
        _inst(pine, (x, FAR_Y + 42.0, 0), math.radians(40 * i), f'rf_pine_far_{i}')
        _inst(pine, (x + 25, NEAR_Y - 42.0, 0), math.radians(70 * i), f'rf_pine_near_{i}')
    for i, x in enumerate(range(-88, 89, 16)):
        om_set.place('shrub_02', (x + 6.5, FAR_Y + 0.5, 0.0), rot=math.radians(33 * i), s=1.6)
        om_set.place('shrub_02', (x + 2.0, NEAR_Y - 0.5, 0.0), rot=math.radians(57 * i), s=1.6)
    for i, x in enumerate(range(-80, 81, 20)):
        om_set.place('street_lamp_01', (x, ROAD[1] + 1.4, 0.0), rot=math.radians(180))


def wood_mat(name='rf_wood'):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = 0.55
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 14.0, 1.0)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.inputs['Scale'].default_value = 3.0
    wv.inputs['Distortion'].default_value = 6.0; wv.inputs['Detail'].default_value = 4.0
    L.new(mp.outputs['Vector'], wv.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.20, 0.10, 0.045, 1); cr.color_ramp.elements[1].color = (0.42, 0.24, 0.12, 1)
    L.new(wv.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15; bp.inputs['Distance'].default_value = 0.002
    L.new(wv.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def tall_table(at, top_z=1.02, w=0.72, d=0.62):
    """a tall wooden garden table: five top planks with gaps and rounded edges, an apron, four square legs, foot rails"""
    wm = wood_mat(); parts = []
    pw = (w - 4 * 0.008) / 5
    for i in range(5):
        x = -w / 2 + pw / 2 + i * (pw + 0.008)
        parts.append(om_set._box(f'rf_tbl_plank{i}', (pw, d, 0.032), (at[0] + x, at[1], top_z - 0.016), wm, 0.006))
    for sx in (-1, 1):
        parts.append(om_set._box('rf_tbl_apron_x', (0.03, d - 0.12, 0.08), (at[0] + sx * (w / 2 - 0.07), at[1], top_z - 0.072), wm, 0.005))
        parts.append(om_set._box('rf_tbl_apron_y', (w - 0.12, 0.03, 0.08), (at[0], at[1] + sx * (d / 2 - 0.07), top_z - 0.072), wm, 0.005))
        for sy in (-1, 1):
            parts.append(om_set._box('rf_tbl_leg', (0.055, 0.055, top_z - 0.032), (at[0] + sx * (w / 2 - 0.075), at[1] + sy * (d / 2 - 0.075), (top_z - 0.032) / 2), wm, 0.008))
        parts.append(om_set._box('rf_tbl_rail', (0.03, d - 0.15, 0.04), (at[0] + sx * (w / 2 - 0.075), at[1], 0.30), wm, 0.005))
    return dict(parts=parts, top_z=top_z, at=at, w=w, d=d)


def build():
    C.sunny_world()
    lawn = grass_mat(); _plane('rf_lawn', -400, 400, -400, 400, 0.0, lawn)
    street(); houses(); trees()
