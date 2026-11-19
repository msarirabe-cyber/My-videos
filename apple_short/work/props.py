"""Props: apple (big/tiny), taxis, billboards, street furniture, snow dressing."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix, Euler
from lib import *
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def append_obj(blend, name):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n == name]
    o = dst.objects[0]; link(o); return o


def apple(height, name='apple'):
    """Unit-height scanned apple (origin at bottom centre), scaled to `height` metres."""
    o = append_obj(os.path.join(HERE, 'cache', 'apple.blend'), 'apple')
    o.name = name
    o.data = o.data.copy()
    o.scale = (height, height, height)
    return o


def apple_material_punch(o, sat=1.35, val=0.95):
    m = o.active_material.copy(); o.data.materials[0] = m
    nt = m.node_tree
    bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    lk = bsdf.inputs['Base Color'].links[0]
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val
    nt.links.new(lk.from_socket, hs.inputs['Color']); nt.links.new(hs.outputs[0], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.32; bsdf.inputs['Coat Weight'].default_value = 0.25
    return m


def _box(name, size, loc, bevel=0.0, segs=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = segs; b.limit_method = 'ANGLE'
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    return o


_TAXI_MATS = {}


def _taxi_mats():
    if _TAXI_MATS: return _TAXI_MATS
    _TAXI_MATS['paint'] = principled('taxi_yellow', (0.95, 0.62, 0.02), 0.25)
    _TAXI_MATS['paint'].node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.8
    _TAXI_MATS['glass'] = principled('taxi_glass', (0.02, 0.025, 0.03), 0.03, 0.2)
    _TAXI_MATS['tire'] = principled('tire', (0.02, 0.02, 0.02), 0.85)
    _TAXI_MATS['rim'] = principled('rim', (0.6, 0.6, 0.62), 0.25, 1.0)
    _TAXI_MATS['black'] = principled('trim', (0.015, 0.015, 0.015), 0.5)
    _TAXI_MATS['head'] = principled('headlight', (1, 1, 1), 0.1, emit=(1, 0.97, 0.9), estr=6)
    _TAXI_MATS['tail'] = principled('taillight', (0.5, 0.0, 0.0), 0.2, emit=(1, 0.05, 0.02), estr=3)
    img = Image.new('RGB', (256, 64), (250, 245, 230)); d = ImageDraw.Draw(img)
    d.text((128, 32), 'TAXI', font=ImageFont.truetype(FONT, 46), fill=(20, 20, 20), anchor='mm')
    p = os.path.join(HERE, 'tex', 'taxi_sign.png'); img.save(p)
    m, nt, out = node_mat('taxi_sign'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(p); nt.links.new(t.outputs[0], b.inputs['Base Color']); nt.links.new(t.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.5; nt.links.new(b.outputs[0], out.inputs[0])
    _TAXI_MATS['sign'] = m
    return _TAXI_MATS


def taxi(name='taxi'):
    """NYC-style yellow cab (generic sedan), ~4.9 m long, facing +Y, origin on the ground at the centre."""
    M = _taxi_mats()
    parts = []
    body = _box(name + '_body', (1.84, 4.85, 0.62), (0, 0, 0.62), 0.12); assign(body, M['paint']); parts.append(body)
    # cabin: tapered box
    cab = _box(name + '_cab', (1.6, 2.5, 0.52), (0, -0.25, 1.17), 0.1)
    for v in cab.data.vertices:
        if v.co.z > 0:
            v.co.x *= 0.88; v.co.y = v.co.y * 0.72 - 0.05
    assign(cab, M['glass']); parts.append(cab)
    roof = _box(name + '_roof', (1.38, 1.7, 0.06), (0, -0.3, 1.43), 0.03); assign(roof, M['paint']); parts.append(roof)
    # pillars (B pillar) in paint
    for x in (-0.76, 0.76):
        p = _box(name + '_pil', (0.06, 0.12, 0.5), (x * 0.95, -0.25, 1.17)); assign(p, M['paint']); parts.append(p)
    sign = _box(name + '_sign', (0.7, 0.22, 0.26), (0, -0.3, 1.6), 0.03); assign(sign, M['sign']); parts.append(sign)
    stripe = _box(name + '_stripe', (1.86, 4.3, 0.07), (0, 0, 0.72)); assign(stripe, M['black']); parts.append(stripe)
    bump = _box(name + '_bumper', (1.8, 4.95, 0.16), (0, 0, 0.36), 0.05); assign(bump, M['black']); parts.append(bump)
    for x in (-0.6, 0.6):
        h = _box(name + '_hl', (0.34, 0.06, 0.12), (x, 2.43, 0.72), 0.02); assign(h, M['head']); parts.append(h)
        t = _box(name + '_tl', (0.34, 0.06, 0.14), (x, -2.43, 0.74), 0.02); assign(t, M['tail']); parts.append(t)
    wheels = []
    for x in (-0.82, 0.82):
        for y in (-1.45, 1.5):
            bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.34, depth=0.24, location=(x, y, 0.34), rotation=(0, math.pi / 2, 0))
            w = bpy.context.active_object; w.name = name + '_wheel'; assign(w, M['tire']); w.data.polygons.foreach_set('use_smooth', [True] * len(w.data.polygons))
            bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.2, depth=0.02, location=(x + (0.115 if x > 0 else -0.115), y, 0.34), rotation=(0, math.pi / 2, 0))
            r = bpy.context.active_object; assign(r, M['rim'])
            r.parent = w; r.matrix_parent_inverse = w.matrix_world.inverted()
            wheels.append(w)
    root = bpy.data.objects.new(name, None); link(root)
    for p in parts + wheels:
        p.parent = root
    return root, wheels


def billboard_image(path, kind, seed=0, size=(1024, 512)):
    W, H = size
    rnd = random.Random(seed)
    themes = {
        'show': ((140, 10, 40), (255, 210, 60), ['BROADWAY', 'TONIGHT'], 'THE MUSICAL'),
        'cola': ((200, 20, 20), (255, 255, 255), ['FIZZ', 'COLA'], 'ICE COLD'),
        'phone': ((10, 10, 30), (80, 200, 255), ['NEW', 'PHONE X'], 'PRE-ORDER NOW'),
        'sale': ((255, 200, 0), (20, 20, 20), ['BIG', 'SALE'], '50% OFF'),
        'movie': ((20, 30, 80), (255, 120, 20), ['SKY', 'CHASE'], 'IN THEATERS FRIDAY'),
        'news': ((0, 90, 160), (255, 255, 255), ['NYC', 'NEWS 24'], 'LIVE'),
        'shoe': ((255, 80, 160), (255, 255, 255), ['RUN', 'FASTER'], 'NEW SNEAKERS'),
        'burger': ((255, 140, 0), (110, 20, 10), ['MEGA', 'BURGER'], 'OPEN 24H'),
    }
    bg, fg, words, sub = themes[kind]
    img = Image.new('RGB', (W, H), bg); d = ImageDraw.Draw(img)
    # gradient + shapes
    for i in range(H):
        k = i / H
        d.line([(0, i), (W, i)], fill=tuple(int(c * (1.15 - 0.4 * k)) if c < 220 else c for c in bg))
    for _ in range(6):
        x, y, r = rnd.randint(0, W), rnd.randint(0, H), rnd.randint(40, 220)
        d.ellipse([x - r, y - r, x + r, y + r], outline=fg, width=rnd.randint(4, 14))
    f1 = ImageFont.truetype(FONT, int(H * 0.3)); f2 = ImageFont.truetype(FONT, int(H * 0.11))
    d.text((W / 2, H * 0.27), words[0], font=f1, fill=fg, anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0))
    d.text((W / 2, H * 0.6), words[1], font=f1, fill=fg, anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0))
    d.text((W / 2, H * 0.88), sub, font=f2, fill=(255, 255, 255), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
    img.save(path)


BB_KINDS = ['show', 'cola', 'phone', 'sale', 'movie', 'news', 'shoe', 'burger']


def billboard(name, w, h, kind, seed, strength=2.2):
    p = os.path.join(HERE, 'tex', f'bb_{kind}.png')
    if not os.path.exists(p): billboard_image(p, kind, seed)
    bpy.ops.mesh.primitive_plane_add(size=1)
    o = bpy.context.active_object; o.name = name; o.scale = (w, h, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_euler = (math.pi / 2, 0, 0)    # faces -Y
    m, nt, out = node_mat(f'bb_{kind}_{seed}')
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p)
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value = strength
    b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = 0.3
    nt.links.new(t.outputs[0], e.inputs[0]); nt.links.new(t.outputs[0], b.inputs['Base Color'])
    add = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(e.outputs[0], add.inputs[0]); nt.links.new(b.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs[0])
    assign(o, m)
    # frame
    fr = _box(name + '_frame', (w + 0.3, 0.25, h + 0.3), (0, 0.14, 0)); assign(fr, principled('bbframe', (0.05, 0.05, 0.05), 0.5))
    fr.parent = o; fr.matrix_parent_inverse = Matrix.Rotation(-math.pi / 2, 4, 'X')
    return o


def place_on_wall(o, hit, normal, up_off=0.0):
    """o faces -Y in local; orient so it faces along the wall normal, 0.3 m off the wall."""
    n = Vector((normal.x, normal.y, 0)).normalized()
    yaw = math.atan2(n.y, n.x) + math.pi / 2  # local -Y -> n
    o.rotation_euler = (math.pi / 2, 0, yaw)
    o.location = hit + n * 0.35 + Vector((0, 0, up_off))


def raycast(origin, direction, dist=400):
    dg = bpy.context.evaluated_depsgraph_get()
    ok, loc, nrm, idx, ob, mat = bpy.context.scene.ray_cast(dg, Vector(origin), Vector(direction).normalized(), distance=dist)
    return (loc, nrm, ob) if ok else (None, None, None)


def dress_billboards(city, center=(0, 0), n_dirs=24, heights=(9, 17, 26), maxdist=60, seed=1):
    rnd = random.Random(seed); placed = []
    k = 0
    for i in range(n_dirs):
        a = 2 * math.pi * i / n_dirs + rnd.uniform(-0.05, 0.05)
        d = Vector((math.cos(a), math.sin(a), 0))
        for hz in heights:
            loc, nrm, ob = raycast((center[0], center[1], hz), d, maxdist)
            if ob is not city or abs(nrm.z) > 0.2: continue
            if any((loc - p).length < 14 for p in placed): continue
            w = rnd.uniform(9, 15); h = w * 0.5
            # check the wall is wide enough: rays at both ends must hit near the same plane
            n = Vector((nrm.x, nrm.y, 0)).normalized(); t = Vector((-n.y, n.x, 0))
            ok = True
            for s_ in (-1, 1):
                for dz in (-h / 2, h / 2):
                    o2 = loc + n * 2 + t * s_ * w / 2 + Vector((0, 0, dz))
                    l2, n2, ob2 = raycast(o2, -n, 4)
                    if ob2 is not city or abs((l2 - loc).dot(n)) > 0.3: ok = False
            if not ok: continue
            bb = billboard(f'bb{k}', w, h, BB_KINDS[k % len(BB_KINDS)], k)
            place_on_wall(bb, loc, nrm)
            placed.append(loc); k += 1
    return placed


# ------------------------------------------------------------------ snow dressing
def snow_mat():
    m, nt, out = node_mat('snow')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (0.88, 0.9, 0.95, 1)
    b.inputs['Roughness'].default_value = 0.55; b.inputs['Subsurface Weight'].default_value = 0.25
    b.inputs['Subsurface Radius'].default_value = (0.3, 0.4, 0.6)
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 12
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.35
    nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs[0], b.inputs['Normal'])
    nt.links.new(b.outputs[0], out.inputs[0])
    return m


def snowbanks(dt, res=0.25, half=200.0, at_dist=4.9, radius=70, seed=2, exclude=None, ex_r=3.0):
    """Lumpy snowbanks along the curbs (on the street side of the sidewalk edge)."""
    from skimage import measure
    rnd = random.Random(seed)
    bm = bmesh.new()
    for ctr in measure.find_contours(dt, at_dist):
        pts = np.c_[ctr[:, 1] * res - half, ctr[:, 0] * res - half]
        acc = 0.0
        for i in range(1, len(pts)):
            acc += np.linalg.norm(pts[i] - pts[i - 1])
            if acc < 1.1: continue
            acc = 0
            x, y = pts[i]
            if math.hypot(x, y) > radius: continue
            if exclude is not None and math.hypot(x - exclude[0], y - exclude[1]) < ex_r: continue
            if rnd.random() < 0.12: continue
            r = rnd.uniform(0.45, 0.8)
            m = Matrix.Translation((x, y, -r * 0.35)) @ Matrix.Diagonal((r * 1.5, r * 1.1, r * 0.9, 1))
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=m)
    me = bpy.data.meshes.new('snowbanks'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('snowbanks', me); link(o)
    tx = bpy.data.textures.new('banknoise', 'CLOUDS'); tx.noise_scale = 0.6
    d = o.modifiers.new('lumps', 'DISPLACE'); d.texture = tx; d.strength = 0.25
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    assign(o, snow_mat())
    return o


def bare_tree(name, loc, height=7.0, seed=0):
    rnd = random.Random(seed)
    bm = bmesh.new()
    def branch(p, d, L, r, depth):
        q = p + d * L
        # cylinder between p and q
        z = Vector((0, 0, 1)); rot = z.rotation_difference(d).to_matrix().to_4x4()
        m = Matrix.Translation((p + q) / 2) @ rot
        bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=r, radius2=r * 0.7, depth=L, matrix=m)
        if depth == 0 or r < 0.012: return
        n = rnd.randint(2, 3)
        for k in range(n):
            ax = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)).normalized()
            nd = (d + ax * rnd.uniform(0.5, 0.9) + Vector((0, 0, 0.25))).normalized()
            branch(q - d * L * rnd.uniform(0.0, 0.3), nd, L * rnd.uniform(0.62, 0.75), r * 0.62, depth - 1)
    branch(Vector((0, 0, 0)), Vector((0, 0, 1)), height * 0.38, 0.13, 5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o); o.location = loc
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    m = bpy.data.materials.get('bark') or principled('bark', (0.06, 0.05, 0.045), 0.9)
    assign(o, m)
    # snow on the tops of branches: second material via geometry normal in shader
    return o


def welcome_sign(name='welcome_sign', text=('WELCOME TO', 'MINNEAPOLIS')):
    p = os.path.join(HERE, 'tex', 'welcome.png')
    W, H = 1400, 700
    img = Image.new('RGB', (W, H), (12, 92, 52)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([18, 18, W - 18, H - 18], radius=40, outline=(245, 245, 245), width=14)
    d.text((W / 2, H * 0.3), text[0], font=ImageFont.truetype(FONT, 120), fill=(245, 245, 245), anchor='mm')
    d.text((W / 2, H * 0.62), text[1], font=ImageFont.truetype(FONT, 175), fill=(245, 245, 245), anchor='mm')
    # snow crust on the top edge
    d.rectangle([0, 0, W, 24], fill=(240, 244, 250))
    img.save(p)
    bpy.ops.mesh.primitive_plane_add(size=1)
    o = bpy.context.active_object; o.name = name; o.scale = (2.4, 1.2, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m, nt, out = node_mat('welcome'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(p); nt.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.35
    nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 0.25
    nt.links.new(b.outputs[0], out.inputs[0]); assign(o, m)
    o.location = (0, 0, 3.0); o.rotation_euler = (math.pi / 2, 0, 0)
    back = _box(name + '_back', (2.44, 0.05, 1.24), (0, 0.03, 3.0)); assign(back, principled('signback', (0.4, 0.4, 0.42), 0.4, 0.8))
    posts = []
    for x in (-0.9, 0.9):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.05, depth=3.6, location=(x, 0.09, 1.8))
        pst = bpy.context.active_object; assign(pst, principled('post', (0.5, 0.5, 0.52), 0.35, 1.0)); posts.append(pst)
    snowcap = _box(name + '_snow', (2.5, 0.16, 0.08), (0, 0.03, 3.64), 0.035); assign(snowcap, snow_mat())
    root = bpy.data.objects.new(name + '_root', None); link(root)
    for x in [o, back, snowcap] + posts:
        x.parent = root
    return root


def falling_snow(center, size=(30, 30, 14), count=6000, speed=1.1, seed=5, radius=0.011):
    """Deterministic falling snow (geometry nodes, driven by scene time): flakes wrap vertically in a box."""
    rng = np.random.default_rng(seed)
    P = rng.random((count, 3)) * np.array(size) - np.array([size[0] / 2, size[1] / 2, 0])
    me = bpy.data.meshes.new('flakes_pts'); me.from_pydata([tuple(p) for p in P], [], []); me.update()
    o = bpy.data.objects.new('snowfall', me); link(o); o.location = Vector(center)
    ng = bpy.data.node_groups.new('snowfall', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; L = ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    pos = N.new('GeometryNodeInputPosition'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(pos.outputs[0], sep.inputs[0])
    tm = N.new('GeometryNodeInputSceneTime')
    idx = N.new('GeometryNodeInputIndex')
    rv = N.new('FunctionNodeRandomValue'); rv.data_type = 'FLOAT'; rv.inputs['Min'].default_value = 0.7; rv.inputs['Max'].default_value = 1.3
    L.new(idx.outputs[0], rv.inputs['ID'])
    def M(op, a, b):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L.new(x, n.inputs[i])
        return n.outputs[0]
    fall = M('MULTIPLY', M('MULTIPLY', tm.outputs['Seconds'], speed), rv.outputs[1])
    z = M('WRAP', M('SUBTRACT', sep.outputs[2], fall), 0.0)
    wrap = z.node; wrap.inputs[1].default_value = size[2]; wrap.inputs[2].default_value = 0.0
    wob = M('MULTIPLY', M('SINE', M('ADD', M('MULTIPLY', tm.outputs['Seconds'], 1.7), M('MULTIPLY', sep.outputs[2], 1.3)), None), 0.25)
    cx = M('ADD', sep.outputs[0], wob)
    cmb = N.new('ShaderNodeCombineXYZ'); L.new(cx, cmb.inputs[0]); L.new(sep.outputs[1], cmb.inputs[1]); L.new(z, cmb.inputs[2])
    sp = N.new('GeometryNodeSetPosition'); L.new(gi.outputs[0], sp.inputs['Geometry']); L.new(cmb.outputs[0], sp.inputs['Position'])
    ico = N.new('GeometryNodeMeshIcoSphere'); ico.inputs['Radius'].default_value = radius; ico.inputs['Subdivisions'].default_value = 1
    inst = N.new('GeometryNodeInstanceOnPoints'); L.new(sp.outputs[0], inst.inputs['Points']); L.new(ico.outputs[0], inst.inputs['Instance'])
    sc = N.new('FunctionNodeRandomValue'); sc.data_type = 'FLOAT'; sc.inputs['Min'].default_value = 0.6; sc.inputs['Max'].default_value = 1.6
    L.new(idx.outputs[0], sc.inputs['ID']); L.new(sc.outputs[1], inst.inputs['Scale'])
    sm = N.new('GeometryNodeSetMaterial'); L.new(inst.outputs[0], sm.inputs['Geometry'])
    fm = principled('flake', (1, 1, 1), 0.5, emit=(1, 1, 1), estr=0.6)
    sm.inputs['Material'].default_value = fm
    L.new(sm.outputs[0], go.inputs[0])
    mod = o.modifiers.new('snowfall', 'NODES'); mod.node_group = ng
    return o


def ray_obj(o, origin, direction, dist=100):
    """Ray-cast against one object only (world in, world out)."""
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    Mi = e.matrix_world.inverted()
    lo = Mi @ Vector(origin); ld = (Mi.to_3x3() @ Vector(direction)).normalized()
    ok, loc, nrm, idx = e.ray_cast(lo, ld, distance=dist)
    if not ok: return None, None
    return e.matrix_world @ loc, (Mi.to_3x3().transposed() @ nrm).normalized()
