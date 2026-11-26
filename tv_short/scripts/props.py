"""Code-built small props for the TV short: claw hammer, power cable, plug, wall outlet.
All sizes in metres, real-world scale."""
import bpy, bmesh, math
from mathutils import Vector, Matrix


def _mat(name, color, rough=0.5, metal=0.0, extra=None):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if extra: extra(m.node_tree, b)
    return m


def wood_mat():
    def extra(nt, b):
        tc = nt.nodes.new('ShaderNodeTexCoord')
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (60, 60, 6)
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = 1.0
        wv.inputs['Distortion'].default_value = 6; wv.inputs['Detail'].default_value = 3
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 300
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = (0.33, 0.17, 0.07, 1); ramp.color_ramp.elements[1].color = (0.58, 0.36, 0.17, 1)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'
        mx.inputs[1].default_value = 0.85; nt.links.new(wv.outputs['Fac'], mx.inputs[0])
        nt.links.new(nz.outputs['Fac'], mx.inputs[2]); mx.inputs[2].default_value = 0.1
        nt.links.new(mx.outputs[0], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Coat Weight'].default_value = 0.3
    return _mat('TV_hammer_wood', (0.5, 0.3, 0.15), 0.45, 0, extra)


def steel_mat():
    def extra(nt, b):
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900
        r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = 0.22; r.inputs['To Max'].default_value = 0.38
        nt.links.new(nz.outputs['Fac'], r.inputs['Value']); nt.links.new(r.outputs['Result'], b.inputs['Roughness'])
    return _mat('TV_hammer_steel', (0.56, 0.57, 0.6), 0.3, 1.0, extra)


def _loft(bm, sections):
    """sections: list of lists of Vector (same count); joins consecutive rings, caps ends"""
    rings = [[bm.verts.new(p) for p in s] for s in sections]
    n = len(sections[0])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    return rings


def _ellipse(c, rx, ry, n=16, axis='Z', rot=0.0):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        if axis == 'Z': pts.append(Vector((c[0] + x, c[1] + y, c[2])))
        elif axis == 'X': pts.append(Vector((c[0], c[1] + y, c[2] + x)))
    return pts


def _obj(name, bm, mat, coll, smooth=True, bevel=None, subsurf=0):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    if bevel:
        bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = bevel; bv.segments = 3; bv.limit_method = 'ANGLE'
    if subsurf:
        ss = o.modifiers.new('sub', 'SUBSURF'); ss.levels = subsurf; ss.render_levels = subsurf
    return o


def hammer(coll=None, name='Hammer'):
    """claw hammer, 33 cm. Local frame: handle along +Z (butt at z=0),
    striking face points +X, claw curls back toward -X and down.
    Origin = butt of the handle."""
    coll = coll or bpy.context.scene.collection
    root = bpy.data.objects.new(name, None); coll.objects.link(root); root.empty_display_size = 0.05
    # handle: oval, a bit fatter at the grip, swell at the butt, slimmer under the head
    bm = bmesh.new(); secs = []
    prof = [(0.0, 0.0150, 0.0115), (0.006, 0.0165, 0.0125), (0.02, 0.0160, 0.0120), (0.08, 0.0150, 0.0112),
            (0.15, 0.0140, 0.0105), (0.22, 0.0125, 0.0095), (0.27, 0.0118, 0.0090), (0.31, 0.0120, 0.0092)]
    for z, rx, ry in prof:
        secs.append(_ellipse((0, 0, z), rx, ry, 20))
    _loft(bm, secs)
    h = _obj(name + '_handle', bm, wood_mat(), coll, subsurf=1); h.parent = root
    # head
    st = steel_mat(); zc = 0.300
    bm = bmesh.new()
    # eye block around the handle top
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector((0.0, 0, zc)), None, Vector((0.034, 0.026, 0.036))))
    eye = _obj(name + '_eye', bm, st, coll, smooth=False, bevel=0.004); eye.parent = root
    # neck + striking face (cylinders along X)
    bm = bmesh.new()
    secs = [_ellipse((x, 0, zc), r, r, 24, 'X') for x, r in
            [(0.012, 0.0105), (0.035, 0.0100), (0.050, 0.0112), (0.056, 0.0140), (0.068, 0.0143), (0.072, 0.0138), (0.0735, 0.0128)]]
    _loft(bm, secs)
    neck = _obj(name + '_face', bm, st, coll, subsurf=1); neck.parent = root
    # claw: two tines, tapering, curving down; V-gap between them
    for side in (-1, 1):
        bm = bmesh.new(); secs = []
        N = 10
        for i in range(N + 1):
            t = i / N
            ang = math.radians(6 + 52 * t)              # bends down as it goes back
            R = 0.065
            cx = -0.012 - R * math.sin(ang) + R * math.sin(math.radians(6))
            cz = zc + 0.006 - (R * (1 - math.cos(ang)) - R * (1 - math.cos(math.radians(6))))
            wy = 0.0120 * (1 - 0.45 * t)                 # tine width (y), shrinking
            th = 0.0150 * (1 - 0.75 * t) + 0.0015          # tine thickness
            gap = 0.0008 + 0.0045 * t * t                    # V gap grows to the tip
            yc = side * (gap + wy / 2)
            # local frame: tangent along the arc
            tx, tz = -math.cos(ang), -math.sin(ang)
            nx, nz = -tz, tx
            ring = []
            for a in range(12):
                q = 2 * math.pi * a / 12
                u, v = 0.5 * wy * math.cos(q), 0.5 * th * math.sin(q)
                ring.append(Vector((cx + nx * v, yc + u, cz + nz * v)))
            secs.append(ring)
        _loft(bm, secs)
        cl = _obj(f'{name}_claw{side:+d}', bm, st, coll, subsurf=1); cl.parent = root
    return root


def cable(points, coll=None, name='PowerCable', radius=0.0035):
    coll = coll or bpy.context.scene.collection
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.bevel_depth = radius; cu.bevel_resolution = 4; cu.resolution_u = 24; cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu); coll.objects.link(o)
    o.data.materials.append(_mat('TV_cable_rubber', (0.018, 0.018, 0.02), 0.45))
    return o


def plug(coll=None, name='Plug'):
    """generic 2-prong plug. Local: blades point +X, flat side down, origin on the floor
    under the body centre."""
    coll = coll or bpy.context.scene.collection
    root = bpy.data.objects.new(name, None); coll.objects.link(root); root.empty_display_size = 0.02
    blk = _mat('TV_plug_black', (0.02, 0.02, 0.022), 0.35)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector((0, 0, 0.0095)), None, Vector((0.030, 0.034, 0.019))))
    body = _obj(name + '_body', bm, blk, coll, smooth=True, bevel=0.0065); body.parent = root
    # grip ridges on the sides
    for s in (-1, 1):
        for k in range(4):
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector((-0.009 + k * 0.006, s * 0.0172, 0.0095)), None, Vector((0.0025, 0.0016, 0.012))))
            r = _obj(f'{name}_rib{s}{k}', bm, blk, coll, smooth=False, bevel=0.0006); r.parent = root
    # strain relief toward -X
    bm = bmesh.new()
    secs = [_ellipse((x, 0, 0.0095), r, r, 16, 'X') for x, r in [(-0.012, 0.0075), (-0.022, 0.0065), (-0.032, 0.0050), (-0.040, 0.0040)]]
    secs = [[Vector((p.x, p.y, p.z)) for p in s] for s in secs]
    _loft(bm, secs)
    sr = _obj(name + '_relief', bm, blk, coll); sr.parent = root
    # brass blades
    brass = _mat('TV_plug_brass', (0.85, 0.66, 0.36), 0.25, 1.0)
    for s in (-1, 1):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector((0.015 + 0.008, s * 0.0063, 0.0095)), None, Vector((0.016, 0.0015, 0.0063))))
        bl = _obj(f'{name}_blade{s}', bm, brass, coll, smooth=False, bevel=0.0004); bl.parent = root
    return root


def outlet(coll=None, name='Outlet'):
    """generic duplex wall outlet. Local: plate in the XZ plane, front faces -Y... the
    caller rotates it; origin at the plate centre on the wall surface, front = +Y."""
    coll = coll or bpy.context.scene.collection
    root = bpy.data.objects.new(name, None); coll.objects.link(root); root.empty_display_size = 0.03
    ivory = _mat('TV_outlet_ivory', (0.80, 0.77, 0.70), 0.35)
    dark = _mat('TV_outlet_hole', (0.01, 0.01, 0.01), 0.8)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector((0, 0.003, 0)), None, Vector((0.070, 0.006, 0.114))))
    pl = _obj(name + '_plate', bm, ivory, coll, smooth=True, bevel=0.0028); pl.parent = root
    for zc in (0.0195, -0.0195):
        bm = bmesh.new()
        secs = [_ellipse((0, y, zc), 0.0170, 0.0155, 32, 'Z') for y in (0.0055, 0.0095)]
        # face of the receptacle: an oval with flat top/bottom, built along Y
        rings = []
        for y in (0.0055, 0.0098):
            ring = []
            for i in range(32):
                a = 2 * math.pi * i / 32
                x = 0.0170 * math.cos(a); z = max(-0.0135, min(0.0135, 0.0175 * math.sin(a)))
                ring.append(Vector((x, y, zc + z)))
            rings.append(ring)
        _loft(bm, rings)
        rc = _obj(f'{name}_face{zc:+.3f}', bm, ivory, coll, smooth=True, bevel=0.0008); rc.parent = root
        # slots (recessed dark), the left one taller (polarised), round ground hole below
        for x, hgt in ((-0.0063, 0.0080), (0.0063, 0.0066)):
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector((x, 0.0094, zc + 0.003)), None, Vector((0.0020, 0.0012, hgt))))
            s = _obj(f'{name}_slot', bm, dark, coll, smooth=False); s.parent = root
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.0024, radius2=0.0024, depth=0.0012,
                              matrix=Matrix.LocRotScale(Vector((0, 0.0094, zc - 0.0078)), Matrix.Rotation(math.pi / 2, 3, 'X'), None))
        g = _obj(f'{name}_ground', bm, dark, coll, smooth=True); g.parent = root
    # centre screw
    steel = _mat('TV_screw', (0.7, 0.7, 0.68), 0.3, 1.0)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.0032, radius2=0.0028, depth=0.0012,
                          matrix=Matrix.LocRotScale(Vector((0, 0.0064, 0)), Matrix.Rotation(math.pi / 2, 3, 'X'), None))
    sc = _obj(name + '_screw', bm, steel, coll); sc.parent = root
    return root
