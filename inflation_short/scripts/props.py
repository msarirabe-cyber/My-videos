"""Code-built props (allowed small props) - real sizes, bevelled, real materials."""
import bpy, bmesh, math, random, numpy as np
from mathutils import Vector, Matrix, Euler
from lib import *
TEX = VID + '/tex/'

_C = {}
def cached(key, fn):
    try:
        _C[key].name
    except (KeyError, ReferenceError):
        _C[key] = fn()
    return _C[key]


def obj_from_bm(name, bm, mat=None, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o


def lathe(name, prof, seg=48, mat=None, cap_top=False):
    """profile [(r, z), ...] bottom->top revolved around Z"""
    bm = bmesh.new(); rings = []
    for (r, z) in prof:
        if r <= 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * j / seg), r * math.sin(2 * math.pi * j / seg), z)) for j in range(seg)])
    for k in range(len(rings) - 1):
        A, B = rings[k], rings[k + 1]
        for j in range(seg):
            if len(A) == 1:
                bm.faces.new((A[0], B[(j + 1) % seg], B[j]))
            elif len(B) == 1:
                bm.faces.new((A[j], A[(j + 1) % seg], B[0]))
            else:
                bm.faces.new((A[j], A[(j + 1) % seg], B[(j + 1) % seg], B[j]))
    return obj_from_bm(name, bm, mat)


def rbox(name, size, loc=(0, 0, 0), bevel=0.006, mat=None, seg=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    b = o.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
    o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    if mat: o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def cyl(name, r, h, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.003, seg=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=seg)
    o = bpy.context.object; o.name = name
    if bevel:
        b = o.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'
    o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    if mat: o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def parent_all(objs, name):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    for o in objs:
        if o.parent is None: o.parent = e
    return e


# ---------------------------------------------------------------- materials
def img_mat(name, folder, scale=1.0, tint=None, rough=None, coords='Object'):
    """Poly Haven texture set, box-projected"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs[coords], mp.inputs['Vector'])
    def t(f, cs):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(PH + folder + '/' + f, check_existing=True)
        n.image.colorspace_settings.name = cs; n.projection = 'BOX'; n.projection_blend = 0.25
        nt.links.new(mp.outputs[0], n.inputs[0]); return n
    d = t('diff.jpg', 'sRGB')
    if tint:
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.0; hs.inputs['Value'].default_value = 1.6
        nt.links.new(d.outputs[0], hs.inputs['Color'])
        nt.links.new(hs.outputs[0], mx.inputs['A']); mx.inputs['B'].default_value = (*tint, 1)
        nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    else:
        nt.links.new(d.outputs[0], b.inputs['Base Color'])
    if os.path.exists(PH + folder + '/rough.jpg'):
        r = t('rough.jpg', 'Non-Color'); nt.links.new(r.outputs[0], b.inputs['Roughness'])
    if os.path.exists(PH + folder + '/nor.jpg'):
        n = t('nor.jpg', 'Non-Color'); nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    if rough is not None and not b.inputs['Roughness'].links:
        b.inputs['Roughness'].default_value = rough
    return m


def wood(): return cached('wood', lambda: img_mat('wood', 'wood_table_worn', 2.0))
def iron(): return cached('iron', lambda: pbr('iron', (0.06, 0.06, 0.065), rough=0.45, metal=1.0, noise=0.35, noise_scale=30, bump=0.15))
def burlap(): return cached('burlap', lambda: img_mat('burlap', 'rough_linen', 2.5, tint=(0.36, 0.25, 0.13)))


def coin_mat(dull=0.0):
    key = 'coin_%.2f' % dull
    def mk():
        m = gold('coin_gold_%.2f' % dull, dull)
        nt = m.node_tree; b = nt.nodes['Principled BSDF']
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
        # object space: coin radius 0.012 -> map [-0.0122, 0.0122] to [0, 1]
        mp.inputs['Scale'].default_value = (1 / 0.0244, 1 / 0.0244, 1); mp.inputs['Location'].default_value = (0.5, 0.5, 0)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(TEX + 'coin_stamp.png', check_existing=True)
        im.image.colorspace_settings.name = 'Non-Color'; im.extension = 'CLIP'
        nt.links.new(mp.outputs[0], im.inputs[0])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.9; bp.inputs['Distance'].default_value = 0.0004
        nt.links.new(im.outputs[0], bp.inputs['Height'])
        old = b.inputs['Normal'].links
        if old: nt.links.new(old[0].from_socket, bp.inputs['Normal'])
        nt.links.new(bp.outputs[0], b.inputs['Normal'])
        return m
    return cached(key, mk)


# ---------------------------------------------------------------- coins
def coin_mesh():
    def mk():
        R = 0.012; t = 0.0011
        prof = [(0, -t * 0.8), (R * 0.86, -t * 0.8), (R * 0.88, -t), (R * 0.985, -t), (R, -t * 0.7), (R, t * 0.7), (R * 0.985, t), (R * 0.88, t), (R * 0.86, t * 0.8), (0, t * 0.8)]
        o = lathe('coin', prof, seg=56, mat=coin_mat())
        # flat faces on top/bottom: mark sharp via auto smooth by angle
        me = o.data; bpy.data.objects.remove(o)
        return me
    return cached('coin_mesh', mk)


def coin(name='coin', loc=(0, 0, 0), rot=(0, 0, 0), mat=None):
    o = bpy.data.objects.new(name, coin_mesh()); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    if mat is not None:
        o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = mat
    return o


def coin_pile(name, n=260, radius=0.13, seed=1, loc=(0, 0, 0), settle_frames=90, floor_z=0.0):
    """rigid-body settled pile of coins (no floating, no coins inside each other)"""
    import os, json
    kind = {260: 'pile', 520: 'pile', 14: 'handful', 120: 'heap'}[n]
    cache = VID + '/cache/pile_%s_%d_%d.json' % (kind, n, seed)
    if os.path.exists(cache):
        T = json.load(open(cache))
    else:
        T = settle_coins(n, radius, seed, settle_frames)
        os.makedirs(os.path.dirname(cache), exist_ok=True); json.dump(T, open(cache, 'w'))
    objs = []
    for i, (p, q) in enumerate(T):
        o = coin('%s_%03d' % (name, i))
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q
        o.location = (p[0], p[1], p[2])
        objs.append(o)
    e = parent_all(objs, name); e.location = loc
    return e


def settle_coins(n, radius, seed, frames):
    raise RuntimeError('run sim_piles.py first to make the pile cache')


def coin_stack(name, n, loc=(0, 0, 0), jitter=0.0006, seed=3):
    rnd = random.Random(seed); objs = []
    for i in range(n):
        o = coin('%s_%02d' % (name, i), loc=(rnd.uniform(-jitter, jitter), rnd.uniform(-jitter, jitter), 0.0011 + i * 0.00222),
                 rot=(0, 0, rnd.uniform(0, 6.28)))
        objs.append(o)
    e = parent_all(objs, name); e.location = loc
    return e


def coin_sack(name='sack', loc=(0, 0, 0), open_top=True):
    prof = [(0.0, 0.0), (0.13, 0.0), (0.18, 0.015), (0.21, 0.06), (0.215, 0.13), (0.2, 0.2), (0.16, 0.26), (0.1, 0.3), (0.055, 0.32),
            (0.05, 0.345), (0.07, 0.37), (0.1, 0.395), (0.115, 0.41)]
    o = lathe(name, prof, seg=72, mat=burlap())
    rnd = random.Random(7)
    for v in o.data.vertices:
        a = math.atan2(v.co.y, v.co.x); z = v.co.z
        r = math.hypot(v.co.x, v.co.y)
        if r < 1e-6: continue
        # gathered folds at the neck, soft bulges on the body, slumped to one side
        k = math.exp(-((z - 0.33) / 0.05) ** 2)
        f = 1 + 0.18 * k * math.sin(a * 11) + 0.05 * (1 - k) * math.sin(a * 3 + z * 20) * (z > 0.03)
        v.co.x *= f; v.co.y *= f
        v.co.x += 0.03 * (z / 0.4) ** 2
    tx = bpy.data.textures.new(name + '_n', 'CLOUDS'); tx.noise_scale = 0.06
    d = o.modifiers.new('disp', 'DISPLACE'); d.texture = tx; d.strength = 0.015; d.texture_coords = 'OBJECT'
    s_ = o.modifiers.new('solid', 'SOLIDIFY'); s_.thickness = 0.004
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 2
    bpy.ops.mesh.primitive_torus_add(major_radius=0.058, minor_radius=0.007, location=(0.026, 0, 0.335))
    rope = bpy.context.object; rope.name = name + '_rope'
    rope.data.materials.append(cached('rope', lambda: img_mat('rope', 'rough_linen', 25, tint=(0.42, 0.32, 0.18))))
    bpy.ops.object.shade_smooth()
    e = parent_all([o, rope], name + '_grp'); e.location = loc
    return e


# ---------------------------------------------------------------- bread
def crust_mat():
    def mk():
        m = bpy.data.materials.new('crust'); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes['Principled BSDF']
        tc = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.15; ramp.color_ramp.elements[0].color = (0.55, 0.33, 0.13, 1)
        ramp.color_ramp.elements[1].position = 0.85; ramp.color_ramp.elements[1].color = (0.24, 0.1, 0.035, 1)
        nt.links.new(sep.outputs['Z'], ramp.inputs[0])
        vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 9
        nt.links.new(tc.outputs['Generated'], vo.inputs['Vector'])
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 40; n.inputs['Detail'].default_value = 12
        nt.links.new(tc.outputs['Generated'], n.inputs['Vector'])
        # flour dust patches
        n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 6
        nt.links.new(tc.outputs['Generated'], n2.inputs['Vector'])
        fr = nt.nodes.new('ShaderNodeMapRange'); fr.inputs['From Min'].default_value = 0.55; fr.inputs['From Max'].default_value = 0.75
        nt.links.new(n2.outputs['Fac'], fr.inputs['Value'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['B'].default_value = (0.85, 0.8, 0.7, 1)
        nt.links.new(ramp.outputs[0], mx.inputs['A']); nt.links.new(fr.outputs[0], mx.inputs['Factor'])
        # cracks a bit lighter
        cr = nt.nodes.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.0; cr.inputs['From Max'].default_value = 0.04
        nt.links.new(vo.outputs['Distance'], cr.inputs['Value'])
        mx2 = nt.nodes.new('ShaderNodeMix'); mx2.data_type = 'RGBA'; mx2.inputs['A'].default_value = (0.7, 0.5, 0.26, 1)
        nt.links.new(cr.outputs[0], mx2.inputs['Factor']); nt.links.new(mx.outputs[2], mx2.inputs['B'])
        nt.links.new(mx2.outputs[2], b.inputs['Base Color'])
        ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'
        nt.links.new(cr.outputs[0], ad.inputs[0]); nt.links.new(n.outputs['Fac'], ad.inputs[1])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.002
        nt.links.new(ad.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
        b.inputs['Roughness'].default_value = 0.6
        b.inputs['Subsurface Weight'].default_value = 0.05
        return m
    return cached('crust', mk)


def loaf(name='loaf', loc=(0, 0, 0), rz=0.0, kind='round', seed=0):
    """crusty loaf ~22 cm round boule or 30 cm oval, flat bottom, scored top"""
    rnd = random.Random(seed)
    if kind == 'round':
        R, L, H = 0.105, 0.105, 0.085
    else:
        R, L, H = 0.075, 0.15, 0.075
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        if z < -0.25:
            z = -0.25 - (z + 0.25) * 0.08     # flat bottom
        zz = (z + 0.25) / 1.25                 # 0 bottom .. 1 top
        # scoring: 2-3 slashes on the top
        cut = 0.0
        if kind == 'round':
            for a in (0.0, math.pi / 2):
                d = abs(x * math.cos(a) + y * math.sin(a))
                if zz > 0.55: cut += 0.09 * math.exp(-(d / 0.07) ** 2) * (zz - 0.55) / 0.45
        else:
            for k in (-0.45, 0.0, 0.45):
                d = abs((y - k) * 0.9 - x * 0.5)
                if zz > 0.5 and abs(x) < 0.7: cut += 0.1 * math.exp(-(d / 0.07) ** 2) * (zz - 0.5) / 0.5
        s = 1 - cut
        v.co = Vector((x * R * s * (1 + 0.03 * rnd.uniform(-1, 1)), y * L * s, (z + 0.25) / 1.25 * H * (s if zz > 0.5 else 1)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(name, bm, crust_mat())
    tx = bpy.data.textures.new(name + '_n', 'CLOUDS'); tx.noise_scale = 0.03
    d = o.modifiers.new('disp', 'DISPLACE'); d.texture = tx; d.strength = 0.003; d.texture_coords = 'OBJECT'; d.mid_level = 0.5
    o.location = loc; o.rotation_euler = (0, 0, rz)
    return o


# ---------------------------------------------------------------- counter
def bread_counter(name='counter', loc=(0, 0, 0), rz=0.0, L=1.9, D=0.62, H=0.95):
    w = wood(); objs = []
    top_t = 0.06
    # top: 4 planks with small gaps
    n = 4; pw = (D - 0.006 * (n - 1)) / n
    for k in range(n):
        y = -D / 2 + pw / 2 + k * (pw + 0.006)
        objs.append(rbox(name + '_top%d' % k, (L, pw, top_t), (0, y, H - top_t / 2), 0.008, w))
    # front panel of vertical planks
    nf = 12; fw = (L - 0.1) / nf
    for k in range(nf):
        x = -L / 2 + 0.05 + fw / 2 + k * fw
        objs.append(rbox(name + '_f%d' % k, (fw - 0.004, 0.03, H - top_t - 0.03), (x, -D / 2 + 0.06, (H - top_t - 0.03) / 2 + 0.03), 0.006, w))
    # legs + side panels + rail
    for sx in (-1, 1):
        for sy in (-1, 1):
            objs.append(rbox(name + '_leg', (0.08, 0.08, H - top_t), (sx * (L / 2 - 0.06), sy * (D / 2 - 0.06), (H - top_t) / 2), 0.008, w))
        objs.append(rbox(name + '_side', (0.03, D - 0.16, H - top_t - 0.1), (sx * (L / 2 - 0.06), 0, (H - top_t) / 2 + 0.02), 0.006, w))
    objs.append(rbox(name + '_shelf', (L - 0.2, D - 0.16, 0.03), (0, 0.02, 0.22), 0.006, w))
    e = parent_all(objs, name); e.location = loc; e.rotation_euler = (0, 0, rz)
    e['top_z'] = H
    return e


# ---------------------------------------------------------------- coin press
def coin_press(name='press', loc=(0, 0, 0), rz=0.0):
    """medieval screw coining press (balancier): oak frame, iron screw, weighted lever arm"""
    w = wood(); fe = iron(); objs = []
    objs.append(rbox(name + '_base', (0.8, 0.5, 0.16), (0, 0, 0.08), 0.012, w))
    for sx in (-1, 1):
        objs.append(rbox(name + '_post', (0.13, 0.15, 1.05), (sx * 0.27, 0, 0.16 + 0.525), 0.012, w))
        # iron straps
        for z in (0.35, 0.9):
            objs.append(rbox(name + '_strap', (0.142, 0.162, 0.03), (sx * 0.27, 0, z), 0.003, fe))
        for z in (0.35, 0.9):
            for sy in (-1, 1):
                objs.append(cyl(name + '_rivet', 0.009, 0.006, (sx * 0.27, sy * 0.082, z), (math.pi / 2, 0, 0), fe, 0.002, 16))
    objs.append(rbox(name + '_beam', (0.78, 0.2, 0.18), (0, 0, 1.21 + 0.09), 0.014, w))
    objs.append(rbox(name + '_nut', (0.42, 0.18, 0.1), (0, 0, 1.0), 0.01, w))
    # screw with real thread (screw modifier on a profile)
    bm = bmesh.new()
    prof = [(0.03, 0.0), (0.042, 0.006), (0.042, 0.01), (0.03, 0.016)]
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for a, b in zip(vs[:-1], vs[1:]): bm.edges.new((a, b))
    sc = obj_from_bm(name + '_screw', bm, fe)
    m = sc.modifiers.new('screw', 'SCREW'); m.angle = 2 * math.pi; m.screw_offset = 0.032; m.iterations = 18; m.steps = 32; m.render_steps = 32
    m.use_merge_vertices = True
    sc.location = (0, 0, 0.62)
    objs.append(sc)
    objs.append(cyl(name + '_core', 0.031, 0.62, (0, 0, 0.62 + 0.31), mat=fe))
    # lever arm on top with ball weights
    objs.append(cyl(name + '_hub', 0.06, 0.08, (0, 0, 1.44), mat=fe))
    objs.append(cyl(name + '_core2', 0.031, 0.2, (0, 0, 1.34), mat=fe))
    objs.append(cyl(name + '_arm', 0.016, 1.5, (0, 0, 1.44), (0, math.pi / 2, 0), fe))
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.075, location=(sx * 0.78, 0, 1.44), segments=32, ring_count=16)
        b = bpy.context.object; b.name = name + '_ball'; b.data.materials.append(fe); bpy.ops.object.shade_smooth(); objs.append(b)
    # ram + upper die, lower die on an anvil block
    objs.append(cyl(name + '_ram', 0.05, 0.12, (0, 0, 0.56), mat=fe))
    objs.append(cyl(name + '_die_u', 0.02, 0.05, (0, 0, 0.475), mat=fe, bevel=0.002))
    objs.append(cyl(name + '_anvil', 0.07, 0.24, (0, 0, 0.16 + 0.12), mat=fe))
    objs.append(cyl(name + '_die_l', 0.02, 0.04, (0, 0, 0.4 + 0.02), mat=fe, bevel=0.002))
    c = coin(name + '_blank', loc=(0, 0, 0.44 + 0.0011)); objs.append(c)
    e = parent_all(objs, name); e.location = loc; e.rotation_euler = (0, 0, rz)
    e['moving'] = [sc.name, name + '_core', name + '_hub', name + '_core2', name + '_arm', name + '_ball', name + '_ram', name + '_die_u']
    return e


# ---------------------------------------------------------------- furnace + crucible + ladle
def molten_mat(name, col, glow, strength):
    m = pbr(name, col, rough=0.12, metal=1.0, noise=0.2, noise_scale=12)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (*glow, 1); b.inputs['Emission Strength'].default_value = strength
    return m


def furnace(name='furnace', loc=(0, 0, 0)):
    brick = cached('brick', lambda: img_mat('brick', 'brick_wall_02', 1.6, tint=(0.32, 0.17, 0.11)))
    objs = []
    prof = [(0.0, 0.0), (0.42, 0.0), (0.44, 0.02), (0.44, 0.68), (0.42, 0.7), (0.3, 0.7), (0.28, 0.68), (0.28, 0.45), (0.0, 0.45)]
    f = lathe(name + '_body', prof, seg=48, mat=brick); objs.append(f)
    b = f.modifiers.new('bevel', 'BEVEL'); b.width = 0.01; b.segments = 2; b.limit_method = 'ANGLE'
    # glowing coals
    coal = cached('coal', lambda: _coal_mat())
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.04)
    me = bpy.data.meshes.new('coal'); bm.to_mesh(me); bm.free(); me.materials.append(coal)
    rnd = random.Random(5)
    for i in range(70):
        a = rnd.uniform(0, 6.28); r = 0.15 + 0.1 * math.sqrt(rnd.random())   # ring around the crucible
        o = bpy.data.objects.new(name + '_coal', me); bpy.context.scene.collection.objects.link(o)
        o.location = (r * math.cos(a), r * math.sin(a), 0.47 + rnd.uniform(0, 0.03)); o.rotation_euler = (rnd.uniform(0, 3), rnd.uniform(0, 3), 0)
        s = rnd.uniform(0.6, 1.2); o.scale = (s, s * 0.8, s * 0.6); objs.append(o)
    l = bpy.data.lights.new(name + '_glow', 'POINT'); l.energy = 12; l.color = (1.0, 0.45, 0.12); l.shadow_soft_size = 0.2
    lo = bpy.data.objects.new(name + '_glow', l); bpy.context.scene.collection.objects.link(lo); lo.location = (0.2, 0, 0.52); objs.append(lo)
    e = parent_all(objs, name); e.location = loc
    return e


def _coal_mat():
    m = bpy.data.materials.new('coal'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.03, 0.025, 0.02, 1); b.inputs['Roughness'].default_value = 0.9
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = 0.5; r.inputs['From Max'].default_value = 0.7
    r.inputs['To Max'].default_value = 2.5
    nt.links.new(n.outputs['Fac'], r.inputs['Value'])
    b.inputs['Emission Color'].default_value = (1.0, 0.3, 0.05, 1)
    nt.links.new(r.outputs[0], b.inputs['Emission Strength'])
    return m


def crucible(name='crucible', loc=(0, 0, 0), fill=0.5, grey=0.0):
    clay = cached('clay', lambda: pbr('clay', (0.07, 0.055, 0.045), rough=0.85, noise=0.4, noise_scale=20, bump=0.3))
    prof = [(0.0, 0.0), (0.06, 0.0), (0.075, 0.01), (0.095, 0.06), (0.11, 0.15), (0.115, 0.2), (0.12, 0.21), (0.105, 0.21), (0.1, 0.2),
            (0.095, 0.15), (0.08, 0.06), (0.06, 0.02), (0.0, 0.02)]
    c = lathe(name, prof, seg=48, mat=clay)
    zf = 0.02 + fill * 0.17
    rf = 0.06 + (0.098 - 0.06) * fill + 0.004
    bpy.ops.mesh.primitive_circle_add(radius=rf, vertices=48, fill_type='NGON', location=(0, 0, zf))
    s = bpy.context.object; s.name = name + '_melt'
    s.data.materials.append(molten_gold_mat(grey))
    s.parent = c
    c.location = loc
    return c


def molten_gold_mat(grey=0.0):
    key = 'molten_%.2f' % grey
    col = tuple((1.0, 0.62, 0.18)[i] * (1 - grey) + (0.55, 0.55, 0.55)[i] * grey for i in range(3))
    glow = tuple((1.0, 0.5, 0.1)[i] * (1 - grey) + (0.9, 0.6, 0.35)[i] * grey for i in range(3))
    return cached(key, lambda: molten_mat('molten_%.2f' % grey, col, glow, 2.5 - grey))


def ladle(name='ladle', loc=(0, 0, 0), rot=(0, 0, 0), metal_fill=True):
    fe = iron(); objs = []
    prof = [(0.0, 0.0), (0.03, 0.002), (0.05, 0.015), (0.06, 0.035), (0.062, 0.05), (0.057, 0.05), (0.055, 0.036), (0.045, 0.018), (0.0, 0.006)]
    bowl = lathe(name + '_bowl', prof, seg=40, mat=fe); objs.append(bowl)
    h = cyl(name + '_handle', 0.009, 0.75, (0.06 + 0.375, 0, 0.048), (0, math.pi / 2 + 0.25, 0), fe); objs.append(h)
    h.location = (0.055 + 0.37 * math.cos(0.25), 0, 0.048 + 0.37 * math.sin(0.25))
    g = cyl(name + '_grip', 0.016, 0.2, (0, 0, 0), (0, math.pi / 2 + 0.25, 0), wood())
    g.location = (0.055 + 0.66 * math.cos(0.25), 0, 0.048 + 0.66 * math.sin(0.25)); objs.append(g)
    if metal_fill:
        bpy.ops.mesh.primitive_circle_add(radius=0.052, vertices=40, fill_type='NGON', location=(0, 0, 0.035))
        s = bpy.context.object; s.name = name + '_metal'
        s.data.materials.append(cached('molten_grey', lambda: molten_mat('molten_grey', (0.5, 0.52, 0.55), (0.8, 0.45, 0.2), 0.6)))
        objs.append(s)
    e = parent_all(objs, name); e.location = loc; e.rotation_euler = rot
    return e


# ---------------------------------------------------------------- notes, press, mattress, bars
def note_mat(which='a'):
    def mk():
        m = bpy.data.materials.new('note_' + which); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes['Principled BSDF']
        im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(TEX + 'note_%s.png' % which, check_existing=True)
        tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['UV'], im.inputs[0])
        nt.links.new(im.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.75
        b.inputs['Sheen Weight'].default_value = 0.2
        return m
    return cached('note_' + which, mk)


def note(name='note', loc=(0, 0, 0), rot=(0, 0, 0), bend=0.0, which='a'):
    """one banknote 156x66 mm, slightly curled paper"""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=16, y_segments=6, size=0.5)
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = (l.vert.co.x + 0.5, l.vert.co.y + 0.5)
    for v in bm.verts:
        x, y = v.co.x * 0.156, v.co.y * 0.066
        v.co = Vector((x, y, bend * (x / 0.078) ** 2 * 0.01))
    o = obj_from_bm(name, bm, note_mat(which))
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.0002
    o.location = loc; o.rotation_euler = rot
    return o


def note_stack(name='notes', loc=(0, 0, 0), h=0.04, rz=0.0, which='a', band=True):
    """stack/bundle of notes: top note + paper-edge sides + a plain paper band"""
    objs = []
    edge = cached('note_edge', lambda: _edge_mat())
    b = rbox(name + '_block', (0.155, 0.065, h - 0.0004), (0, 0, (h - 0.0004) / 2), 0.0015, edge); objs.append(b)
    objs.append(note(name + '_top', (0, 0, h), which=which))
    if band:
        bandm = cached('band', lambda: pbr('band', (0.75, 0.68, 0.5), rough=0.8))
        objs.append(rbox(name + '_band', (0.03, 0.0665, h + 0.0008), (0, 0, h / 2 + 0.0001), 0.0008, bandm))
    e = parent_all(objs, name); e.location = loc; e.rotation_euler = (0, 0, rz)
    return e


def _edge_mat():
    m = bpy.data.materials.new('note_edge'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(TEX + 'note_edge.png', check_existing=True)
    im.projection = 'BOX'; im.projection_blend = 0.1
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (5, 5, 25)
    nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], im.inputs[0])
    nt.links.new(im.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
    return m


def printing_press(name='printer', loc=(0, 0, 0), rz=0.0):
    """modern sheet-fed offset press (generic, no logos): feeder, 4 printing units, delivery.
    Runs along +X; operator side is -Y."""
    paint = cached('press_paint', lambda: pbr('press_paint', (0.55, 0.56, 0.55), rough=0.35, noise=0.05, noise_scale=8))
    accent = cached('press_accent', lambda: pbr('press_accent', (0.05, 0.22, 0.4), rough=0.35))
    steel = cached('steel', lambda: pbr('steel', (0.6, 0.6, 0.62), rough=0.22, metal=1.0, noise=0.1, noise_scale=60))
    rubber = cached('rubber', lambda: pbr('rubber', (0.02, 0.02, 0.025), rough=0.55))
    dark = cached('press_dark', lambda: pbr('press_dark', (0.08, 0.08, 0.09), rough=0.5))
    objs = []
    objs.append(rbox(name + '_plinth', (4.4, 1.5, 0.12), (0, 0, 0.06), 0.01, dark))
    # feeder with a paper pile
    objs.append(rbox(name + '_feeder', (0.8, 1.3, 1.3), (-1.85, 0, 0.12 + 0.65), 0.03, paint))
    objs.append(rbox(name + '_pile', (0.6, 0.85, 0.25), (-1.85, -0.0, 0.12 + 0.2), 0.002, cached('paper', lambda: pbr('paper', (0.85, 0.85, 0.82), 0.8))))
    # four printing units, each: lower body, rounded hood, exposed rollers in the gap between units
    for k in range(4):
        x = -1.15 + k * 0.72
        objs.append(rbox(name + '_unit%d' % k, (0.6, 1.3, 1.25), (x, 0, 0.12 + 0.625), 0.04, paint))
        objs.append(rbox(name + '_band%d' % k, (0.605, 1.305, 0.08), (x, 0, 0.12 + 1.05), 0.02, accent))
        objs.append(cyl(name + '_hood%d' % k, 0.3, 1.3, (x, 0, 1.37), (math.pi / 2, 0, 0), paint, 0.02, 48))
        objs.append(cyl(name + '_cyl%d' % k, 0.075, 1.1, (x + 0.36, 0, 0.95), (math.pi / 2, 0, 0), steel, 0.004, 48))
        objs.append(cyl(name + '_ink%d' % k, 0.045, 1.1, (x + 0.36, 0, 1.12), (math.pi / 2, 0, 0), rubber, 0.004, 32))
        for sy in (-1, 1):
            objs.append(cyl(name + '_door%d' % k, 0.17, 0.02, (x, sy * 0.66, 0.6), (math.pi / 2, 0, 0), dark, 0.004, 48))
            objs.append(cyl(name + '_dorl%d' % k, 0.13, 0.024, (x, sy * 0.66, 0.6), (math.pi / 2, 0, 0), paint, 0.004, 48))
    # delivery: open frame with chain, sheets come out on the tray
    objs.append(rbox(name + '_deliv', (0.9, 1.3, 0.5), (1.75, 0, 0.12 + 0.25), 0.02, paint))
    for sy in (-1, 1):
        objs.append(rbox(name + '_dframe', (0.9, 0.08, 0.9), (1.75, sy * 0.61, 0.12 + 0.95), 0.015, accent))
    objs.append(rbox(name + '_tray', (0.75, 1.0, 0.03), (1.75, 0, 0.66), 0.006, steel))
    for i in range(10):
        objs.append(note_sheet(name + '_out%d' % i, (1.75, 0, 0.678 + i * 0.0012), rz=random.Random(i).uniform(-0.02, 0.02)))
    # control console on the operator side (screen and buttons, no text)
    objs.append(rbox(name + '_ctrl', (0.45, 0.25, 1.1), (-0.4, -0.95, 0.55), 0.02, paint))
    objs.append(rbox(name + '_screen', (0.36, 0.012, 0.24), (-0.4, -1.081, 0.9), 0.003, cached('screen', lambda: _screen_mat())))
    for k, col in enumerate([(0.0, 0.5, 0.1), (0.7, 0.05, 0.03), (0.8, 0.6, 0.05)]):
        objs.append(cyl(name + '_btn', 0.018, 0.014, (-0.5 + k * 0.1, -1.081, 0.7), (math.pi / 2, 0, 0), pbr('btn%d' % k, col, 0.3), 0.003, 24))
    e = parent_all(objs, name); e.location = loc; e.rotation_euler = (0, 0, rz)
    return e


def sheet_mat():
    """an uncut printed sheet: 3 x 4 generic notes"""
    def mk():
        m = bpy.data.materials.new('sheet'); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes['Principled BSDF']
        im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(TEX + 'note_a.png', check_existing=True)
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3, 4, 1)
        nt.links.new(tc.outputs['UV'], mp.inputs[0]); nt.links.new(mp.outputs[0], im.inputs[0])
        nt.links.new(im.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.7
        return m
    return cached('sheet', mk)


def note_sheet(name, loc=(0, 0, 0), rz=0.0, bend=0.0):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=12, y_segments=12, size=0.5)
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x + 0.5, l.vert.co.y + 0.5)
    for v in bm.verts:
        x, y = v.co.x * 0.48, v.co.y * 0.28 * 4 / 3 * 0.66 / 0.66
        v.co = Vector((x, y * 1.0, bend * x * x))
    o = obj_from_bm(name, bm, sheet_mat())
    o.scale = (1, 0.264 / 0.373 * 1.0, 1)
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.0003
    o.location = loc; o.rotation_euler = (0, 0, rz)
    return o


def _screen_mat():
    m = pbr('screen', (0.02, 0.03, 0.04), rough=0.1)
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (0.1, 0.35, 0.45, 1); b.inputs['Emission Strength'].default_value = 0.6
    return m


def mattress(name='mattress', loc=(0, 0, 0), size=(1.9, 1.4, 0.22), rz=0.0):
    L, W, H = size
    tick = cached('tick', lambda: fabric('tick', (0.78, 0.76, 0.72), rough=0.85, scale=700))
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object; o.name = name; o.scale = (L, W, H); bpy.ops.object.transform_apply(scale=True)
    b = o.modifiers.new('bev', 'BEVEL'); b.width = 0.05; b.segments = 6
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 2; sub.render_levels = 2
    # quilting dimples
    tx = bpy.data.textures.new(name + '_q', 'VORONOI'); tx.noise_scale = 0.12; tx.distance_metric = 'DISTANCE'
    d = o.modifiers.new('quilt', 'DISPLACE'); d.texture = tx; d.strength = -0.012; d.texture_coords = 'OBJECT'; d.direction = 'Z'
    o.data.materials.append(tick); bpy.ops.object.shade_smooth()
    o.location = (loc[0], loc[1], loc[2] + H / 2); o.rotation_euler = (0, 0, rz)
    return o


def gold_bar(name='bar', loc=(0, 0, 0), rz=0.0):
    """small gold bar 80 x 40 x 18 mm, tapered sides, plain (no marks)"""
    bm = bmesh.new()
    a, b2, h = (0.04, 0.02), (0.034, 0.015), 0.018
    pts = [(-a[0], -a[1], 0), (a[0], -a[1], 0), (a[0], a[1], 0), (-a[0], a[1], 0),
           (-b2[0], -b2[1], h), (b2[0], -b2[1], h), (b2[0], b2[1], h), (-b2[0], b2[1], h)]
    v = [bm.verts.new(p) for p in pts]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        bm.faces.new([v[i] for i in f])
    o = obj_from_bm(name, bm, cached('bar_gold', lambda: gold('bar_gold')), smooth=False)
    bv = o.modifiers.new('bev', 'BEVEL'); bv.width = 0.002; bv.segments = 3
    o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    o.location = loc; o.rotation_euler = (0, 0, rz)
    return o
