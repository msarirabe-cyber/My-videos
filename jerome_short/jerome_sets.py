"""Sets of the Jerome Short: the foggy dawn beach at Sandy Cove (animated ocean, wash foam, sand, pebbles, the
cliffs from the bundle, Jerome's rock), the fishing village with a white church, the farmhouse (kitchen with a
fireplace and rocking chair, a bed, the front door with the sign and the coin tin), the grave on the hill, the
ghost ship."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy, bmesh
from mathutils import Vector, Matrix, noise
import kit, lib
from lib import mat, box, box_mm, cyl, sphere

V = Vector
FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
HDR_DAWN = os.path.join(REPO, '.assets', 'soldier', 'soldier_short', 'evening_road_01_puresky_4k.hdr')
SEA = -0.22                                    # sea level

def parent(o, p):
    bpy.context.view_layer.update(); mw = o.matrix_world.copy(); o.parent = p; o.matrix_world = mw

def grade(exposure=0.0, look='AgX - Medium High Contrast'):
    s = bpy.context.scene; s.view_settings.exposure = exposure
    try: s.view_settings.look = look
    except Exception: pass

# ------------------------------------------------------------------ sky, light, fog
def dawn_sky(strength=0.55, grey=0.55, sun=True, sun_energy=1.2):
    """Grey misty dawn: the dawn HDR, heavily desaturated toward a cool grey, plus a weak warm low sun."""
    w = bpy.data.worlds.new('Dawn'); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    t = nt.nodes.new('ShaderNodeTexEnvironment'); t.image = bpy.data.images.load(HDR_DAWN, check_existing=True)
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[0].default_value = grey
    mx.inputs[7].default_value = (0.62, 0.66, 0.7, 1)
    nt.links.new(t.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], bg.inputs[0])
    bg.inputs[1].default_value = strength
    lamp = None
    if sun:
        lamp = lib.light('Sun', 'SUN', (0, 0, 10), sun_energy, col=(1.0, 0.86, 0.7))
        lamp.rotation_euler = (math.radians(72), 0, math.radians(200)); lamp.data.angle = math.radians(8)
    return w, lamp

def fog_box(center, size, density=0.025, col=(0.7, 0.72, 0.75), name='fog'):
    """Fog by distance, done in the compositor from the mist pass (much cheaper than a volume): the image is
    mixed toward the fog colour with the camera distance; `density` maps to the distance where it is ~full."""
    s = bpy.context.scene
    s.view_layers[0].use_pass_mist = True
    w = s.world
    w.mist_settings.start = 2.0; w.mist_settings.depth = max(8.0, 2.6 / max(density, 1e-4)); w.mist_settings.falloff = 'QUADRATIC'
    ng = bpy.data.node_groups.new('FogComp', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    s.compositing_node_group = ng
    nt = ng
    rl = nt.nodes.new('CompositorNodeRLayers')
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'
    mx.inputs[7].default_value = (*col, 1)
    mp = nt.nodes.new('ShaderNodeMath'); mp.operation = 'MULTIPLY'; mp.inputs[1].default_value = 0.92
    nt.links.new(rl.outputs['Mist'], mp.inputs[0]); nt.links.new(mp.outputs[0], mx.inputs[0])
    nt.links.new(rl.outputs['Image'], mx.inputs[6])
    out = nt.nodes.new('NodeGroupOutput'); nt.links.new(mx.outputs[2], out.inputs[0])
    return None

# ------------------------------------------------------------------ the beach
def sand_z(x, y):
    """Beach height: flat dry sand inland, sloping gently into the sea, small dunes/noise."""
    base = 0.0 if y < 1.5 else -(y - 1.5) * 0.075
    if y < -6: base += min(0.6, (-6 - y) * 0.05)
    return base + 0.03 * noise.noise(V((x * 0.35, y * 0.35, 0.0)))

_GROUND = {}
def ground_z(x, y):
    """Height of the actual sand mesh (ray cast), so feet rest exactly on what is rendered."""
    o = bpy.data.objects.get('sand')
    if o is None: return sand_z(x, y)
    key = o.as_pointer()
    if key not in _GROUND:
        from mathutils.bvhtree import BVHTree
        me = o.data; M = o.matrix_world
        _GROUND.clear(); _GROUND[key] = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
    hit = _GROUND[key].ray_cast(V((x, y, 50.0)), V((0, 0, -1)), 100.0)
    return hit[0].z if hit[0] is not None else sand_z(x, y)

def clear_pebbles(points, r=0.45):
    """Remove the pebbles within r of the given (x, y) points (under people's feet)."""
    o = bpy.data.objects.get('pebbles')
    if o is None: return
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    seen = set(); kill = []
    for v in bm.verts:
        if v.index in seen: continue
        isl = []; st = [v]
        while st:
            x = st.pop()
            if x.index in seen: continue
            seen.add(x.index); isl.append(x)
            for e in x.link_edges: st.append(e.other_vert(x))
        c = sum((q.co for q in isl), V()) / len(isl)
        if any((V((c.x, c.y)) - V((p[0], p[1]))).length < r for p in points): kill += isl
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free(); o.data.update()

def beach(x0=-40, x1=40, y0=-30, y1=24, res=0.5):
    nx, ny = int((x1 - x0) / res), int((y1 - y0) / res)
    bm = bmesh.new(); vs = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx; y = y0 + (y1 - y0) * j / ny
            row.append(bm.verts.new((x, y, sand_z(x, y))))
        vs.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    m = bpy.data.materials.new('sand_m'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 8
    tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    wet = nt.nodes.new('ShaderNodeMapRange'); wet.inputs['From Min'].default_value = 2.6; wet.inputs['From Max'].default_value = 4.2
    nt.links.new(sep.outputs[1], wet.inputs[0])
    cr = nt.nodes.new('ShaderNodeMix'); cr.data_type = 'RGBA'
    cr.inputs[6].default_value = (0.42, 0.38, 0.31, 1); cr.inputs[7].default_value = (0.22, 0.2, 0.17, 1)   # dry -> wet sand
    nt.links.new(wet.outputs[0], cr.inputs[0])
    cm = nt.nodes.new('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.blend_type = 'MULTIPLY'; cm.inputs[0].default_value = 0.35
    nt.links.new(cr.outputs[2], cm.inputs[6]); nt.links.new(nz.outputs['Color'], cm.inputs[7])
    nt.links.new(cm.outputs[2], b.inputs['Base Color'])
    rg = nt.nodes.new('ShaderNodeMapRange'); rg.inputs['To Min'].default_value = 0.85; rg.inputs['To Max'].default_value = 0.35
    nt.links.new(wet.outputs[0], rg.inputs[0]); nt.links.new(rg.outputs[0], b.inputs['Roughness'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    o = lib.mesh_obj('sand', bm, m)
    for p in o.data.polygons: p.use_smooth = True
    return o

def ocean(f0, f1, ramps=(), y0=6.2, name='sea', size=70, rep=5, wave=0.16):
    """Animated ocean (Ocean modifier) at sea level; time keyed per frame so speed ramps slow the waves too.
    ramps: list of (frame_a, frame_b, factor) slow-motion windows."""
    bpy.ops.mesh.primitive_plane_add(size=1)
    o = bpy.context.active_object; o.name = name
    md = o.modifiers.new('ocean', 'OCEAN')
    md.geometry_mode = 'GENERATE'; md.size = 1.0; md.spatial_size = size; md.repeat_x = rep; md.repeat_y = rep
    md.resolution = 12; md.wave_scale = wave; md.choppiness = 1.1; md.wind_velocity = 9.0
    md.wave_direction = math.radians(-90); md.use_foam = True; md.foam_coverage = 0.25; md.foam_layer_name = 'foam'
    md.use_normals = True
    o.location = (-size * rep / 2, y0, SEA)
    t = 0.0
    for f in range(f0 - 2, f1 + 3):
        k = 1.0
        for a, b, fac in ramps:
            if a <= f < b: k = fac
        t += k / 24.0
        md.time = t + 10.0; md.keyframe_insert('time', frame=f)
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.05, 0.08, 0.09, 1); b.inputs['Roughness'].default_value = 0.22
    try:
        b.inputs['Transmission Weight'].default_value = 0.0; b.inputs['IOR'].default_value = 1.33
    except Exception: pass
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'foam'
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.2; mr.inputs['From Max'].default_value = 0.9
    nt.links.new(at.outputs['Fac'], mr.inputs[0])
    cr = nt.nodes.new('ShaderNodeMix'); cr.data_type = 'RGBA'
    cr.inputs[6].default_value = (0.05, 0.08, 0.09, 1); cr.inputs[7].default_value = (0.8, 0.82, 0.82, 1)
    nt.links.new(mr.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[2], b.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.22; rr.inputs['To Max'].default_value = 0.8
    nt.links.new(mr.outputs[0], rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs['Roughness'])
    o.data.materials.append(m)
    o.visible_shadow = False
    return o

def wash(f0, f1, ramps=(), x0=-30, x1=30, name='wash', y_line=6.0):
    """The surf running up the beach: a thin foamy sheet on the sand that slides up and back (on the sand, never
    above it: its height follows the sand)."""
    nx, ny = 120, 14
    bm = bmesh.new(); rows = []
    for j in range(ny + 1):
        r = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx; y = (j / ny) * 2.4 - 1.2
            r.append(bm.verts.new((x, y, 0)))
        rows.append(r)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    o = lib.mesh_obj(name, bm, None)
    # shape key per phase is heavy; instead drive y by keyframes and fit z in a modifier-free way: we keep the
    # sheet near-flat and key its location per frame on the slope (z = sand height + 6 mm at its centre line)
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.85, 0.87, 0.86, 1); b.inputs['Roughness'].default_value = 0.3
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.5; nz.inputs['Detail'].default_value = 6
    tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    edge = nt.nodes.new('ShaderNodeMapRange'); edge.inputs['From Min'].default_value = 0.0; edge.inputs['From Max'].default_value = 0.35
    nt.links.new(sep.outputs[1], edge.inputs[0])
    edge2 = nt.nodes.new('ShaderNodeMapRange'); edge2.inputs['From Min'].default_value = 1.0; edge2.inputs['From Max'].default_value = 0.8
    nt.links.new(sep.outputs[1], edge2.inputs[0])
    mn = nt.nodes.new('ShaderNodeMath'); mn.operation = 'MINIMUM'; nt.links.new(edge.outputs[0], mn.inputs[0]); nt.links.new(edge2.outputs[0], mn.inputs[1])
    th = nt.nodes.new('ShaderNodeMapRange'); th.inputs['From Min'].default_value = 0.55; th.inputs['From Max'].default_value = 0.68
    th.inputs['To Max'].default_value = 0.75
    nt.links.new(nz.outputs['Fac'], th.inputs[0])
    al = nt.nodes.new('ShaderNodeMath'); al.operation = 'MULTIPLY'; nt.links.new(th.outputs[0], al.inputs[0]); nt.links.new(mn.outputs[0], al.inputs[1])
    nt.links.new(al.outputs[0], b.inputs['Alpha'])
    o.data.materials.append(m); o.visible_shadow = False
    # tilt to the beach slope and slide up/down with the waves
    slope = math.atan(0.075)
    o.rotation_euler = (-slope, 0, 0)
    t = 0.0
    for f in range(f0 - 2, f1 + 3):
        k = 1.0
        for a, b_, fac in ramps:
            if a <= f < b_: k = fac
        t += k / 24.0
        ph = math.sin(2 * math.pi * t / 4.2)
        y = y_line + 0.9 * ph
        o.location = (0, y, sand_z(0, y) + 0.006 + 0.0)
        o.keyframe_insert('location', frame=f)
    return o

def pebbles(n=900, area=(-14, 14, -6, 4.2), seed=3, near=None, near_n=0, name='pebbles'):
    rnd = random.Random(seed)
    bm = bmesh.new()
    pts = []
    for k in range(n + near_n):
        if k < n:
            x = rnd.uniform(area[0], area[1]); y = rnd.uniform(area[2], area[3])
        else:
            c = near[rnd.randrange(len(near))]; x = c[0] + rnd.gauss(0, 1.2); y = c[1] + rnd.gauss(0, 1.0)
        r = rnd.uniform(0.012, 0.05) if rnd.random() < 0.9 else rnd.uniform(0.06, 0.12)
        sz = r * rnd.uniform(0.45, 0.7)
        geom = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        sx, sy = r * rnd.uniform(0.8, 1.2), r * rnd.uniform(0.7, 1.1)
        rot = rnd.uniform(0, math.pi)
        z = sand_z(x, y) + sz * 0.75                 # bedded slightly into the sand: resting, never floating
        for v in geom['verts']:
            p = V((v.co.x * sx, v.co.y * sy, v.co.z * sz))
            p = Matrix.Rotation(rot, 3, 'Z') @ p
            v.co = p + V((x, y, z))
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    ob = nt.nodes.new('ShaderNodeObjectInfo')
    vo = nt.nodes.new('ShaderNodeTexWhiteNoise'); vo.noise_dimensions = '3D'
    tc = nt.nodes.new('ShaderNodeTexCoord')
    cc = nt.nodes.new('ShaderNodeTexVoronoi'); cc.inputs['Scale'].default_value = 9
    nt.links.new(tc.outputs['Object'], cc.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.16, 0.15, 0.14, 1); ramp.color_ramp.elements[1].color = (0.5, 0.47, 0.42, 1)
    nt.links.new(cc.outputs['Distance'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.6
    o = lib.mesh_obj(name, bm, m)
    for p in o.data.polygons: p.use_smooth = True
    return o

def rock_mat(name='rock_m', col=(0.3, 0.29, 0.27)):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 4; nz.inputs['Detail'].default_value = 10
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 6
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (col[0] * 0.5, col[1] * 0.5, col[2] * 0.5, 1); ramp.color_ramp.elements[1].color = (*col, 1)
    nt.links.new(nz.outputs['Fac'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6
    nt.links.new(vo.outputs['Distance'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

def seat_rock(name, loc, top=0.5, size=(1.5, 1.2), seed=2):
    """A low rounded boulder with a flat-ish top at height `top` above the sand under it (Jerome's seat).
    Its base is sunk into the sand. Returns (obj, top_z_world)."""
    rnd = random.Random(seed)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=1.0)
    gz = sand_z(loc[0], loc[1])
    for v in bm.verts:
        p = v.co.copy()
        n = noise.noise(p * 1.7 + V((seed, 0, 0))) * 0.12 + noise.noise(p * 4.0) * 0.04
        p *= 1.0 + n
        x, y, z = p.x * size[0] / 2, p.y * size[1] / 2, p.z * (top + 0.25)
        z = min(z, top + 0.02 * noise.noise(p * 3.0)) if z > top - 0.06 else z
        v.co = V((x, y, z - 0.25))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.3], context='VERTS')
    o = lib.mesh_obj(name, bm, rock_mat(name + '_m'))
    for p in o.data.polygons: p.use_smooth = True
    o.location = (loc[0], loc[1], gz)
    return o, gz + top

def import_usdz(path, name, loc, scale=1.0, rot=0.0):
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = lib.empty(name + '_ROOT')
    for o in new:
        if o.type in ('CAMERA', 'LIGHT'): bpy.data.objects.remove(o); continue
        if o.parent is None or o.parent not in new: o.parent = root
    root.location = loc; root.scale = (scale,) * 3; root.rotation_euler = (0, 0, rot)
    return root, [o for o in new if o.name in bpy.data.objects and bpy.data.objects[o.name].type == 'MESH']

def cliffs():
    """The rocky shoreline: Cliff_Face as the headland behind the beach (left), Rock_Cliff out on the right."""
    r1, m1 = import_usdz(os.path.join(HERE, 'Cliff_Face.usdz'), 'cliffface', V((-9.0, 3.0, sand_z(-9, 3) - 0.15)), scale=3.2, rot=math.radians(-35))
    r2, m2 = import_usdz(os.path.join(HERE, 'Rock_Cliff.usdz'), 'rockcliff', V((15.0, 9.5, sand_z(15.0, 9.5) - 0.2)), scale=1.6, rot=math.radians(110))
    for o in m1 + m2:                    # scanned materials: fully opaque (no see-through veil)
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            for b in [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']:
                for l in list(b.inputs['Alpha'].links): m.node_tree.links.remove(l)
                b.inputs['Alpha'].default_value = 1.0
    return (r1, m1), (r2, m2)

def beach_set(f0, f1, ramps=(), fog=0.035):
    w, sun = dawn_sky()
    sand = beach()
    sea = ocean(f0, f1, ramps)
    wa = wash(f0, f1, ramps)
    (c1, cm1), (c2, cm2) = cliffs()
    rock, top = seat_rock('jerome_rock', (0.0, 2.2), top=0.52)
    peb = pebbles(near=[(0, 2.2), (-6, 2.5), (7, 3.5)], near_n=500)
    small = []
    rnd = random.Random(9)
    for k in range(7):
        x = rnd.uniform(-7, 7); y = rnd.uniform(0.5, 4.0)
        if abs(x) < 1.6 and abs(y - 2.2) < 1.4: continue
        r, _ = seat_rock(f'rock_s{k}', (x, y), top=rnd.uniform(0.15, 0.35), size=(rnd.uniform(0.5, 1.1), rnd.uniform(0.4, 0.9)), seed=k + 10)
        small.append(r)
    fg = fog_box(V((0, 10, 6)), (160, 160, 14), density=fog)
    grade(0.15)
    return dict(sand=sand, sea=sea, wash=wa, rock=rock, seat_z=top, seat=V((0.0, 2.2, top)), pebbles=peb, small=small, fog=fg,
                cliff_meshes=cm1 + cm2)

# ------------------------------------------------------------------ the fishing village (aerial)
def house(name, loc, w=4.0, d=5.0, h=3.0, col=(0.85, 0.83, 0.78), roof=(0.18, 0.16, 0.15), rot=0.0):
    root = lib.empty(name + '_ROOT')
    wm = lib.wood_mat(name + '_w', col, scale=4, rough=0.8, planks=True)
    b_ = box(name + '_body', (w, d, h), (0, 0, h / 2), wm); b_.parent = root
    rm = mat(name + '_r', roof, 0.85)
    bm = bmesh.new()
    rh = w * 0.45
    pts = [V((-w / 2 - 0.25, -d / 2 - 0.2, h)), V((w / 2 + 0.25, -d / 2 - 0.2, h)), V((0, -d / 2 - 0.2, h + rh)),
           V((-w / 2 - 0.25, d / 2 + 0.2, h)), V((w / 2 + 0.25, d / 2 + 0.2, h)), V((0, d / 2 + 0.2, h + rh))]
    vs = [bm.verts.new(p) for p in pts]
    for f in ((0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)): bm.faces.new([vs[i] for i in f])
    r = lib.mesh_obj(name + '_roof', bm, rm); r.parent = root
    win = mat('window_dark', (0.05, 0.06, 0.07), 0.2)
    for k in (-1, 1):
        wi = box(f'{name}_win{k}', (0.7, 0.05, 0.8), (k * w * 0.25, -d / 2 - 0.02, h * 0.55), win); wi.parent = root
    ch = box(name + '_chimney', (0.5, 0.5, 1.2), (w * 0.25, d * 0.2, h + rh * 0.6), mat('brick', (0.35, 0.16, 0.12), 0.9)); ch.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rot)
    return root

def church(name, loc, rot=0.0):
    root = house(name, loc, w=6, d=10, h=5, col=(0.92, 0.91, 0.88), roof=(0.25, 0.25, 0.27), rot=rot)
    wm = lib.wood_mat(name + '_tw', (0.94, 0.93, 0.9), scale=4, planks=True)
    t = box(name + '_tower', (2.4, 2.4, 9.0), (0, -5.5, 4.5), wm); t.parent = root
    t2 = box(name + '_belfry', (1.8, 1.8, 2.2), (0, -5.5, 10.1), wm); t2.parent = root
    sp = cyl(name + '_spire', 1.25, 6.0, (0, -5.5, 11.2), mat(name + '_sp', (0.92, 0.92, 0.9), 0.6), seg=4, r2=0.02)
    sp.rotation_euler = (0, 0, math.radians(45)); sp.parent = root
    cr = box(name + '_cross', (0.08, 0.08, 1.0), (0, -5.5, 17.6), mat('cross_g', (0.2, 0.2, 0.2), 0.5)); cr.parent = root
    cr2 = box(name + '_cross2', (0.6, 0.08, 0.08), (0, -5.5, 17.8), mat('cross_g', (0.2, 0.2, 0.2), 0.5)); cr2.parent = root
    return root

def boat(name, loc, rot=0.0, col=(0.55, 0.15, 0.1)):
    root = lib.empty(name + '_ROOT')
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=1.0)
    for v in bm.verts:
        v.co = V((v.co.x * 0.9, v.co.y * 3.0, min(0.0, v.co.z) * 0.7))
    h = lib.mesh_obj(name + '_hull', bm, lib.wood_mat(name + '_hw', col, scale=6)); h.parent = root
    m = cyl(name + '_mast', 0.05, 4.0, (0, -0.5, 0), lib.wood_mat('mastw', (0.4, 0.3, 0.2))); m.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rot)
    return root

def town(origin, scale=150.0):
    """"Solo Town Preview Free Low Poly" (Lady Lion Studios, CC BY): the sky sphere is dropped, the town is
    scaled to real size, centred on `origin` with its ground at origin.z. Returns (root, meshes, spire_top)."""
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=os.path.join(HERE, 'Solo_Town.usdz'))
    new = [o for o in bpy.data.objects if o not in before]
    for o in list(new):
        if o.type in ('CAMERA', 'LIGHT') or (o.type == 'MESH' and max(o.dimensions) > 2.5 and max(o.matrix_world.to_scale()) < 5):
            bpy.data.objects.remove(o)
    new = [o for o in bpy.data.objects if o not in before]
    ms = [o for o in new if o.type == 'MESH']
    root = lib.empty('town_ROOT')
    for o in new:
        if o.parent is None: o.parent = root
    root.scale = (scale,) * 3
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ V(c) for o in ms for c in o.bound_box]
    mn = V([min(p[i] for p in pts) for i in range(3)]); mx = V([max(p[i] for p in pts) for i in range(3)])
    root.location = V(origin) - V(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    bpy.context.view_layer.update()
    top = max(ms, key=lambda o: max((o.matrix_world @ V(c)).z for c in o.bound_box))
    tp = [top.matrix_world @ V(c) for c in top.bound_box]
    spire = V((sum(p.x for p in tp) / 8, sum(p.y for p in tp) / 8, max(p.z for p in tp)))
    return root, ms, spire, (mx - mn)

def village(origin):
    """The tiny fishing village on a grassy point (aerial shot): houses, the white church, a wharf, boats."""
    o = V(origin)
    gm = bpy.data.materials.new('grass_m'); gm.use_nodes = True
    nt = gm.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.3
    cr = nt.nodes.new('ShaderNodeMix'); cr.data_type = 'RGBA'; cr.inputs[6].default_value = (0.16, 0.2, 0.1, 1); cr.inputs[7].default_value = (0.3, 0.3, 0.18, 1)
    nt.links.new(nz.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.95
    # land: a gently domed headland ending in the sea at y = o.y + 20
    bm = bmesh.new(); N = 60; S = 140
    rows = []
    for j in range(N + 1):
        r = []
        for i in range(N + 1):
            x = -S / 2 + S * i / N; y = -S / 2 + S * j / N
            z = 2.0 - max(0.0, y - 10) * 0.25 + 0.6 * noise.noise(V((x * 0.05, y * 0.05, 1)))
            if -40 < x < 40 and -60 < y < 7: z = min(z, 2.5)          # flat under the town
            r.append(bm.verts.new(o + V((x, y, max(z, -2.0)))))
        rows.append(r)
    for j in range(N):
        for i in range(N):
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    land = lib.mesh_obj('village_land', bm, gm)
    def gzz(x, y): return o.z + 2.0 - max(0.0, y - 10) * 0.25 + 0.6 * noise.noise(V((x * 0.05, y * 0.05, 1)))
    cols = [(0.86, 0.84, 0.78), (0.55, 0.16, 0.12), (0.5, 0.5, 0.48), (0.8, 0.76, 0.6), (0.3, 0.38, 0.45)]
    objs = [land]
    troot, tms, spire, tsize = town(o + V((0, -26, 2.55)))
    objs.append(troot)
    village.spire = spire; village.size = tsize
    # wharf + boats
    wm = lib.wood_mat('wharf', (0.35, 0.28, 0.2), scale=3, planks=True)
    objs.append(box('wharf', (3, 16, 0.4), o + V((-6, 34, SEA - o.z + 0.9)), wm))
    for k in range(6):
        objs.append(cyl(f'wharf_post{k}', 0.15, 3.0, o + V((-7.4 + 2.8 * (k % 2), 27 + 5 * (k // 2), SEA - o.z - 2.0)), wm, seg=8))
    for k, (x, y, r) in enumerate(((-1, 32, 0.2), (-11, 36, -0.4), (3, 40, 0.6), (-4, 44, 0.1))):
        objs.append(boat(f'boat{k}', o + V((x, y, SEA - o.z + 0.05)), rot=r, col=cols[(k + 1) % len(cols)]))
    return objs

# ------------------------------------------------------------------ the farmhouse
def text3d(name, body, size, loc, m, rot=(math.pi / 2, 0, 0), font=SERIF, extrude=0.004, align='CENTER'):
    return lib.text_obj(name, body, size, loc, m, rot=rot, font=font if os.path.exists(font) else FONT, align=align, extrude=extrude)

def farmhouse_interior(origin):
    """Warm lamplit farmhouse room: plank walls and floor, stone fireplace with a fire, a rocking chair by it,
    a wooden bed, a table with an oil lamp, a window (the seasons change outside), the door.
    Room: x in [-3, 3], y in [-2.5, 2.5] around origin; fireplace on the +y wall at x = 1.2."""
    o = V(origin); objs = []
    fl = lib.wood_mat('fh_floor', (0.32, 0.2, 0.11), scale=3, rough=0.55, planks=True)
    wall = lib.wood_mat('fh_wall', (0.42, 0.3, 0.19), scale=2, rough=0.7, planks=True)
    objs.append(box_mm('fh_floor', o + V((-3, -2.5, -0.1)), o + V((3, 2.5, 0)), fl))
    objs.append(box_mm('fh_ceiling', o + V((-3, -2.5, 2.6)), o + V((3, 2.5, 2.7)), wall))
    objs.append(box_mm('fh_wall_n', o + V((-3, 2.5, 0)), o + V((3, 2.65, 2.6)), wall))
    # east wall with a second window (seen past the fireplace)
    objs.append(box_mm('fh_wall_e1', o + V((3, -2.5, 0)), o + V((3.15, 0.1, 2.6)), wall))
    objs.append(box_mm('fh_wall_e2', o + V((3, 1.3, 0)), o + V((3.15, 2.5, 2.6)), wall))
    objs.append(box_mm('fh_wall_e3', o + V((3, 0.1, 0)), o + V((3.15, 1.3, 0.95)), wall))
    objs.append(box_mm('fh_wall_e4', o + V((3, 0.1, 2.0)), o + V((3.15, 1.3, 2.6)), wall))
    # west wall with the window (x = -3): pieces around a window opening
    objs.append(box_mm('fh_wall_w1', o + V((-3.15, -2.5, 0)), o + V((-3, -0.2, 2.6)), wall))
    objs.append(box_mm('fh_wall_w2', o + V((-3.15, 1.1, 0)), o + V((-3, 2.5, 2.6)), wall))
    objs.append(box_mm('fh_wall_w3', o + V((-3.15, -0.2, 0)), o + V((-3, 1.1, 0.95)), wall))
    objs.append(box_mm('fh_wall_w4', o + V((-3.15, -0.2, 2.0)), o + V((-3, 1.1, 2.6)), wall))
    frm = lib.wood_mat('fh_frame', (0.6, 0.55, 0.45), scale=6)
    objs.append(box_mm('fh_win_mull', o + V((-3.12, 0.43, 0.95)), o + V((-3.03, 0.47, 2.0)), frm))
    objs.append(box_mm('fh_win_mull2', o + V((-3.12, -0.2, 1.46)), o + V((-3.03, 1.1, 1.5)), frm))
    objs.append(box_mm('fh_win_sill', o + V((-3.15, -0.25, 0.9)), o + V((-2.92, 1.15, 0.96)), frm))
    # the season outside: an emissive backdrop whose colour is keyed (summer green, autumn orange, winter white)
    sm = bpy.data.materials.new('season_m'); sm.use_nodes = True
    nt = sm.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.6
    nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    season = lib.plane('season', 3.0, 2.0, o + V((-3.6, 0.45, 1.5)), sm, rot=(math.pi / 2, 0, math.pi / 2))
    objs.append(season); season.visible_shadow = False
    season2 = lib.plane('season2', 3.0, 2.0, o + V((3.6, 0.7, 1.5)), sm, rot=(math.pi / 2, 0, math.pi / 2))
    objs.append(season2); season2.visible_shadow = False
    frm2 = lib.wood_mat('fh_frame', (0.6, 0.55, 0.45), scale=6)
    objs.append(box_mm('fh_win2_mull', o + V((3.03, 0.68, 0.95)), o + V((3.12, 0.72, 2.0)), frm2))
    objs.append(box_mm('fh_win2_mull2', o + V((3.03, 0.1, 1.46)), o + V((3.12, 1.3, 1.5)), frm2))
    objs.append(box_mm('fh_win2_sill', o + V((2.92, 0.05, 0.9)), o + V((3.15, 1.35, 0.96)), frm2))
    # south wall (y = -2.5) with the door
    objs.append(box_mm('fh_wall_s1', o + V((-3, -2.65, 0)), o + V((-0.9, -2.5, 2.6)), wall))
    objs.append(box_mm('fh_wall_s2', o + V((0.0, -2.65, 0)), o + V((3, -2.5, 2.6)), wall))
    objs.append(box_mm('fh_wall_s3', o + V((-0.9, -2.65, 2.05)), o + V((0.0, -2.5, 2.6)), wall))
    door = box_mm('fh_door', o + V((-0.9, -2.62, 0)), o + V((0.0, -2.56, 2.05)), lib.wood_mat('door_w', (0.3, 0.17, 0.08), scale=5, planks=True))
    objs.append(door)
    # fireplace on the north wall
    stone = rock_mat('hearth_stone', (0.45, 0.42, 0.38))
    fx = 1.2
    objs.append(box_mm('fp_left', o + V((fx - 0.85, 2.0, 0)), o + V((fx - 0.5, 2.5, 1.3)), stone))
    objs.append(box_mm('fp_right', o + V((fx + 0.5, 2.0, 0)), o + V((fx + 0.85, 2.5, 1.3)), stone))
    objs.append(box_mm('fp_top', o + V((fx - 0.85, 2.0, 1.0)), o + V((fx + 0.85, 2.5, 1.3)), stone))
    objs.append(box_mm('fp_back', o + V((fx - 0.5, 2.35, 0)), o + V((fx + 0.5, 2.5, 1.0)), mat('soot', (0.05, 0.04, 0.035), 0.9)))
    objs.append(box_mm('fp_chimney', o + V((fx - 0.65, 2.15, 1.3)), o + V((fx + 0.65, 2.5, 2.6)), stone))
    objs.append(box_mm('fp_mantel', o + V((fx - 1.0, 1.9, 1.3)), o + V((fx + 1.0, 2.5, 1.38)), lib.wood_mat('mantel', (0.3, 0.18, 0.08), scale=5)))
    objs.append(box_mm('fp_hearth', o + V((fx - 0.95, 1.6, 0)), o + V((fx + 0.95, 2.5, 0.06)), stone))
    # the fire: logs + flames (emissive, flickering) + a flickering warm light
    logm = lib.wood_mat('logs', (0.2, 0.12, 0.06), scale=10)
    for k, (dx, ang) in enumerate(((-0.15, 0.3), (0.12, -0.25), (0.0, 1.57))):
        lg = cyl(f'log{k}', 0.06, 0.6, o + V((fx + dx, 2.2, 0.12)), logm, seg=10, rot=(math.pi / 2, 0, ang))
        lg.location = o + V((fx + dx - 0.3 * math.sin(ang) * 0, 2.2, 0.12))
        objs.append(lg)
    fm = bpy.data.materials.new('flame_m'); fm.use_nodes = True
    nt = fm.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.45, 0.1, 1); em.inputs['Strength'].default_value = 18
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mxs = nt.nodes.new('ShaderNodeMixShader')
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6
    nt.links.new(tc.outputs['Generated'], nz.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    hm = nt.nodes.new('ShaderNodeMath'); hm.operation = 'SUBTRACT'; nt.links.new(nz.outputs['Fac'], hm.inputs[0]); nt.links.new(sep.outputs[2], hm.inputs[1])
    th = nt.nodes.new('ShaderNodeMath'); th.operation = 'GREATER_THAN'; th.inputs[1].default_value = -0.15
    nt.links.new(hm.outputs[0], th.inputs[0])
    nt.links.new(th.outputs[0], mxs.inputs[0]); nt.links.new(tr.outputs[0], mxs.inputs[1]); nt.links.new(em.outputs[0], mxs.inputs[2])
    nt.links.new(mxs.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    flames = []
    for k in range(5):
        fl_ = cyl(f'flame{k}', 0.07, 0.4, o + V((fx - 0.2 + 0.1 * k, 2.2 + 0.03 * (k % 2), 0.12)), fm, seg=10, r2=0.005)
        fl_.visible_shadow = False; flames.append(fl_); objs.append(fl_)
    fire = lib.light('fire_light', 'POINT', o + V((fx, 1.9, 0.45)), 140, col=(1.0, 0.5, 0.18), size=0.25)
    for f in range(0, 1100, 3):
        fire.data.energy = 140 * (0.8 + 0.4 * random.Random(f).random()); fire.data.keyframe_insert('energy', frame=f)
        for k, fl_ in enumerate(flames):
            fl_.scale = (1, 1, 0.7 + 0.6 * random.Random(f * 7 + k).random()); fl_.keyframe_insert('scale', frame=f)
    # rocking chair by the fire (seat top at z = 0.46), facing the room
    chair = rocking_chair('rocker', o + V((0.1, 1.0, 0)), rot=math.radians(-37))
    # the bed in the corner (mattress top at z = 0.55)
    bed_ = bed('bed', o + V((-1.9, 1.4, 0)))
    # table with an oil lamp
    tw = lib.wood_mat('table_w', (0.35, 0.22, 0.12), scale=5)
    objs.append(box_mm('table_top', o + V((1.6, -1.6, 0.74)), o + V((2.7, -0.8, 0.78)), tw))
    for x, y in ((1.65, -1.55), (2.65, -1.55), (1.65, -0.85), (2.65, -0.85)):
        objs.append(box_mm(f'table_leg{x}{y}', o + V((x - 0.03, y - 0.03, 0)), o + V((x + 0.03, y + 0.03, 0.74)), tw))
    objs.append(cyl('lamp_base', 0.06, 0.1, o + V((2.2, -1.2, 0.78)), mat('brass', (0.7, 0.5, 0.2), 0.3, metal=0.9), seg=16))
    objs.append(sphere('lamp_glass', 0.07, o + V((2.2, -1.2, 0.95)), mat('lampglow', (1, 0.8, 0.5), 0.1, emit=(1.0, 0.7, 0.35), estr=8)))
    lib.light('lamp_light', 'POINT', o + V((2.2, -1.2, 1.0)), 80, col=(1.0, 0.72, 0.4), size=0.15)
    lib.light('room_fill', 'AREA', o + V((0, -1.5, 2.5)), 140, col=(1.0, 0.8, 0.6), size=3.0)
    return dict(objs=objs, season=season, season_mat=sm, chair=chair, bed=bed_, door=door, fire=fire, origin=o, fireplace=o + V((fx, 2.2, 0.5)))

def rocking_chair(name, loc, rot=0.0):
    root = lib.empty(name + '_ROOT')
    w = lib.wood_mat(name + '_w', (0.38, 0.22, 0.1), scale=8, rough=0.45)
    parts = []
    parts.append(box(name + '_seat', (0.5, 0.48, 0.05), (0, 0, 0.435), w, bevel=0.01))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box(f'{name}_leg{sx}{sy}', (0.04, 0.04, 0.38), (sx * 0.22, sy * 0.2, 0.235), w))
        # rockers: curved runners resting on the floor at their lowest point
        bm = bmesh.new(); rows = []
        for k in range(21):
            t = -1 + 2 * k / 20; y = t * 0.42; z = 0.045 + 0.06 * t * t
            rows.append((bm.verts.new((sx * 0.22 - 0.02, y, z - 0.045)), bm.verts.new((sx * 0.22 + 0.02, y, z - 0.045)),
                         bm.verts.new((sx * 0.22 + 0.02, y, z)), bm.verts.new((sx * 0.22 - 0.02, y, z))))
        for k in range(20):
            for i in range(4):
                i2 = (i + 1) % 4; bm.faces.new((rows[k][i], rows[k][i2], rows[k + 1][i2], rows[k + 1][i]))
        parts.append(lib.mesh_obj(f'{name}_rocker{sx}', bm, w))
        parts.append(box(f'{name}_arm{sx}', (0.05, 0.42, 0.04), (sx * 0.26, -0.02, 0.66), w))
        parts.append(box(f'{name}_armpost{sx}', (0.035, 0.035, 0.22), (sx * 0.26, -0.18, 0.55), w))
    for k in range(5):
        parts.append(box(f'{name}_slat{k}', (0.05, 0.03, 0.62), (-0.18 + 0.09 * k, 0.24, 0.76), w))
    parts.append(box(name + '_crest', (0.52, 0.04, 0.08), (0, 0.25, 1.1), w))
    parts.append(box(name + '_back_rail', (0.5, 0.04, 0.05), (0, 0.24, 0.48), w))
    for p in parts: p.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rot)
    root['seat_h'] = 0.46
    return root

def bed(name, loc):
    root = lib.empty(name + '_ROOT')
    w = lib.wood_mat(name + '_w', (0.33, 0.19, 0.09), scale=6)
    parts = [box(name + '_frame', (1.0, 2.0, 0.2), (0, 0, 0.3), w),
             box(name + '_head', (1.05, 0.06, 1.0), (0, 1.0, 0.5), w), box(name + '_foot', (1.05, 0.06, 0.6), (0, -1.0, 0.3), w)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box(f'{name}_post{sx}{sy}', (0.07, 0.07, 0.2), (sx * 0.48, sy * 0.95, 0.1), w))
    parts.append(box(name + '_mattress', (0.95, 1.9, 0.15), (0, 0, 0.475), mat(name + '_mt', (0.85, 0.82, 0.74), 0.9), bevel=0.04))
    parts.append(box(name + '_quilt', (0.98, 1.2, 0.03), (0, -0.33, 0.565), kit.fabric(name + '_q', (0.45, 0.18, 0.15), rough=0.9, noise=0.2, scale=60), bevel=0.012))
    parts.append(box(name + '_pillow', (0.6, 0.35, 0.12), (0, 0.72, 0.6), mat(name + '_pl', (0.92, 0.9, 0.86), 0.9), bevel=0.05))
    for p in parts: p.parent = root
    root.location = loc
    root['top'] = 0.55
    return root

def farmhouse_front(origin):
    """Outside the farmhouse: clapboard front wall with the door, a small porch step, the sign on a post,
    a barrel with the coin tin, grass and a dirt path. Door centre at origin + (0, 0); the wall faces -y."""
    o = V(origin); objs = []
    gr = bpy.data.materials.new('yard_m'); gr.use_nodes = True
    b = gr.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.2, 0.22, 0.12, 1); b.inputs['Roughness'].default_value = 0.95
    objs.append(lib.plane('yard', 60, 60, o + V((0, -20, 0)), gr))
    objs.append(lib.plane('path', 1.4, 20, o + V((0, -10.2, 0.003)), mat('path_m', (0.3, 0.25, 0.18), 0.95)))
    wall = lib.wood_mat('fr_wall', (0.82, 0.8, 0.74), scale=2.5, rough=0.8, planks=True)
    objs.append(box_mm('fr_wall_l', o + V((-6, 0.0, 0)), o + V((-0.55, 0.2, 3.0)), wall))
    objs.append(box_mm('fr_wall_r', o + V((0.55, 0.0, 0)), o + V((6, 0.2, 3.0)), wall))
    objs.append(box_mm('fr_wall_t', o + V((-0.55, 0.0, 2.1)), o + V((0.55, 0.2, 3.0)), wall))
    objs.append(box_mm('fr_inside', o + V((-0.55, 0.2, 0)), o + V((0.55, 0.6, 2.1)), mat('fr_dark', (0.06, 0.04, 0.03), 0.9)))
    dw = lib.wood_mat('fr_door', (0.28, 0.16, 0.08), scale=5, planks=True)
    door = box_mm('fr_door', o + V((0.5, 0.05, 0)), o + V((0.56, 1.0, 2.08)), dw)           # open, against the inside of the frame
    objs.append(door)
    trim = mat('fr_trim', (0.95, 0.95, 0.92), 0.6)
    objs.append(box_mm('fr_trim_l', o + V((-0.65, -0.04, 0)), o + V((-0.55, 0.0, 2.2)), trim))
    objs.append(box_mm('fr_trim_r', o + V((0.55, -0.04, 0)), o + V((0.65, 0.0, 2.2)), trim))
    objs.append(box_mm('fr_trim_t', o + V((-0.65, -0.04, 2.1)), o + V((0.65, 0.0, 2.2)), trim))
    step = box_mm('fr_step', o + V((-0.9, -0.6, 0)), o + V((0.9, 0.0, 0.15)), lib.wood_mat('step_w', (0.4, 0.3, 0.2), scale=4))
    objs.append(step)
    win = mat('fr_win', (0.12, 0.1, 0.08), 0.2, emit=(1.0, 0.7, 0.4), estr=0.6)
    for x in (-3.2, 3.2):
        objs.append(box_mm(f'fr_window{x}', o + V((x - 0.6, -0.02, 1.0)), o + V((x + 0.6, 0.0, 2.1)), win))
    # roof edge
    objs.append(box_mm('fr_eave', o + V((-6.3, -0.6, 3.0)), o + V((6.3, 0.4, 3.15)), mat('fr_roof', (0.2, 0.18, 0.17), 0.85)))
    # the sign on a post, left of the door
    post_w = lib.wood_mat('sign_post', (0.35, 0.25, 0.15), scale=8)
    objs.append(box_mm('sign_post', o + V((-1.45, -0.85, 0)), o + V((-1.37, -0.77, 1.35)), post_w))
    board = box_mm('sign_board', o + V((-2.05, -0.86, 1.0)), o + V((-0.77, -0.82, 1.55)), lib.wood_mat('sign_bd', (0.62, 0.52, 0.38), scale=6))
    objs.append(board)
    ink = mat('ink', (0.08, 0.05, 0.03), 0.8)
    objs.append(text3d('sign_t1', 'SEE JEROME', 0.13, o + V((-1.41, -0.861, 1.35)), ink, extrude=0.002))
    objs.append(text3d('sign_t2', '5 CENTS', 0.12, o + V((-1.41, -0.861, 1.16)), ink, extrude=0.002))
    # barrel with the tin on top, right of the door
    objs.append(cyl('barrel', 0.28, 0.8, o + V((1.15, -0.7, 0)), lib.wood_mat('barrel_w', (0.35, 0.22, 0.12), scale=6), seg=24))
    tin = cyl('tin', 0.07, 0.11, o + V((1.15, -0.7, 0.8)), mat('tin_m', (0.6, 0.6, 0.6), 0.35, metal=0.9), seg=20)
    objs.append(tin)
    return dict(objs=objs, door=V(o), tin_top=o + V((1.15, -0.7, 0.91)), step_top=0.15)

def coin(name, loc, rot=(0, 0, 0)):
    return cyl(name, 0.011, 0.0018, loc, mat('coin_m', (0.75, 0.6, 0.3), 0.3, metal=0.95), seg=16, rot=rot)

def document(name, loc, rot=(0, 0, 0)):
    """A handwritten government paper: parchment with ink lines and a seal."""
    root = lib.empty(name + '_ROOT')
    p = box(name + '_paper', (0.21, 0.003, 0.28), (0, 0, 0), mat('parchment', (0.85, 0.8, 0.65), 0.85)); p.parent = root
    ink = mat('ink', (0.08, 0.05, 0.03), 0.8)
    for k in range(9):
        ln = box(f'{name}_ln{k}', (0.15 - 0.02 * (k % 3), 0.0006, 0.004), (-0.01 * (k % 2), -0.0018, 0.1 - 0.022 * k), ink); ln.parent = root
    sl = cyl(name + '_seal', 0.018, 0.002, (0.06, -0.0016, -0.1), mat('seal', (0.55, 0.06, 0.05), 0.4), seg=16, rot=(math.pi / 2, 0, 0)); sl.parent = root
    root.location = loc; root.rotation_euler = rot
    return root

# ------------------------------------------------------------------ the grave on the hill
def grave_hill(origin):
    o = V(origin); objs = []
    gm = bpy.data.materials.new('hill_m'); gm.use_nodes = True
    nt = gm.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.0
    cr = nt.nodes.new('ShaderNodeMix'); cr.data_type = 'RGBA'; cr.inputs[6].default_value = (0.17, 0.19, 0.11, 1); cr.inputs[7].default_value = (0.28, 0.27, 0.17, 1)
    nt.links.new(nz.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.95
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    def hz(x, y): return 6.0 * math.exp(-((x / 22) ** 2 + (y / 16) ** 2)) - max(0.0, y - 8) * 0.4 + 0.15 * noise.noise(V((x * 0.3, y * 0.3, 2)))
    bm = bmesh.new(); N = 80; S = 90; rows = []
    for j in range(N + 1):
        r = []
        for i in range(N + 1):
            x = -S / 2 + S * i / N; y = -S / 2 + S * j / N
            r.append(bm.verts.new(o + V((x, y, max(hz(x, y), SEA - o.z - 3)))))
        rows.append(r)
    for j in range(N):
        for i in range(N):
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    hill = lib.mesh_obj('hill', bm, gm)
    for p in hill.data.polygons: p.use_smooth = True
    objs.append(hill)
    # review: no cross. One weathered stone headstone with a rounded top, sunk into the ground, the name cut into it
    stone = mat('headstone_m', (0.46, 0.45, 0.42), 0.85)
    hw, th, z0, zr = 0.28, 0.09, -0.25, 0.42            # half width, thickness, bottom (sunk), where the arch starts
    prof = [(-hw, z0), (hw, z0), (hw, zr)] + [(hw * math.cos(math.pi * k / 24), zr + hw * math.sin(math.pi * k / 24)) for k in range(1, 24)] + [(-hw, zr)]
    bm = bmesh.new()
    fr = [bm.verts.new((x, -th / 2, z)) for x, z in prof]; bk = [bm.verts.new((x, th / 2, z)) for x, z in prof]
    n = len(prof)
    bm.faces.new(fr[::-1]); bm.faces.new(bk)
    for i in range(n):
        bm.faces.new((fr[i], fr[(i + 1) % n], bk[(i + 1) % n], bk[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    hs = lib.mesh_obj('headstone', bm, stone); hs.location = o + V((0, 0, hz(0, 0)))
    md = hs.modifiers.new('bev', 'BEVEL'); md.width = 0.008; md.segments = 2
    objs.append(hs)
    ink = mat('carved', (0.08, 0.075, 0.07), 0.9)
    objs.append(text3d('stone_t1', 'JEROME', 0.1, o + V((0, -th / 2 - 0.0015, hz(0, 0) + 0.5)), ink, extrude=0.001))
    objs.append(text3d('stone_t2', '1912', 0.08, o + V((0, -th / 2 - 0.0015, hz(0, 0) + 0.36)), ink, extrude=0.001))
    mound = sphere('grave_mound', 1.0, o + V((0, -1.1, hz(0, -1.1) - 0.42)), mat('mound', (0.22, 0.2, 0.13), 0.95), seg=24, scale=(0.55, 1.0, 0.5))
    objs.append(mound)
    return dict(objs=objs, cross=o + V((0, 0, hz(0, 0) + 0.45)), hz=lambda x, y: o.z + hz(x - o.x, y - o.y))

# ------------------------------------------------------------------ the ghost ship
def ship(name, loc, rot=0.0):
    root = lib.empty(name + '_ROOT')
    dark = mat(name + '_m', (0.06, 0.06, 0.065), 0.8)
    sail = mat(name + '_sail', (0.55, 0.55, 0.53), 0.9)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
    for v in bm.verts: v.co = V((v.co.x * 2.2, v.co.y * 11, min(v.co.z, 0.3) * 2.2))
    h = lib.mesh_obj(name + '_hull', bm, dark); h.parent = root
    for k, (y, H) in enumerate(((-5, 14), (0, 17), (5, 13))):
        m = cyl(f'{name}_mast{k}', 0.18, H, (0, y, 0), dark, seg=8); m.parent = root
        for j in range(3):
            s = box(f'{name}_sail{k}{j}', (4.5 - j * 0.8, 0.08, 2.8 - j * 0.3), (0, y + 0.3, H * (0.35 + 0.22 * j)), sail); s.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rot)
    return root
