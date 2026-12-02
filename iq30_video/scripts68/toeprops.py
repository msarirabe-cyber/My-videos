"""Toenail / toe-fungus props built in code (real-world size, metres).
Foot: +Y = toes, +Z = up, sole on z=0, LEFT foot (big toe on +X)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from common import mat

# toe layout: (x_base, y_base, length, radius) - big toe first (left foot, big toe at +x)
TOES = [
    (0.026, 0.168, 0.062, 0.0125),
    (0.005, 0.176, 0.050, 0.0088),
    (-0.012, 0.172, 0.044, 0.0082),
    (-0.027, 0.164, 0.038, 0.0077),
    (-0.040, 0.152, 0.031, 0.0072),
]


def _ellip(bm, c, r, rot=None):
    m = Matrix.Translation(c) @ (rot.to_4x4() if rot else Matrix()) @ Matrix.Diagonal((*r, 1))
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0, matrix=m)


def _sweep(bm, keys, step=0.002):
    """Dense chain of ellipsoids interpolated between keys [(centre, (rx,ry,rz)), ...] -> smooth tube."""
    for (c0, r0), (c1, r1) in zip(keys, keys[1:]):
        c0, c1 = Vector(c0), Vector(c1)
        n = max(1, int((c1 - c0).length / step))
        for k in range(n + 1):
            t = k / n
            t2 = t * t * (3 - 2 * t)
            _ellip(bm, c0.lerp(c1, t), [a + (b - a) * t2 for a, b in zip(r0, r1)])


def toe_keys(i):
    x, yb, L, r = TOES[i]
    sp = -0.05 * i  # small toes splay outward
    pts = []
    for k, (t, rs, zs) in enumerate([(0.0, 1.35, 1.25), (0.35, 1.0, 1.0), (0.62, 0.93, 0.9), (0.85, 1.0, 0.86), (1.0, 0.7, 0.6)]):
        px = x + sp * L * t
        py = yb + L * t
        pz = 0.017 - 0.0075 * t + r * 0.25 * (1 - t)
        pts.append(((px, py, max(pz, r * 0.8 * zs)), (r * rs, r * 0.9, r * 0.92 * zs)))
    return pts


def toe_tip(i):
    """Centre of the distal pad (where the nail sits on top)."""
    k = toe_keys(i)
    return Vector(k[3][0])


def skin_mat():
    return mat('Skin', (0.70, 0.44, 0.33), rough=0.5, sss=0.15)


def make_foot(name='Foot', with_leg=True, voxel=0.0012):
    bm = bmesh.new()
    body = [((0.0, 0.025, 0.034), (0.031, 0.03, 0.034)),
            ((0.0, 0.06, 0.042), (0.033, 0.03, 0.040)),
            ((0.002, 0.10, 0.036), (0.038, 0.03, 0.033)),
            ((0.004, 0.135, 0.026), (0.043, 0.03, 0.024)),
            ((0.000, 0.162, 0.019), (0.047, 0.022, 0.018))]
    _sweep(bm, body)
    if with_leg:
        _sweep(bm, [((0.0, 0.04, 0.05), (0.034, 0.036, 0.03)), ((0.0, 0.042, 0.11), (0.031, 0.035, 0.03)),
                    ((0.0, 0.044, 0.20), (0.036, 0.042, 0.03)), ((0.0, 0.046, 0.26), (0.040, 0.045, 0.03))], step=0.004)
        _ellip(bm, Vector((0.029, 0.042, 0.070)), (0.009, 0.011, 0.011))
        _ellip(bm, Vector((-0.029, 0.036, 0.062)), (0.009, 0.011, 0.011))
    for i in range(5):
        _sweep(bm, toe_keys(i), step=0.0015)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    rm = ob.modifiers.new('rm', 'REMESH')
    rm.mode = 'VOXEL'
    rm.voxel_size = voxel
    sm = ob.modifiers.new('sm', 'SMOOTH')
    sm.factor = 0.5
    sm.iterations = 6
    bpy.context.view_layer.objects.active = ob
    for md in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=md.name)
    for v in me.vertices:
        if v.co.z < 0.001:
            v.co.z = 0.0
    if with_leg:
        for v in me.vertices:
            if v.co.z > 0.255:
                v.co.z = 0.255
    for p in me.polygons:
        p.use_smooth = True
    ob.data.materials.append(skin_mat())
    return ob


def _bvh(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


def nail_mat(kind='healthy'):
    m = bpy.data.materials.new('Nail_' + kind)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    attr = nt.nodes.new('ShaderNodeAttribute')
    attr.attribute_name = 'nailv'  # 0 = cuticle .. 1 = free edge
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(attr.outputs['Fac'], ramp.inputs['Fac'])
    cr = ramp.color_ramp
    if kind == 'healthy':
        cr.elements[0].position = 0.0
        cr.elements[0].color = (0.90, 0.78, 0.72, 1)    # lunula
        cr.elements[1].position = 0.84
        cr.elements[1].color = (0.84, 0.60, 0.52, 1)    # pink nail bed
        e = cr.elements.new(0.88)
        e.color = (0.93, 0.86, 0.66, 1)                 # creamy free edge
        e = cr.elements.new(0.15)
        e.color = (0.86, 0.60, 0.56, 1)
        b.inputs['Roughness'].default_value = 0.25
        b.inputs['Coat Weight'].default_value = 0.25
        b.inputs['Subsurface Weight'].default_value = 0.1
        b.inputs['Subsurface Radius'].default_value = (1, 0.6, 0.5)
        b.inputs['Subsurface Scale'].default_value = 0.002
    else:  # fungus: thick yellow-brown, darker streaks, crumbly
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 180
        noise.inputs['Detail'].default_value = 6
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        cr.elements[0].position = 0.0
        cr.elements[0].color = (0.85, 0.62, 0.12, 1)
        cr.elements[1].position = 1.0
        cr.elements[1].color = (0.62, 0.36, 0.08, 1)
        e = cr.elements.new(0.5)
        e.color = (0.98, 0.78, 0.15, 1)
        nt.links.new(ramp.outputs['Color'], mix.inputs[6])
        mix.inputs[7].default_value = (0.45, 0.24, 0.05, 1)
        st = nt.nodes.new('ShaderNodeValToRGB')
        st.color_ramp.elements[0].position = 0.55
        st.color_ramp.elements[1].position = 0.75
        nt.links.new(noise.outputs['Fac'], st.inputs['Fac'])
        nt.links.new(st.outputs['Color'], mix.inputs['Factor'])
        ramp = mix
        b.inputs['Roughness'].default_value = 0.7
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.6
        nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    out = ramp.outputs['Color'] if kind == 'healthy' else ramp.outputs[2]
    nt.links.new(out, b.inputs['Base Color'])
    return m


def make_nail(foot, i, kind='healthy', name=None, nu=14, nv=18, size=1.0):
    """Nail plate that sits ON the toe: bottom surface ray-cast onto the skin (+0.2 mm),
    rounded tip outline, free edge overhanging, transverse ridges, solid thickness."""
    tree = _bvh(foot)
    x, yb, L, r = TOES[i]
    tip = toe_tip(i)
    thick = 0.0007 if kind == 'healthy' else 0.0034
    W = r * 1.5 * (1.1 if kind != 'healthy' else 1.0) * min(size, 1.15)
    Ln = (L * 0.18 + r * 0.75) * (1.12 if kind != 'healthy' else 1.0) * size
    y0 = tip.y + r * 0.95 - Ln * 0.86
    rows_top, rows_bot, vals = [], [], []
    rnd = random.Random(7 + i)
    for j in range(nv + 1):
        v = j / nv
        rt, rb, vv = [], [], []
        for k in range(nu + 1):
            u = k / nu * 2 - 1
            # outline: straight sides, rounded (superellipse) tip in the last 30 %
            wv = 1.0 if v < 0.7 else math.sqrt(max(0.0, 1 - ((v - 0.7) / 0.3) ** 2.4)) * 0.85 + 0.15
            wv *= (0.86 + 0.14 * min(1, v / 0.15))  # slightly narrower at the cuticle
            px = tip.x + u * W / 2 * wv
            py = y0 + v * Ln
            hit = tree.ray_cast(Vector((px, py, 0.2)), Vector((0, 0, -1)))
            if hit[0] is not None and v <= 0.84 and hit[0].z > tip.z:
                zb = hit[0].z + 0.0002
            else:
                zb = None
            rb.append([px, py, zb])
            vv.append(v)
        rows_bot.append(rb)
        vals.append(vv)
    # free edge overhang: keep the last valid height per column, with a tiny downward curl
    for k in range(nu + 1):
        col = [rows_bot[j][k][2] for j in range(nv + 1)]
        first = next((z for z in col if z is not None), None)
        if first is None:  # whole column missed: copy the neighbouring column
            kk = k + 1 if k < nu / 2 else k - 1
            first = next((rows_bot[j][kk][2] for j in range(nv + 1) if rows_bot[j][kk][2] is not None), tip.z + r)
        last = None
        lastv = 0
        for j in range(nv + 1):
            if rows_bot[j][k][2] is None:
                if last is None:
                    rows_bot[j][k][2] = first
                else:
                    rows_bot[j][k][2] = last - (vals[j][k] - lastv) * Ln * 0.08
            else:
                last = rows_bot[j][k][2]
                lastv = vals[j][k]
    # top surface: thickness + ridges (+ crumbly bumps for fungus)
    verts, faces, nailv = [], [], []
    for j in range(nv + 1):
        for k in range(nu + 1):
            px, py, zb = rows_bot[j][k]
            u = k / nu * 2 - 1
            ridge = 0.00008 * math.sin(u * 9 * math.pi) if kind == 'healthy' else 0.00035 * math.sin(u * 7 * math.pi + j)
            t = thick * (0.6 + 0.4 * (1 - abs(u) ** 4))
            if kind != 'healthy':
                t += rnd.uniform(0, 0.0016) * (vals[j][k] > 0.5) + 0.0015 * max(0.0, vals[j][k] - 0.5)
            verts.append((px, py, zb + t + ridge))
            nailv.append(vals[j][k])
    nt_ = len(verts)
    for j in range(nv + 1):
        for k in range(nu + 1):
            px, py, zb = rows_bot[j][k]
            verts.append((px, py, zb))
            nailv.append(vals[j][k])
    idx = lambda j, k, b=0: b + j * (nu + 1) + k
    for j in range(nv):
        for k in range(nu):
            faces.append((idx(j, k), idx(j, k + 1), idx(j + 1, k + 1), idx(j + 1, k)))
            faces.append((idx(j, k, nt_), idx(j + 1, k, nt_), idx(j + 1, k + 1, nt_), idx(j, k + 1, nt_)))
    # side walls around the outline
    ring = [(0, k) for k in range(nu + 1)] + [(j, nu) for j in range(1, nv + 1)] + \
           [(nv, k) for k in range(nu - 1, -1, -1)] + [(j, 0) for j in range(nv - 1, 0, -1)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        faces.append((idx(*a), idx(*a, nt_), idx(*b, nt_), idx(*b)))
    me = bpy.data.meshes.new(name or 'Nail%d' % i)
    me.from_pydata(verts, [], faces)
    me.validate()
    at = me.attributes.new('nailv', 'FLOAT', 'POINT')
    for n, v in enumerate(nailv):
        at.data[n].value = v
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(nail_mat(kind))
    if kind != 'healthy':
        # crumbly free edge: jag the tip vertices
        for n, v in enumerate(me.vertices):
            if nailv[n] > 0.85:
                v.co += Vector((rnd.uniform(-1, 1) * 0.0006, rnd.uniform(-1, 0.3) * 0.0012, rnd.uniform(-1, 1) * 0.0004))
    sub = ob.modifiers.new('sub', 'SUBSURF')
    sub.levels = sub.render_levels = 1
    return ob


def clipping(name='Clipping', width=0.017, band=0.0026, thick=0.0006, kind='healthy'):
    """Curved crescent toenail clipping, centred at origin, lying in XY, arc bulging to +Y."""
    nu, nv = 28, 3
    verts, faces, nailv = [], [], []
    R = width * 0.75
    for layer, dz in ((0, thick), (1, 0.0)):
        for k in range(nu + 1):
            a = (k / nu - 0.5) * 1.6  # radians of arc
            bw = band * (0.35 + 0.65 * math.cos(a / 1.6 * math.pi) ** 0.5)
            for j in range(nv + 1):
                rr = R + (j / nv - 0.5) * bw
                x = math.sin(a) * rr
                y = math.cos(a) * rr - R * 0.8
                # transverse curve (the nail was curved over the toe)
                z = -(x / (width * 0.6)) ** 2 * 0.004 + dz
                verts.append((x, y, z))
                nailv.append((0.95 if j > nv / 2 else 0.87) if kind == 'healthy' else (0.55 if j > nv / 2 else 0.4))
    nt_ = (nu + 1) * (nv + 1)
    idx = lambda k, j, b=0: b + k * (nv + 1) + j
    for k in range(nu):
        for j in range(nv):
            faces.append((idx(k, j), idx(k, j + 1), idx(k + 1, j + 1), idx(k + 1, j)))
            faces.append((idx(k, j, nt_), idx(k + 1, j, nt_), idx(k + 1, j + 1, nt_), idx(k, j + 1, nt_)))
    ring = [(0, j) for j in range(nv + 1)] + [(k, nv) for k in range(1, nu + 1)] + \
           [(nu, j) for j in range(nv - 1, -1, -1)] + [(k, 0) for k in range(nu - 1, 0, -1)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        faces.append((idx(*a), idx(*a, nt_), idx(*b, nt_), idx(*b)))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    at = me.attributes.new('nailv', 'FLOAT', 'POINT')
    for n, v in enumerate(nailv):
        at.data[n].value = v
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(nail_mat(kind))
    s = ob.modifiers.new('s', 'SUBSURF')
    s.levels = s.render_levels = 1
    return ob


def frill_mat(name='Frill', base=(0.25, 0.62, 0.10), edge=(0.62, 0.85, 0.25)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    at = nt.nodes.new('ShaderNodeAttribute')
    at.attribute_name = 'rho'
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*base, 1)
    ramp.color_ramp.elements[1].color = (*edge, 1)
    nt.links.new(at.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.45
    b.inputs['Subsurface Weight'].default_value = 0.2
    b.inputs['Subsurface Radius'].default_value = (0.3, 1.0, 0.2)
    b.inputs['Subsurface Scale'].default_value = 0.002
    b.inputs['Coat Weight'].default_value = 0.2
    return m


_FRILL_MAT = {}


def frill(name, radius=0.012, spread=2.2, ruffles=6, amp=0.22, seed=0, thick=0.0003):
    """Curly-lettuce leaf: smooth centre with a midrib, strongly ruffled margin (lollo / curly-kale look).
    Base at the origin, leaf runs along +Y with length `radius`; `spread` sets the width."""
    rnd = random.Random(seed)
    nu, nv = 60, 26
    L = radius
    Wd = radius * 0.32 * spread / 2.0
    waves = 3 + ruffles // 3  # ruffles along each margin
    ph = rnd.uniform(0, 6.28)
    verts, faces, rho = [], [], []
    for i in range(nu + 1):
        u = i / nu
        w = Wd * math.sin(math.pi * min(1.0, u * 0.92 + 0.04)) ** 0.6 * (0.35 + 0.65 * u ** 0.5)
        for j in range(nv + 1):
            v = j / nv * 2 - 1
            m = abs(v) ** 2.5  # 0 in the middle, 1 at the margin
            x = v * w * (1 + (0.12 if amp > 0 else 0.0) * m * math.sin(u * waves * 2 * math.pi + ph))
            y = u * L
            z = amp * L * 0.55 * m * math.sin(u * waves * 2 * math.pi + ph + (0 if v > 0 else 1.3)) * math.sin(math.pi * u) ** 0.5
            z += L * 0.18 * math.sin(math.pi * u * 0.8)  # gentle arch
            z += L * 0.08 * (v * v)  # cupped
            verts.append((x, y, z))
            rho.append(min(1.0, 0.25 + 0.75 * m))
    for i in range(nu):
        for j in range(nv):
            q = i * (nv + 1) + j
            faces.append((q, q + nv + 1, q + nv + 2, q + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    at = me.attributes.new('rho', 'FLOAT', 'POINT')
    for n, val in enumerate(rho):
        at.data[n].value = val
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    if 'f' not in _FRILL_MAT:
        _FRILL_MAT['f'] = frill_mat()
    me.materials.append(_FRILL_MAT['f'])
    so = ob.modifiers.new('so', 'SOLIDIFY')
    so.thickness = thick
    so.offset = 0
    return ob


def fungus_on_nail(nail, foot, i, n=7, seed=3):
    """Green frills sprouting from the fungal nail's free edge and sides, fanning outward/up,
    roots sitting on the nail top (never inside the skin)."""
    out = []
    rnd = random.Random(seed)
    me = nail.data
    # nail top extent
    top = [nail.matrix_world @ v.co for v in me.vertices]
    tip = toe_tip(i)
    zmax = max(v.z for v in top)
    ymax = max(v.y for v in top)
    xs = [v.x for v in top]
    x0, x1 = min(xs), max(xs)
    for k in range(n):
        f = frill('Fr%d_%d' % (i, k), radius=rnd.uniform(0.013, 0.018) * (1.0 if i == 0 else 0.65),
                  spread=rnd.uniform(1.6, 2.3), ruffles=rnd.randint(5, 8), amp=0.0, seed=seed * 31 + k)  # owner: no ripples on fungus
        s = k / max(1, n - 1)
        # positions along the free edge arc, from one side round the tip to the other
        ang = 0.08 + s * 1.3  # from straight ahead round to the outer (big-toe) side, away from toe 2
        px = tip.x + math.sin(ang) * (x1 - x0) * 0.45
        # root just under the crumbly free edge (on the nail's top surface there)
        py = ymax - 0.0025 - (1 - math.cos(ang)) * 0.008
        zr = max((v.z for v in top if abs(v.y - py) < 0.0015 and abs(v.x - px) < 0.002), default=zmax)
        f.location = (px, py, zr - 0.0006)
        # fan forward/outward over the tip, nearly flat, tipped up a little
        f.rotation_euler = (math.radians(rnd.uniform(-22, -6)), math.radians(rnd.uniform(-15, 15)), -ang * 1.15)
        out.append(f)
    return out


def bowl(name='Bowl', r=0.10, h=0.065, color=(0.93, 0.93, 0.90)):
    """Ceramic bowl by lathing a profile (with a foot ring and rounded rim)."""
    prof = [(0.0, 0.0), (r * 0.42, 0.0), (r * 0.45, 0.006), (r * 0.48, 0.006), (r * 0.7, 0.014), (r * 0.88, 0.03),
            (r * 0.98, h * 0.75), (r, h), (r * 0.985, h + 0.002), (r * 0.955, h), (r * 0.93, h * 0.75),
            (r * 0.82, 0.032), (r * 0.6, 0.018), (r * 0.3, 0.012), (0.0, 0.011)]
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z)) for x, z in prof]
    for a, b in zip(vs, vs[1:]):
        bm.edges.new((a, b))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 0, 1), angle=math.radians(360), steps=64)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    m = mat('Ceramic', color, rough=0.15)
    m.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.6
    me.materials.append(m)
    sub = ob.modifiers.new('s', 'SUBSURF')
    sub.levels = sub.render_levels = 1
    return ob


def fungus_chunk(name, seed=0, size=0.022):
    """A thick yellow-brown toenail chunk (curved, crumbly) with green frills growing from it."""
    rnd = random.Random(seed)
    c = clipping(name, width=size, band=size * rnd.uniform(0.35, 0.5), thick=0.0025, kind='fungus')
    for v in c.data.vertices:
        v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.0004
    parts = [c]
    for k in range(rnd.randint(2, 3)):
        f = frill(name + '_f%d' % k, radius=size * rnd.uniform(0.5, 0.65), spread=rnd.uniform(2.6, 3.4),
                  ruffles=rnd.randint(5, 8), amp=0.0, seed=seed * 13 + k)  # owner: no ripples on fungus
        a = rnd.uniform(-0.7, 0.7)
        # leaves grow out from the chunk's outer (free) edge and lie forward, slightly raised
        f.location = (math.sin(a) * size * 0.6, math.cos(a) * size * 0.75 - size * 0.62, 0.0012)
        f.rotation_euler = (math.radians(rnd.uniform(-5, 12)), 0, -a)
        f.parent = c
        parts.append(f)
    return c, parts


def fork(name='Fork', length=0.19):
    """Stainless table fork from a real outline (rounded handle end, slim neck, 4 tines), extruded,
    bent like a real fork (handle dips, head curves up), bevelled. Lies along +Y, tines at +Y, z=0 at rest."""
    k = length / 0.19
    right = []
    for t in range(9):  # rounded handle end
        a = math.pi / 2 * t / 8
        right.append((math.sin(a) * 0.0085, 0.0085 - math.cos(a) * 0.0085))
    right += [(0.0088, 0.03), (0.0078, 0.07), (0.0050, 0.10), (0.0030, 0.115), (0.0032, 0.124),
              (0.0080, 0.134), (0.0112, 0.143), (0.0112, 0.150)]
    tw, gap = 0.0036, 0.0022
    xs = [0.0112 - j * (tw + gap) for j in range(4)]
    tines = []
    for j, x0 in enumerate(xs):  # each tine: up its outer edge, rounded tip, down inner edge
        x1 = x0 - tw
        tines += [(x0, 0.150 if j == 0 else 0.155), (x0 - 0.0002, 0.186), (x0 - tw * 0.5, 0.19), (x1 + 0.0002, 0.186), (x1, 0.155)]
    pts = right + tines[1:-1] + [(-x, y) for x, y in reversed(right)]
    bm = bmesh.new()
    vs = [bm.verts.new((x * k, y * k, 0.0)) for x, y in pts]
    face = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z += 0.0022 * k
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    # bend: handle sags a little, head rises in a smooth curve
    for v in bm.verts:
        y = v.co.y / k
        v.co.z += (0.004 * math.sin(math.pi * min(y, 0.11) / 0.11) * -0.6 + (max(0.0, y - 0.11) ** 2) * 2.2) * k
        if y < 0.1:  # handle thicker toward the end
            v.co.z *= 1.0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat('Steel', (0.86, 0.86, 0.87), rough=0.2, metal=1.0))
    bv = ob.modifiers.new('bv', 'BEVEL')
    bv.width = 0.0007 * k
    bv.segments = 3
    bv.limit_method = 'ANGLE'
    for p in me.polygons:
        p.use_smooth = True
    ob.modifiers.new('ws', 'WEIGHTED_NORMAL')
    return ob, ob


def lettuce(name='Lettuce', r=0.075, seed=5):
    """Head of curly lettuce: core sphere wrapped by layers of ruffled leaves."""
    rnd = random.Random(seed)
    core = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    bpy.context.scene.collection.objects.link(core)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=r * 0.7)
    for v in bm.verts:
        v.co.z *= 0.85
    bm.to_mesh(core.data)
    bm.free()
    core.data.materials.append(frill_mat('LettuceCore', (0.55, 0.78, 0.35), (0.7, 0.88, 0.45)))
    for p in core.data.polygons:
        p.use_smooth = True
    m = frill_mat('Lettuce', (0.45, 0.72, 0.25), (0.35, 0.62, 0.12))
    leaves = []
    for layer in range(3):
        n = 6 + layer * 2
        for k in range(n):
            f = frill('%s_l%d_%d' % (name, layer, k), radius=r * (1.25 + 0.2 * layer), spread=2.6,
                      ruffles=7, amp=0.3, seed=seed * 100 + layer * 10 + k, thick=0.0008)
            f.data.materials[0] = m
            a = k / n * 2 * math.pi + layer * 0.5
            # leaf grows from the base and wraps up around the core: length up, face outward
            rr = r * (0.55 + 0.12 * layer)
            f.location = (math.cos(a) * rr, math.sin(a) * rr, -r * 0.5)
            f.rotation_euler = (math.radians(90 - 12 - 10 * layer), 0, a + math.pi / 2)
            f.parent = core
            leaves.append(f)
    return core, leaves
