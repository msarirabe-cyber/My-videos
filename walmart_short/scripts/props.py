"""Props built in code (no model available): wire shopping cart, big TV box, toy boxes, handcuffs.
Cart local frame: pushed towards +Y, handle bar along X at y=0, z=1.00; basket y 0.08..0.98."""
import bpy, math, random, os
from mathutils import Vector
import store


def wire(name, pts, r, m, coll, cyclic=False):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = r; cu.bevel_resolution = 2; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    sp.use_cyclic_u = cyclic
    o = bpy.data.objects.new(name, cu); coll.objects.link(o); o.data.materials.append(m)
    return o


def lerp(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def cart(name='Cart', loc=(0, 0, 0), rot_z=0.0, parent_coll=None):
    coll = bpy.data.collections.new(name); (parent_coll or bpy.context.scene.collection).children.link(coll)
    root = bpy.data.objects.new(name, None); coll.objects.link(root)
    chrome = store.mat('cart_chrome', (0.8, 0.81, 0.83), 0.22, 1.0)
    plastic = store.mat('cart_plastic', (0.08, 0.22, 0.6), 0.45)
    rubber = store.mat('cart_rubber', (0.03, 0.03, 0.03), 0.8)
    parts = []
    # basket corners: top rectangle wider at the back, bottom narrower and raised
    top = dict(y0=0.08, y1=0.98, z=0.98, w0=0.56, w1=0.50)
    bot = dict(y0=0.14, y1=0.86, z=0.55, w0=0.48, w1=0.40)
    def ring(d, t):  # point list of a horizontal rectangle at fraction t between bottom and top
        y0 = bot['y0'] + (d['y0'] - bot['y0']) * t if False else None
    def rect(y0, y1, z, w0, w1):
        return [(-w0 / 2, y0, z), (w0 / 2, y0, z), (w1 / 2, y1, z), (-w1 / 2, y1, z)]
    T = rect(top['y0'], top['y1'], top['z'], top['w0'], top['w1'])
    B = rect(bot['y0'], bot['y1'], bot['z'], bot['w0'], bot['w1'])
    parts.append(wire('rimTop', T, 0.007, chrome, coll, True))
    parts.append(wire('rimBot', B, 0.006, chrome, coll, True))
    for t in (0.33, 0.66):
        parts.append(wire('rimMid', [lerp(B[i], T[i], t) for i in range(4)], 0.0035, chrome, coll, True))
    # vertical wires on the 4 sides
    for a, b, n in ((0, 1, 12), (1, 2, 18), (2, 3, 10), (3, 0, 18)):
        for k in range(n + 1):
            u = k / n
            parts.append(wire('v', [lerp(B[a], B[b], u), lerp(T[a], T[b], u)], 0.0028, chrome, coll))
    # basket floor grid
    for k in range(9):
        u = k / 8
        parts.append(wire('f', [lerp(B[0], B[3], u), lerp(B[1], B[2], u)], 0.0028, chrome, coll))
    for k in range(13):
        u = k / 12
        parts.append(wire('f', [lerp(B[0], B[1], u), lerp(B[3], B[2], u)], 0.0028, chrome, coll))
    # handle: posts up from the back of the basket, plastic grip bar
    for s in (-1, 1):
        parts.append(wire('hpost', [(s * 0.27, 0.10, 0.62), (s * 0.29, 0.02, 1.0), (s * 0.27, 0.0, 1.02)], 0.009, chrome, coll))
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.016, depth=0.56, location=(0, 0.0, 1.02), rotation=(0, math.pi / 2, 0))
    g = bpy.context.object; g.name = 'CartGrip'; g.data.materials.append(plastic); coll.objects.link(g)
    for c in list(g.users_collection):
        if c != coll: c.objects.unlink(g)
    md = g.modifiers.new('bev', 'BEVEL'); md.width = 0.004; md.segments = 2
    bpy.ops.object.shade_smooth()
    parts.append(g)
    # chassis: two side rails + legs + lower tray
    for s in (-1, 1):
        parts.append(wire('rail', [(s * 0.22, 0.08, 0.14), (s * 0.18, 1.0, 0.14)], 0.011, chrome, coll))
        parts.append(wire('leg', [(s * 0.22, 0.10, 0.14), (s * 0.24, 0.14, 0.55)], 0.011, chrome, coll))
        parts.append(wire('leg2', [(s * 0.18, 0.95, 0.14), (s * 0.20, 0.86, 0.55)], 0.009, chrome, coll))
    for k in range(7):
        y = 0.25 + k * 0.1
        parts.append(wire('tray', [(-0.2, y, 0.2), (0.2, y, 0.2)], 0.0035, chrome, coll))
    for s in (-1, 1):
        parts.append(wire('trayside', [(s * 0.2, 0.25, 0.2), (s * 0.2, 0.85, 0.2)], 0.005, chrome, coll))
    # casters: wheel + fork
    for x, y in ((-0.2, 0.12), (0.2, 0.12), (-0.17, 0.96), (0.17, 0.96)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.055, depth=0.03, location=(x, y, 0.055), rotation=(0, math.pi / 2, 0))
        w = bpy.context.object; w.name = 'Wheel'; w.data.materials.append(rubber)
        md = w.modifiers.new('bev', 'BEVEL'); md.width = 0.008; md.segments = 3
        bpy.ops.object.shade_smooth()
        for c in list(w.users_collection): c.objects.unlink(w)
        coll.objects.link(w); parts.append(w)
        parts.append(wire('fork', [(x - 0.022, y, 0.055), (x - 0.022, y, 0.13), (x + 0.022, y, 0.13), (x + 0.022, y, 0.055)], 0.004, chrome, coll))
    for p in parts:
        p.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rot_z)
    root['grip_z'] = 1.02; root['basket_floor_z'] = 0.556
    return root, coll


def _box_mesh_obj(name, size, m, coll, bev=0.006):
    o = store.bevel_box(name, size, (0, 0, 0), m, bev=bev, coll=coll, segs=2)
    return o


def print_mat(name, base, accent, pattern='stripes'):
    """printed cardboard: base colour + graphic shapes (no text)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    if pattern == 'stripes':
        w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 3.0; w.inputs['Distortion'].default_value = 0
        nt.links.new(tc.outputs['Object'], w.inputs['Vector']); fac = w.outputs['Fac']
    else:
        w = nt.nodes.new('ShaderNodeTexVoronoi'); w.inputs['Scale'].default_value = 6.0
        nt.links.new(tc.outputs['Object'], w.inputs['Vector']); fac = w.outputs['Distance']
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].color = (*base, 1); ramp.color_ramp.elements[1].position = 0.6
    ramp.color_ramp.elements[1].color = (*accent, 1)
    nt.links.new(fac, ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.4
    return m


def tv_box(name='TVBox', coll=None):
    """50-inch TV carton 1.25 x 0.78 x 0.15 m lying flat (big printed face up): brown cardboard
    edges, printed top with a dark-framed sunset 'screen' picture (no text). Origin at the bottom centre."""
    coll = coll or bpy.context.scene.collection
    m_card = bpy.data.materials.new('tv_cardboard'); m_card.use_nodes = True
    nt = m_card.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 6
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.42, 0.27, 0.13, 1); ramp.color_ramp.elements[1].color = (0.55, 0.37, 0.19, 1)
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    body = store.bevel_box(name, (1.25, 0.78, 0.15), (0, 0, 0.075), m_card, bev=0.005, coll=coll)
    body.location = (0, 0, 0)
    me = body.data
    for v in me.vertices: v.co.z += 0.075
    m_print = bpy.data.materials.new('tv_print'); m_print.use_nodes = True; nt = m_print.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.02, 0.05, 0.25, 1); ramp.color_ramp.elements[1].color = (1.0, 0.45, 0.12, 1)
    ramp.color_ramp.elements[1].position = 0.8
    e = ramp.color_ramp.elements.new(0.5); e.color = (0.8, 0.22, 0.3, 1)
    nt.links.new(sep.outputs['Y'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.3
    blue = store.mat('tv_print_blue', (0.03, 0.18, 0.55), 0.35)
    # printed layers: 0.6 mm thin, stacked 0.1 mm apart, the first 1 mm proud of the box top (no overlaps)
    for nm, sz, z, m in (('TVPrintBand', (1.2, 0.74, 0.0006), 0.1513, blue), ('TVPrintFrame', (0.9, 0.56, 0.0006), 0.1520, store.mat('tvframe', (0.02, 0.02, 0.025), 0.3)),
                         ('TVPrint', (0.84, 0.50, 0.0006), 0.1527, m_print), ('TVHills', (0.84, 0.10, 0.0006), 0.1534, store.mat('hills', (0.02, 0.05, 0.06), 0.4))):
        o = store.bevel_box(nm, sz, (0, -0.2 if nm == 'TVHills' else 0, z), m, bev=0, coll=coll); o.parent = body
    body['size'] = (1.25, 0.78, 0.15)
    return body


def toy_box(name, size, base, accent, coll=None, pattern='stripes'):
    coll = coll or bpy.context.scene.collection
    m = print_mat(name + '_m', base, accent, pattern)
    o = store.bevel_box(name, size, (0, 0, size[2] / 2), m, bev=0.005, coll=coll)
    # clear plastic window on the front with a toy shape inside (a ball)
    # 0.6 mm window film, 1 mm proud of the front face
    win = store.bevel_box(name + '_win', (size[0] * 0.6, 0.0006, size[2] * 0.5), (0, -size[1] / 2 - 0.0013, size[2] * 0.55),
                          store.mat('win', (0.9, 0.95, 1), 0.05, trans=0.9), bev=0, coll=coll)
    win.parent = o; win.location = (0, -size[1] / 2 - 0.0013, size[2] * 0.05)   # box mesh is centred on its origin
    o['size'] = size
    return o


def handcuffs(name='Cuffs', coll=None):
    """two steel cuff rings (inner diameter 6.2 cm) joined by a 3-link chain; ring axes along X.
    Origin at the chain centre; rings at x = +-0.055"""
    coll = coll or bpy.context.scene.collection
    steel = store.mat('steel', (0.75, 0.76, 0.78), 0.18, 1.0)
    root = bpy.data.objects.new(name, None); coll.objects.link(root)
    for s in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.036, minor_radius=0.0055, major_segments=40, minor_segments=10,
                                         location=(s * 0.075, 0, 0), rotation=(0, math.pi / 2, 0))
        r = bpy.context.object; r.name = 'CuffRing'; r.scale = (1, 1, 1.6); r.data.materials.append(steel)
        bpy.ops.object.shade_smooth()
        for c in list(r.users_collection): c.objects.unlink(r)
        coll.objects.link(r); r.parent = root
        # lock box on the ring
        lb = store.bevel_box('CuffLock', (0.016, 0.026, 0.03), (s * 0.075, 0, 0.044), steel, bev=0.003, coll=coll); lb.parent = root
    for k, x in enumerate((-0.02, 0.0, 0.02)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.008, minor_radius=0.0022, major_segments=20, minor_segments=8,
                                         location=(x, 0, 0.05), rotation=(math.pi / 2 if k % 2 else 0, 0, math.pi / 2))
        l = bpy.context.object; l.name = 'CuffLink'; l.scale = (1.6, 1, 1); l.data.materials.append(steel)
        bpy.ops.object.shade_smooth()
        for c in list(l.users_collection): c.objects.unlink(l)
        coll.objects.link(l); l.parent = root
    for s in (-1, 1):
        sw = store.bevel_box('CuffSwivel', (0.02, 0.008, 0.008), (s * 0.04, 0, 0.05), steel, bev=0.002, coll=coll); sw.parent = root
    return root
