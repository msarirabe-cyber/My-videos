"""Small props built in code (allowed by CLAUDE.md 2 - must look real):
manual gear stick (round knob with shift-pattern lines only, chrome shaft, leather
boot, bezel), clutch/brake/gas pedals, car keys on a ring."""
import bpy, bmesh, math, os, numpy as np
from mathutils import Vector, Matrix

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


def _mat(name, color, rough=0.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat
    return m


def leather(name='Leather', color=(0.012, 0.010, 0.009)):
    m = bpy.data.materials.get(name)
    if m: return m
    m = _mat(name, color, rough=0.45, coat=0.2)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1400
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.12
    nt.links.new(vo.outputs['Distance'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    return m


def chrome():
    return _mat('Chrome', (0.9, 0.9, 0.92), rough=0.12, metal=1.0)


def rubber():
    m = bpy.data.materials.get('PedalRubber')
    if m: return m
    m = _mat('PedalRubber', (0.03, 0.03, 0.03), rough=0.8)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); w = nt.nodes.new('ShaderNodeTexWave')
    w.inputs['Scale'].default_value = 60; w.wave_type = 'BANDS'; w.bands_direction = 'Y'
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.6
    nt.links.new(w.outputs['Fac'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    return m


def knob_material():
    """glossy black knob, the H shift-pattern engraved in white on top (lines only)"""
    m = bpy.data.materials.get('GearKnob')
    if m: return m
    m = bpy.data.materials.new('GearKnob'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.18; b.inputs['Coat Weight'].default_value = 0.7
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    # lines: 3 vertical (x = -0.009, 0, 0.009 ; |y| < 0.009) + 1 horizontal (y = 0, |x| < 0.009)
    def node(t, **kw):
        n = nt.nodes.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def absn(sock):
        n = node('ShaderNodeMath', operation='ABSOLUTE'); nt.links.new(sock, n.inputs[0]); return n.outputs[0]
    def lt(sock, val):
        n = node('ShaderNodeMath', operation='LESS_THAN'); nt.links.new(sock, n.inputs[0]); n.inputs[1].default_value = val; return n.outputs[0]
    def add(sock, val):
        n = node('ShaderNodeMath', operation='ADD'); nt.links.new(sock, n.inputs[0]); n.inputs[1].default_value = val; return n.outputs[0]
    def mul(a, c):
        n = node('ShaderNodeMath', operation='MULTIPLY'); nt.links.new(a, n.inputs[0]); nt.links.new(c, n.inputs[1]); return n.outputs[0]
    def mx(a, c):
        n = node('ShaderNodeMath', operation='MAXIMUM'); nt.links.new(a, n.inputs[0]); nt.links.new(c, n.inputs[1]); return n.outputs[0]
    X, Y, Z = sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']
    w = 0.0011
    vy = lt(absn(Y), 0.0095)
    l1 = mul(lt(absn(add(X, 0.0095)), w), vy)
    l2 = mul(lt(absn(X), w), vy)
    l3 = mul(lt(absn(add(X, -0.0095)), w), vy)
    hz = mul(lt(absn(Y), w), lt(absn(X), 0.0095))
    top = node('ShaderNodeMath', operation='GREATER_THAN'); nt.links.new(Z, top.inputs[0]); top.inputs[1].default_value = 0.010
    mask = mul(mx(mx(l1, l2), mx(l3, hz)), top.outputs[0])
    mix = node('ShaderNodeMix', data_type='RGBA')
    mix.inputs[6].default_value = (0.012, 0.012, 0.012, 1); mix.inputs[7].default_value = (0.85, 0.85, 0.82, 1)
    nt.links.new(mask, mix.inputs[0]); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    return m


def _obj(name, me, mat=None, parent=None):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: o.data.materials.append(mat)
    if parent: o.parent = parent
    for p in o.data.polygons: p.use_smooth = True
    return o


def _lathe(name, profile, seg=40, mat=None, parent=None):
    """profile: list of (r, z) from bottom to top"""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(seg):
            a, b = rings[i][k], rings[i][(k + 1) % seg]
            c, d = rings[i + 1][(k + 1) % seg], rings[i + 1][k]
            bm.faces.new((a, b, c, d))
    for ring, top in ((rings[0], False), (rings[-1], True)):
        if ring[0].co.xy.length > 1e-5:
            f = bm.faces.new(ring if top else ring[::-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return _obj(name, me, mat, parent)


def gear_stick(name='GearStick'):
    """returns (base_empty, pivot_empty, knob_obj). Base sits on the tunnel;
    the pivot rotates the stick (x = side-to-side, y = forward/back)."""
    base = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(base)
    # square bezel with rounded corners (black plastic) + leather boot
    bpy.ops.mesh.primitive_cube_add(size=1)
    bz = bpy.context.object; bz.name = name + '_bezel'; bz.scale = (0.17, 0.19, 0.018)
    bpy.ops.object.transform_apply(scale=True)
    mod = bz.modifiers.new('bev', 'BEVEL'); mod.width = 0.02; mod.segments = 4
    bz.data.materials.append(_mat('BezelPlastic', (0.02, 0.02, 0.02), rough=0.6)); bz.parent = base
    for p in bz.data.polygons: p.use_smooth = True
    # boot: bellows from r=0.075 to 0.017 over 0.17 m, wrinkles
    prof = []
    n = 26
    for i in range(n + 1):
        t = i / n
        r = 0.058 * (1 - t) ** 1.6 + 0.016 + 0.0025 * math.sin(t * math.pi * 9) * (1 - t * 0.7)
        prof.append((r, 0.006 + 0.15 * t))
    boot = _lathe(name + '_boot', prof, seg=36, mat=leather())
    boot.parent = base
    piv = bpy.data.objects.new(name + '_pivot', None); bpy.context.scene.collection.objects.link(piv)
    piv.parent = base; piv.location = (0, 0, 0.05)
    # shaft: chrome rod with a slight rearward bend, then the knob
    shaft = _lathe(name + '_shaft', [(0.009, 0.0), (0.0085, 0.24), (0.0075, 0.31), (0.0065, 0.33)], seg=20, mat=chrome())
    shaft.parent = piv
    sph = []
    R = 0.026
    for i in range(0, 33):
        a = -math.pi / 2 + math.pi * i / 32
        r = R * math.cos(a)
        z = R * math.sin(a)
        if i == 0: r = 0.0001
        sph.append((max(r, 0.0001), z))
    knob = _lathe(name + '_knob', [(0.0068, -0.032)] + sph, seg=40, mat=knob_material())
    knob.parent = piv; knob.location = (0, 0, 0.33 + R * 0.92)
    for o in (boot, shaft, knob):
        o.modifiers.new('ws', 'WEIGHTED_NORMAL') if False else None
    return base, piv, knob


def pedals(name='Pedals', parent=None):
    """clutch (left), brake (middle), gas (right). Each pedal pivot hangs from
    the dash; returns dict name -> (pivot, pad)"""
    out = {}
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    if parent: root.parent = parent
    for nm, x, w in (('clutch', 0.13, 0.075), ('brake', 0.0, 0.085), ('gas', -0.14, 0.05)):
        piv = bpy.data.objects.new(f'{name}_{nm}', None); bpy.context.scene.collection.objects.link(piv)
        piv.parent = root; piv.location = (x, 0, 0)
        # arm: curved bar from pivot (0,0,0) down to pad at (0,-0.10,-0.26)
        pts = [Vector((0, 0.0, 0.0)), Vector((0, -0.02, -0.12)), Vector((0, -0.07, -0.22)), Vector((0, -0.10, -0.26))]
        bm = bmesh.new(); prev = None
        for i, p in enumerate(pts):
            sq = [bm.verts.new(p + Vector(o)) for o in ((-0.008, -0.004, 0), (0.008, -0.004, 0), (0.008, 0.004, 0), (-0.008, 0.004, 0))]
            if prev:
                for k in range(4):
                    bm.faces.new((prev[k], prev[(k + 1) % 4], sq[(k + 1) % 4], sq[k]))
            prev = sq
        me = bpy.data.meshes.new(f'{nm}_arm'); bm.to_mesh(me); bm.free()
        arm = _obj(f'{name}_{nm}_arm', me, _mat('PedalSteel', (0.08, 0.08, 0.09), rough=0.4, metal=0.8), piv)
        bpy.ops.mesh.primitive_cube_add(size=1)
        pad = bpy.context.object; pad.name = f'{name}_{nm}_pad'
        pad.scale = (w, 0.016, 0.06 if nm != 'gas' else 0.11); bpy.ops.object.transform_apply(scale=True)
        m = pad.modifiers.new('bev', 'BEVEL'); m.width = 0.006; m.segments = 3
        pad.data.materials.append(rubber()); pad.parent = piv
        pad.location = (0, -0.108, -0.27); pad.rotation_euler = (math.radians(-35), 0, 0)
        for p in pad.data.polygons: p.use_smooth = True
        out[nm] = (piv, pad)
    return root, out


def keys(name='Keys'):
    """key ring with two keys and a small leather tag. Origin = ring centre."""
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.013, minor_radius=0.0013, major_segments=40, minor_segments=8)
    ring = bpy.context.object; ring.name = name + '_ring'; ring.data.materials.append(chrome()); ring.parent = root
    ring.rotation_euler = (math.radians(90), 0, 0)
    brass = _mat('Brass', (0.78, 0.6, 0.32), rough=0.25, metal=1.0)
    nickel = _mat('Nickel', (0.75, 0.75, 0.73), rough=0.2, metal=1.0)
    for k, (ang, mt) in enumerate(((-25, brass), (20, nickel))):
        # key: round head with hole + toothed blade, flat
        bm = bmesh.new()
        prof = []
        head_r = 0.012
        for i in range(24):
            a = 2 * math.pi * i / 24
            prof.append((head_r * math.cos(a), head_r * math.sin(a)))
        head = [bm.verts.new((x, 0, z)) for x, z in prof]
        f = bm.faces.new(head)
        blade = [(-0.004, -0.010), (0.004, -0.010), (0.004, -0.055), (0.001, -0.058), (-0.003, -0.056)]
        teeth = []
        for i in range(5):
            zt = -0.016 - i * 0.008
            teeth += [(-0.004, zt), (-0.0065, zt - 0.003), (-0.004, zt - 0.006)]
        bl = [(-0.004, -0.010)] + [(0.004, -0.010), (0.004, -0.055), (0.001, -0.058), (-0.003, -0.056)] + teeth[::-1]
        bv = [bm.verts.new((x, 0, z)) for x, z in bl]
        try: bm.faces.new(bv)
        except ValueError: pass
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
        bmesh.ops.translate(bm, vec=(0, 0.0022, 0), verts=[v for v in ext['geom'] if isinstance(v, bmesh.types.BMVert)])
        me = bpy.data.meshes.new(f'{name}_key{k}'); bm.to_mesh(me); bm.free()
        key = _obj(f'{name}_key{k}', me, mt, root)
        key.location = (0, -0.001, -0.013 - 0.010); key.rotation_euler = (0, math.radians(ang), 0)
        # hang from the ring: rotate about the ring bottom
        key.location = (math.sin(math.radians(ang)) * 0.022, -0.001, -0.013 - math.cos(math.radians(ang)) * 0.012)
        bev = key.modifiers.new('bev', 'BEVEL'); bev.width = 0.0006; bev.segments = 2
    # leather tag
    bpy.ops.mesh.primitive_cube_add(size=1)
    tag = bpy.context.object; tag.name = name + '_tag'; tag.scale = (0.016, 0.003, 0.034)
    bpy.ops.object.transform_apply(scale=True)
    bev = tag.modifiers.new('bev', 'BEVEL'); bev.width = 0.004; bev.segments = 3
    tag.data.materials.append(leather('TagLeather', (0.25, 0.09, 0.04))); tag.parent = root
    tag.location = (0.0, 0.002, -0.032); tag.rotation_euler = (0, math.radians(5), 0)
    return root
