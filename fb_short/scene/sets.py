"""Sets built in code: the victim's two-story house (living room + bedroom),
the street, Parker's own living room. Units: meters, Z up, street toward -Y."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

R = random.Random(7)
MATS = {}
SET = None


def col(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def put(o, cname='set'):
    for c in o.users_collection:
        c.objects.unlink(o)
    col(cname).objects.link(o)
    return o


def mat(name, color=(0.8, 0.8, 0.8), rough=0.6, metal=0.0, emit=None, es=0.0, noise=0.0, nscale=20.0, bump=0.0,
        bscale=40.0, alpha=None, transmission=0.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if transmission:
        b.inputs['Transmission Weight'].default_value = transmission
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = es
    tc = nt.nodes.new('ShaderNodeTexCoord')
    if noise:
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = nscale
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['To Min'].default_value = 1 - noise
        mr.inputs['To Max'].default_value = 1 + noise * 0.3
        nt.links.new(n.outputs['Fac'], mr.inputs[0])
        mx = nt.nodes.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = 1
        mx.inputs[6].default_value = (*color, 1)
        nt.links.new(mr.outputs[0], mx.inputs[7])
        nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    if bump:
        n2 = nt.nodes.new('ShaderNodeTexNoise')
        n2.inputs['Scale'].default_value = bscale
        nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        nt.links.new(n2.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if alpha is not None:
        b.inputs['Alpha'].default_value = alpha
    MATS[name] = m
    return m


def stripes_mat(name, c1, c2, scale, axis='Z', rough=0.7, bump=0.2):
    """Wave-band material (siding, floorboards, wallpaper)."""
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w = nt.nodes.new('ShaderNodeTexWave')
    w.wave_type = 'BANDS'
    w.bands_direction = axis
    w.wave_profile = 'SAW'
    w.inputs['Scale'].default_value = scale
    w.inputs['Distortion'].default_value = 0
    nt.links.new(tc.outputs['Generated' if False else 'Object'], w.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].color = (*c2, 1)
    nt.links.new(w.outputs['Fac'], ramp.inputs[0])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 8
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    mx.blend_type = 'MULTIPLY'
    mx.inputs['Factor'].default_value = 0.25
    nt.links.new(ramp.outputs[0], mx.inputs[6])
    nt.links.new(nz.outputs['Color'], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = bump
    nt.links.new(w.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    MATS[name] = m
    return m


def box(name, x0, x1, y0, y1, z0, z1, m, cname='set', bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = name
    o.scale = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL')
        bv.width = bevel
        bv.segments = 2
    if m:
        o.data.materials.append(m)
    return put(o, cname)


def cyl(name, x, y, z0, z1, r, m, cname='set', verts=24, rot=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=z1 - z0, location=(x, y, (z0 + z1) / 2))
    o = bpy.context.object
    o.name = name
    if rot:
        o.rotation_euler = rot
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return put(o, cname)


def wall(name, axis, fixed, a0, a1, z0, z1, t, m, holes=(), cname='set'):
    """Axis-aligned wall along 'x' or 'y' between a0..a1 at fixed coord (face at fixed, thickness t
    toward +). holes: list of (h0,h1,hz0,hz1). Built from boxes so openings are real."""
    segs = []
    cuts = sorted(holes)
    # vertical strips between holes, full height
    pos = a0
    for (h0, h1, hz0, hz1) in cuts:
        if h0 > pos:
            segs.append((pos, h0, z0, z1))
        if hz0 > z0:
            segs.append((h0, h1, z0, hz0))
        if hz1 < z1:
            segs.append((h0, h1, hz1, z1))
        pos = h1
    if pos < a1:
        segs.append((pos, a1, z0, z1))
    out = []
    for i, (s0, s1, sz0, sz1) in enumerate(segs):
        if axis == 'x':
            out.append(box('%s_%d' % (name, i), s0, s1, fixed, fixed + t, sz0, sz1, m, cname))
        else:
            out.append(box('%s_%d' % (name, i), fixed, fixed + t, s0, s1, sz0, sz1, m, cname))
    return out


# =========================================================================== house
H = dict(x0=-6.0, x1=6.0, y0=0.0, y1=7.0, t=0.16, f1=2.7, slab=0.22, f2=5.45, ridge=7.3)
W1 = dict(x0=-4.65, x1=-3.35, z0=0.45, z1=2.35)   # living-room window he climbs through
DOOR = dict(x0=-1.75, x1=-0.75, z0=0.0, z1=2.12)
BEDWIN = dict(x0=2.4, x1=3.6, z0=0.9, z1=2.1)
INNER_DOOR = dict(y0=3.0, y1=4.0, z1=2.1)


def house(prefix, ox, oy, siding=(0.72, 0.74, 0.70), trim=(0.92, 0.92, 0.9), roofc=(0.16, 0.13, 0.12),
          interior=False, rot=0.0):
    cname = prefix
    sid = stripes_mat(prefix + '_siding', tuple(c * 0.86 for c in siding), siding, 3.2, 'Z', rough=0.65, bump=0.5)
    trm = mat('trim_white', trim, rough=0.5)
    roofm = stripes_mat(prefix + '_shingle', tuple(c * 0.7 for c in roofc), roofc, 4.5, 'Z', rough=0.9, bump=0.8)
    glass = mat('glass_dark', (0.02, 0.03, 0.04), rough=0.05, metal=0.0, transmission=0.0)
    x0, x1, y0, y1, t = H['x0'], H['x1'], H['y0'], H['y1'], H['t']
    f1, f2 = H['f1'], H['f2']
    objs = []
    fh = [(W1['x0'], W1['x1'], W1['z0'], W1['z1']), (DOOR['x0'], DOOR['x1'], DOOR['z0'], DOOR['z1']),
          (BEDWIN['x0'], BEDWIN['x1'], BEDWIN['z0'], BEDWIN['z1'])]
    up = [(-4.4, -3.2, 3.55, 4.85), (-0.6, 0.6, 3.55, 4.85), (2.6, 3.8, 3.55, 4.85)]
    objs += wall(prefix + '_front1', 'x', y0, x0, x1, 0, f1, t, sid, fh, cname)
    objs += wall(prefix + '_front2', 'x', y0, x0, x1, f1, f2, t, sid, [(a, b, c - f1 + f1, d) for a, b, c, d in up], cname)
    objs += wall(prefix + '_back', 'x', y1 - t, x0, x1, 0, f2, t, sid, [(-3.5, -2.5, 3.6, 4.8), (2.5, 3.5, 3.6, 4.8)], cname)
    objs += wall(prefix + '_left', 'y', x0, y0, y1, 0, f2, t, sid, [(2.2, 3.4, 3.6, 4.8)], cname)
    objs += wall(prefix + '_right', 'y', x1 - t, y0, y1, 0, f2, t, sid, [(3.8, 5.0, 0.9, 2.1), (2.2, 3.4, 3.6, 4.8)], cname)
    # slab between floors (also living-room ceiling)
    objs.append(box(prefix + '_slab', x0, x1, y0, y1, f1, f1 + H['slab'], mat('ceiling', (0.85, 0.84, 0.8), rough=0.9), cname))
    # gable roof (ridge along X)
    bm = bmesh.new()
    ov = 0.45
    ry0, ry1 = y0 - ov, y1 + ov
    rx0, rx1 = x0 - ov, x1 + ov
    zr, ze = H['ridge'], f2 - 0.25
    ym = (y0 + y1) / 2
    vs = [bm.verts.new(v) for v in [(rx0, ry0, ze), (rx1, ry0, ze), (rx1, ym, zr), (rx0, ym, zr),
                                     (rx0, ry1, ze), (rx1, ry1, ze)]]
    bm.faces.new((vs[0], vs[1], vs[2], vs[3]))
    bm.faces.new((vs[3], vs[2], vs[5], vs[4]))
    me = bpy.data.meshes.new(prefix + '_roof')
    bm.to_mesh(me)
    ro = bpy.data.objects.new(prefix + '_roof', me)
    bpy.context.scene.collection.objects.link(ro)
    so = ro.modifiers.new('s', 'SOLIDIFY')
    so.thickness = 0.18
    ro.data.materials.append(roofm)
    put(ro, cname)
    objs.append(ro)
    # gable triangles
    for gx, nm in ((x0, 'gL'), (x1 - t, 'gR')):
        bm = bmesh.new()
        v = [bm.verts.new(p) for p in [(gx, y0, f2), (gx, y1, f2), (gx, ym, zr - 0.05)]]
        bm.faces.new(v)
        me = bpy.data.meshes.new(prefix + nm)
        bm.to_mesh(me)
        g = bpy.data.objects.new(prefix + '_' + nm, me)
        bpy.context.scene.collection.objects.link(g)
        g.modifiers.new('s', 'SOLIDIFY').thickness = t
        g.data.materials.append(sid)
        put(g, cname)
        objs.append(g)
    # chimney
    objs.append(box(prefix + '_chimney', 3.6, 4.4, 4.6, 5.4, 5.0, 8.1, mat('brick', (0.36, 0.12, 0.08), rough=0.9, noise=0.4, nscale=30, bump=0.4, bscale=60), cname))
    # trims: corner boards, window frames, upstairs window glass (dark/lit)
    for (a, b, c, d) in up:
        objs += frame(prefix + '_upwin%.1f' % a, 'x', y0, a, b, c, d, trm, cname)
        objs.append(box(prefix + '_upglass%.1f' % a, a, b, y0 + 0.07, y0 + 0.09, c, d, mat('win_lit_dim', (0.05, 0.05, 0.06), emit=(1.0, 0.75, 0.4), es=0.6) if R.random() < 0.35 else glass, cname))
        objs += shutters(prefix + 'sh%.1f' % a, a, b, c, d, y0, cname)
    if not interior:
        for (a, b, c, d) in fh:
            if (a, b) == (DOOR['x0'], DOOR['x1']):
                objs.append(box(prefix + '_door', a, b, y0 + 0.04, y0 + 0.1, c, d, mat('door_red', (0.35, 0.05, 0.04), rough=0.4), cname))
            else:
                objs.append(box(prefix + '_glass%.1f' % a, a, b, y0 + 0.07, y0 + 0.09, c, d, mat('win_lit', (0.1, 0.08, 0.05), emit=(1.0, 0.72, 0.38), es=1.2) if R.random() < 0.5 else glass, cname))
            objs += frame(prefix + '_fw%.1f' % a, 'x', y0, a, b, c, d, trm, cname)
        for gx in (x0 + 0.08, x1 - 0.08):
            pass
    # porch: steps + roof + posts
    objs.append(box(prefix + '_step1', DOOR['x0'] - 0.5, DOOR['x1'] + 0.5, -1.2, 0.0, 0.0, 0.12, mat('concrete', (0.5, 0.5, 0.48), rough=0.9, noise=0.3, nscale=12), cname))
    objs.append(box(prefix + '_porchroof', DOOR['x0'] - 0.9, DOOR['x1'] + 0.9, -1.5, 0.0, 2.55, 2.68, trm, cname))
    for px in (DOOR['x0'] - 0.75, DOOR['x1'] + 0.75):
        objs.append(cyl(prefix + '_post%.1f' % px, px, -1.35, 0.12, 2.55, 0.06, trm, cname))
    # foundation strip
    fm = mat('concrete', (0.5, 0.5, 0.48))
    objs.append(box(prefix + '_foundF', x0 - 0.03, x1 + 0.03, y0 - 0.03, y0 + 0.01, -0.1, 0.18, fm, cname))
    objs.append(box(prefix + '_foundB', x0 - 0.03, x1 + 0.03, y1 - 0.01, y1 + 0.03, -0.1, 0.18, fm, cname))
    objs.append(box(prefix + '_foundL', x0 - 0.03, x0 + 0.01, y0, y1, -0.1, 0.18, fm, cname))
    objs.append(box(prefix + '_foundR', x1 - 0.01, x1 + 0.03, y0, y1, -0.1, 0.18, fm, cname))
    for o in objs:
        o.location.x += ox
        o.location.y += oy
    if rot:
        bpy.context.view_layer.update()
        piv = Vector((ox, oy, 0))
        Mr = Matrix.Translation(piv) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Translation(-piv)
        for o in objs:
            if o.parent is None:
                o.matrix_world = Mr @ o.matrix_world
    return objs


def frame(name, axis, y, a, b, c, d, m, cname, w=0.09, depth=0.05):
    out = []
    out.append(box(name + 'L', a - w, a, y - depth, y + 0.02, c - w, d + w, m, cname))
    out.append(box(name + 'R', b, b + w, y - depth, y + 0.02, c - w, d + w, m, cname))
    out.append(box(name + 'T', a - w, b + w, y - depth, y + 0.02, d, d + w, m, cname))
    out.append(box(name + 'B', a - w - 0.04, b + w + 0.04, y - depth - 0.05, y + 0.02, c - w, c, m, cname))
    return out


def shutters(name, a, b, c, d, y, cname):
    m = stripes_mat('shutter', (0.08, 0.13, 0.1), (0.12, 0.2, 0.15), 30, 'Z', rough=0.6, bump=0.3)
    return [box(name + 'a', a - 0.5, a - 0.12, y - 0.06, y - 0.02, c, d, m, cname),
            box(name + 'b', b + 0.12, b + 0.5, y - 0.06, y - 0.02, c, d, m, cname)]


# =========================================================================== interior
def interior():
    cname = 'interior'
    x0, x1, y0, y1, t, f1 = H['x0'], H['x1'], H['y0'], H['y1'], H['t'], H['f1']
    floor = stripes_mat('floorboards', (0.33, 0.2, 0.1), (0.42, 0.27, 0.14), 6.0, 'X', rough=0.45, bump=0.25)
    box('floor', x0 + t, x1 - t, y0 + t, y1 - t, -0.05, 0.0, floor, cname)
    lw = mat('wall_living', (0.62, 0.55, 0.42), rough=0.85, noise=0.08, nscale=5)
    bw = mat('wall_bed', (0.45, 0.52, 0.6), rough=0.85, noise=0.08, nscale=5)
    # interior wall between living (x<0) and bedroom (x>0) with doorway
    wall('partition', 'y', -0.06, y0 + t, y1 - t, 0, f1, 0.12, lw,
         [(INNER_DOOR['y0'], INNER_DOOR['y1'], 0, INNER_DOOR['z1'])], cname)
    # wall paint planes inside
    box('lv_back_paint', x0 + t, -0.06, y1 - t - 0.01, y1 - t, 0, f1, lw, cname)
    box('lv_left_paint', x0 + t, x0 + t + 0.01, y0 + t, y1 - t, 0, f1, lw, cname)
    wall('lv_front_paint', 'x', y0 + t, x0 + t, -0.06, 0, f1, 0.01, lw,
         [(W1['x0'], W1['x1'], W1['z0'], W1['z1']), (DOOR['x0'], DOOR['x1'], DOOR['z0'], DOOR['z1'])], cname)
    box('bd_back_paint', 0.06, x1 - t, y1 - t - 0.01, y1 - t, 0, f1, bw, cname)
    wall('bd_right_paint', 'y', x1 - t - 0.01, y0 + t, y1 - t, 0, f1, 0.01, bw, [(3.8, 5.0, 0.9, 2.1)], cname)
    wall('bd_front_paint', 'x', y0 + t, 0.06, x1 - t, 0, f1, 0.01, bw, [(BEDWIN['x0'], BEDWIN['x1'], BEDWIN['z0'], BEDWIN['z1'])], cname)
    # baseboards
    bb = mat('baseboard', (0.9, 0.9, 0.86), rough=0.5)
    box('bb1', x0 + t, -0.06, y1 - t - 0.03, y1 - t - 0.01, 0, 0.1, bb, cname)
    box('bb2', x0 + t + 0.01, x0 + t + 0.03, y0 + t, y1 - t, 0, 0.1, bb, cname)
    trm = mat('trim_white', (0.92, 0.92, 0.9))
    # living window: frame + sash (lower sash animated up)
    frame('w1in', 'x', y0 + t + 0.06, W1['x0'], W1['x1'], W1['z0'], W1['z1'], trm, cname, w=0.07, depth=0.0)
    frame('w1out', 'x', y0, W1['x0'], W1['x1'], W1['z0'], W1['z1'], trm, cname)
    zm = (W1['z0'] + W1['z1']) / 2
    gl = mat('glass', (0.8, 0.85, 0.9), rough=0.02, transmission=1.0)
    upper = box('w1_upper_glass', W1['x0'] + 0.04, W1['x1'] - 0.04, 0.035, 0.045, zm, W1['z1'] - 0.03, gl, cname)
    box('w1_upper_rail', W1['x0'], W1['x1'], 0.03, 0.05, zm - 0.03, zm + 0.02, trm, cname)
    # lower sash as one object group (parent empty animates up)
    e = bpy.data.objects.new('w1_sash', None)
    bpy.context.scene.collection.objects.link(e)
    put(e, cname)
    sash = [box('w1_lower_glass', W1['x0'] + 0.04, W1['x1'] - 0.04, 0.085, 0.095, W1['z0'] + 0.03, zm, gl, cname),
            box('w1_lower_rail', W1['x0'] + 0.02, W1['x1'] - 0.02, 0.08, 0.1, W1['z0'], W1['z0'] + 0.06, trm, cname),
            box('w1_lower_top', W1['x0'] + 0.02, W1['x1'] - 0.02, 0.08, 0.1, zm - 0.05, zm, trm, cname),
            box('w1_lower_l', W1['x0'], W1['x0'] + 0.05, 0.08, 0.1, W1['z0'], zm, trm, cname),
            box('w1_lower_r', W1['x1'] - 0.05, W1['x1'], 0.08, 0.1, W1['z0'], zm, trm, cname)]
    for s in sash:
        s.parent = e
    # interior sill (stool)
    box('w1_stool', W1['x0'] - 0.1, W1['x1'] + 0.1, y0 + t, y0 + t + 0.08, W1['z0'] - 0.04, W1['z0'], trm, cname)
    # curtains
    cur = mat('curtain', (0.45, 0.12, 0.1), rough=0.95, noise=0.2, nscale=3)
    for i, (a, b) in enumerate(((W1['x0'] - 0.45, W1['x0'] - 0.1), (W1['x1'] + 0.1, W1['x1'] + 0.45))):
        c = box('curtain%d' % i, a, b, y0 + t + 0.1, y0 + t + 0.16, 0.25, 2.45, cur, cname)
        c.modifiers.new('w', 'WAVE')
    box('curtain_rod', W1['x0'] - 0.5, W1['x1'] + 0.5, y0 + t + 0.12, y0 + t + 0.14, 2.45, 2.48, mat('brass', (0.6, 0.45, 0.2), rough=0.3, metal=1), cname)
    # bedroom window glass (closed)
    box('bedwin_glass', BEDWIN['x0'], BEDWIN['x1'], 0.06, 0.08, BEDWIN['z0'], BEDWIN['z1'], gl, cname)
    frame('bwin', 'x', y0 + t + 0.06, BEDWIN['x0'], BEDWIN['x1'], BEDWIN['z0'], BEDWIN['z1'], trm, cname, w=0.07, depth=0.0)
    # front door (interior side, hinged at x0 so it can swing open)
    d = bpy.data.objects.new('front_door_pivot', None)
    bpy.context.scene.collection.objects.link(d)
    put(d, cname)
    d.location = (DOOR['x0'], 0.1, 0)
    dm = mat('door_red', (0.35, 0.05, 0.04), rough=0.4)
    dp = box('front_door', DOOR['x0'], DOOR['x1'], 0.06, 0.12, 0.0, DOOR['z1'], dm, cname)
    knob = cyl('door_knob', DOOR['x1'] - 0.1, 0.16, 1.0, 1.0 + 0.05, 0.03, mat('brass', (0.6, 0.45, 0.2)), cname, rot=(math.radians(90), 0, 0))
    for o in (dp, knob):
        o.parent = d
        o.matrix_parent_inverse = Matrix.Translation(-d.location)
    furnish_living(cname)
    furnish_bedroom(cname)
    return e, d


def furnish_living(cname):
    # rug
    box('rug', -4.8, -1.4, 1.3, 4.6, 0.0, 0.012, mat('rug', (0.35, 0.1, 0.08), rough=1.0, noise=0.5, nscale=40), cname)
    # couch along partition side facing -x? keep: couch facing the window wall at y≈5.6
    cm = mat('couch', (0.22, 0.25, 0.32), rough=0.95, noise=0.15, nscale=15, bump=0.15, bscale=80)
    box('couch_base', -4.2, -1.8, 5.85, 6.75, 0.08, 0.45, cm, cname, bevel=0.04)
    box('couch_back', -4.2, -1.8, 6.5, 6.8, 0.45, 0.95, cm, cname, bevel=0.06)
    box('couch_armL', -4.35, -4.1, 5.85, 6.8, 0.08, 0.68, cm, cname, bevel=0.05)
    box('couch_armR', -1.9, -1.65, 5.85, 6.8, 0.08, 0.68, cm, cname, bevel=0.05)
    for i, x in enumerate((-3.6, -2.4)):
        box('cushion%d' % i, x - 0.58, x + 0.58, 5.85, 6.5, 0.45, 0.56, cm, cname, bevel=0.05)
    # coffee table
    wood = stripes_mat('wood', (0.25, 0.13, 0.06), (0.35, 0.19, 0.09), 25, 'X', rough=0.4, bump=0.1)
    box('ctable_top', -3.6, -2.4, 4.4, 5.1, 0.4, 0.45, wood, cname, bevel=0.01)
    for (x, y) in ((-3.55, 4.45), (-2.45, 4.45), (-3.55, 5.05), (-2.45, 5.05)):
        box('ctleg', x - 0.03, x + 0.03, y - 0.03, y + 0.03, 0, 0.4, wood, cname)
    # floor lamp (warm) near couch
    cyl('lamp_pole', -4.7, 6.4, 0.02, 1.55, 0.015, mat('brass', (0.6, 0.45, 0.2)), cname)
    cyl('lamp_base', -4.7, 6.4, 0.0, 0.03, 0.16, mat('brass', (0.6, 0.45, 0.2)), cname)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.26, radius2=0.16, depth=0.3, location=(-4.7, 6.4, 1.62))
    sh = bpy.context.object
    sh.name = 'lamp_shade'
    sh.data.materials.append(mat('lampshade', (0.95, 0.85, 0.65), rough=0.9, emit=(1.0, 0.75, 0.42), es=2.5))
    put(sh, cname)
    # bookshelf on back wall
    sm = wood
    box('shelf_body', -1.4, -0.3, 6.5, 6.84, 0.0, 1.9, sm, cname)
    for i in range(4):
        z = 0.35 + i * 0.42
        for j in range(7):
            c = [(0.5, 0.1, 0.1), (0.1, 0.2, 0.45), (0.15, 0.35, 0.15), (0.6, 0.5, 0.2), (0.3, 0.3, 0.3)][R.randrange(5)]
            x = -1.33 + j * 0.13
            box('book', x, x + 0.1, 6.48, 6.62, z, z + 0.26 + R.random() * 0.06, mat('book%s' % str(c), c, rough=0.7), cname)
    # picture frames on the back wall
    for i, x in enumerate((-4.6, -3.0)):
        box('pic%d' % i, x, x + 0.7, 6.82, 6.84, 1.45, 1.95, mat('frame_dark', (0.08, 0.05, 0.03)), cname)
        box('picin%d' % i, x + 0.05, x + 0.65, 6.81, 6.82, 1.5, 1.9, mat('pic%d' % i, [(0.4, 0.55, 0.7), (0.65, 0.5, 0.3)][i], rough=0.6, noise=0.6, nscale=4), cname)
    # ceiling light fixture
    cyl('ceil_light', -3.0, 3.5, 2.62, 2.7, 0.22, mat('ceil_glass', (0.9, 0.9, 0.85), emit=(1, 0.85, 0.6), es=0.3), cname)
    desk_area(cname)


DESK = dict(x=-5.84, y=2.9, top=0.75)   # desk against the left wall; user faces -X


def desk_area(cname):
    wood = stripes_mat('deskwood', (0.3, 0.17, 0.08), (0.38, 0.22, 0.1), 30, 'Y', rough=0.35, bump=0.05)
    x, y, top = DESK['x'], DESK['y'], DESK['top']
    # desk: 0.7 deep (x from wall), 1.4 wide (y)
    box('desk_top', x, x + 0.72, y - 0.7, y + 0.7, top - 0.04, top, wood, cname, bevel=0.005)
    box('desk_pedestal', x, x + 0.68, y + 0.25, y + 0.68, 0.0, top - 0.04, wood, cname)
    box('desk_leg', x, x + 0.68, y - 0.68, y - 0.64, 0.0, top - 0.04, wood, cname)
    box('desk_modesty', x, x + 0.03, y - 0.64, y + 0.25, 0.25, top - 0.04, wood, cname)
    for i in range(3):
        box('drawer%d' % i, x + 0.68, x + 0.69, y + 0.28, y + 0.65, 0.05 + i * 0.23, 0.25 + i * 0.23, mat('drawerfront', (0.33, 0.19, 0.09), rough=0.4), cname)
        box('handle%d' % i, x + 0.69, x + 0.71, y + 0.4, y + 0.53, 0.14 + i * 0.23, 0.16 + i * 0.23, mat('brass', (0.6, 0.45, 0.2)), cname)
    plastic = mat('black_plastic', (0.025, 0.025, 0.028), rough=0.35)
    beige = mat('beige_plastic', (0.62, 0.6, 0.53), rough=0.45)
    # 2009 monitor: 19" 4:3 LCD with thick bezel on a stand. Screen faces +X.
    sx = x + 0.18
    box('mon_stand_base', sx - 0.1, sx + 0.1, y - 0.12, y + 0.12, top, top + 0.02, plastic, cname, bevel=0.005)
    box('mon_stand_neck', sx - 0.03, sx + 0.0, y - 0.04, y + 0.04, top + 0.02, top + 0.2, plastic, cname)
    sw, shh = 0.40, 0.31  # visible screen
    zc = top + 0.38
    box('mon_bezel', sx, sx + 0.05, y - sw / 2 - 0.03, y + sw / 2 + 0.03, zc - shh / 2 - 0.035, zc + shh / 2 + 0.03, plastic, cname, bevel=0.006)
    box('mon_back', sx - 0.07, sx, y - 0.15, y + 0.15, zc - 0.12, zc + 0.1, plastic, cname, bevel=0.01)
    box('mon_logo', sx + 0.051, sx + 0.052, y - 0.02, y + 0.02, zc - shh / 2 - 0.025, zc - shh / 2 - 0.015, mat('silver', (0.6, 0.6, 0.6), metal=1, rough=0.3), cname)
    # power led
    box('mon_led', sx + 0.051, sx + 0.053, y + sw / 2 - 0.01, y + sw / 2, zc - shh / 2 - 0.025, zc - shh / 2 - 0.015, mat('led', (0, 0.2, 1), emit=(0.2, 0.5, 1), es=8), cname)
    # screen plane (UV mapped, faces +X)
    bpy.ops.mesh.primitive_plane_add(size=1)
    s = bpy.context.object
    s.name = 'screen'
    s.scale = (shh, sw, 1)
    s.rotation_euler = (0, math.radians(90), 0)
    s.location = (sx + 0.0505, y, zc)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    put(s, cname)
    # fix UVs so image is upright looking from +X
    me = s.data
    for loop in me.loops:
        co = me.vertices[loop.vertex_index].co
        me.uv_layers.active.data[loop.index].uv = (0.5 + co.y / sw, 0.5 + co.z / shh)
    # tower (beige) under the desk at the open side? put it on the floor beside the pedestal
    box('tower', x + 0.12, x + 0.6, y + 0.72, y + 0.92, 0.0, 0.45, beige, cname, bevel=0.01)
    box('tower_drive', x + 0.6, x + 0.601, y + 0.75, y + 0.89, 0.36, 0.4, mat('dk', (0.2, 0.2, 0.2)), cname)
    box('tower_led', x + 0.6, x + 0.602, y + 0.8, y + 0.82, 0.3, 0.31, mat('led_g', (0, 1, 0.2), emit=(0.2, 1, 0.3), es=6), cname)
    # speakers
    for sy in (y - 0.42, y + 0.42):
        box('speaker', x + 0.06, x + 0.18, sy - 0.05, sy + 0.05, top, top + 0.2, plastic, cname, bevel=0.005)
    # keyboard (beige-black, 2009) with key grid
    kx = x + 0.58
    kb = box('keyboard', kx - 0.08, kx + 0.08, y - 0.22, y + 0.22, top, top + 0.025, plastic, cname, bevel=0.004)
    kb.rotation_euler = (0, math.radians(-4), 0)
    keym = mat('keycap', (0.07, 0.07, 0.08), rough=0.45)
    bpy.ops.mesh.primitive_cube_add(size=1)
    k = bpy.context.object
    k.name = 'keys'
    k.scale = (0.016, 0.016, 0.01)
    k.location = (kx - 0.06, y - 0.205, top + 0.03)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    a1 = k.modifiers.new('a1', 'ARRAY')
    a1.count = 22
    a1.relative_offset_displace = (0, 1.18, 0)
    a2 = k.modifiers.new('a2', 'ARRAY')
    a2.count = 6
    a2.relative_offset_displace = (1.18, 0, 0)
    k.data.materials.append(keym)
    put(k, cname)
    # mouse + pad (right side of user: user faces -X, so his right is -Y... user's right = +Y? facing -X, right hand is at +Y)
    my = y + 0.36
    mx = x + 0.58
    box('mousepad', mx - 0.11, mx + 0.11, my - 0.12, my + 0.12, top, top + 0.003, mat('pad', (0.05, 0.1, 0.25), rough=0.9), cname)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(mx, my, top + 0.003))
    mo = bpy.context.object
    mo.name = 'mouse'
    mo.scale = (0.058, 0.032, 0.022)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bm = bmesh.new()
    bm.from_mesh(mo.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 0], context='VERTS')
    bm.to_mesh(mo.data)
    bm.free()
    mo.data.materials.append(mat('mouse_mat', (0.05, 0.05, 0.055), rough=0.3))
    bpy.ops.object.shade_smooth()
    put(mo, cname)
    wh = cyl('mouse_wheel', mx - 0.02, my, top + 0.017, top + 0.025, 0.0075, mat('wheel', (0.25, 0.25, 0.25), rough=0.6), cname, rot=(0, 0, 0))
    wh.rotation_euler = (math.radians(90), 0, 0)
    wh.location = (mx - 0.022, my, top + 0.023)
    # desk lamp + mug
    cyl('mug', x + 0.2, y - 0.55, top, top + 0.1, 0.04, mat('mug', (0.8, 0.2, 0.1), rough=0.3), cname)
    # office chair (seat height matched to the sit action in build)
    return s


def office_chair(seat_z, cx, cy, cname='interior'):
    before = set(bpy.data.objects)
    _office_chair(seat_z, cx, cy, cname)
    root = bpy.data.objects.new('chair_root', None)
    bpy.context.scene.collection.objects.link(root)
    put(root, cname)
    root.location = (cx, cy, 0)
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o not in before and o is not root and o.parent is None:
            o.parent = root
            o.matrix_parent_inverse = root.matrix_world.inverted()
    return root


def _office_chair(seat_z, cx, cy, cname='interior'):
    m = mat('chair_fabric', (0.06, 0.06, 0.07), rough=0.8, noise=0.2, nscale=60)
    metal = mat('chair_metal', (0.3, 0.3, 0.32), rough=0.3, metal=1)
    seat = box('chair_seat', cx - 0.24, cx + 0.24, cy - 0.24, cy + 0.24, seat_z - 0.08, seat_z, m, cname, bevel=0.03)
    back = box('chair_back', cx + 0.26, cx + 0.32, cy - 0.22, cy + 0.22, seat_z + 0.12, seat_z + 0.62, m, cname, bevel=0.03)
    box('chair_backbar', cx + 0.24, cx + 0.3, cy - 0.03, cy + 0.03, seat_z - 0.08, seat_z + 0.15, metal, cname)
    cyl('chair_post', cx, cy, 0.1, seat_z - 0.08, 0.025, metal, cname)
    for i in range(5):
        a = i * 2 * math.pi / 5
        ex, ey = cx + math.cos(a) * 0.28, cy + math.sin(a) * 0.28
        b = box('chair_leg%d' % i, -0.14, 0.14, -0.02, 0.02, 0.0, 0.04, metal, cname)
        b.location = ((cx + ex) / 2, (cy + ey) / 2, 0.06)
        b.rotation_euler = (0, 0, a)
        cyl('chair_wheel%d' % i, ex, ey, 0.0, 0.05, 0.025, mat('black_plastic', (0.02, 0.02, 0.02)), cname, rot=(math.radians(90), 0, a))
        bpy.context.object.location.z = 0.025
    return seat


DRESSER = dict(x=1.6, y=6.84, top=0.95)


def furnish_bedroom(cname):
    wood = stripes_mat('wood2', (0.42, 0.26, 0.14), (0.5, 0.32, 0.17), 25, 'X', rough=0.4, bump=0.1)
    # bed against right wall
    box('bed_frame', 3.6, 5.84, 3.6, 6.84, 0.0, 0.42, wood, cname)
    box('mattress', 3.65, 5.8, 3.65, 6.8, 0.42, 0.62, mat('sheet', (0.85, 0.85, 0.9), rough=0.9), cname, bevel=0.05)
    box('blanket', 3.62, 5.83, 3.62, 5.6, 0.6, 0.66, mat('blanket', (0.2, 0.3, 0.55), rough=0.95, noise=0.2, nscale=10), cname, bevel=0.03)
    box('headboard', 3.6, 5.84, 6.78, 6.84, 0.0, 1.3, wood, cname)
    for i, x in enumerate((4.2, 5.2)):
        box('pillow%d' % i, x - 0.35, x + 0.35, 6.2, 6.7, 0.62, 0.78, mat('pillow', (0.95, 0.95, 0.95), rough=0.9), cname, bevel=0.06)
    # nightstand + lamp
    box('nightstand', 2.95, 3.5, 6.35, 6.84, 0.0, 0.6, wood, cname)
    cyl('ns_lamp_base', 3.2, 6.6, 0.6, 0.9, 0.04, mat('brass', (0.6, 0.45, 0.2)), cname)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.18, radius2=0.12, depth=0.22, location=(3.2, 6.6, 0.98))
    sh = bpy.context.object
    sh.name = 'ns_shade'
    sh.data.materials.append(mat('lampshade', (0.95, 0.85, 0.65)))
    put(sh, cname)
    # dresser against back wall with mirror, jewelry box on top
    x, y, top = DRESSER['x'], DRESSER['y'], DRESSER['top']
    box('dresser', x - 0.65, x + 0.65, y - 0.5, y, 0.0, top, wood, cname, bevel=0.01)
    for r in range(3):
        for c in range(2):
            xx = x - 0.6 + c * 0.61
            box('dr_front', xx, xx + 0.58, y - 0.51, y - 0.5, 0.06 + r * 0.29, 0.32 + r * 0.29, mat('drawerfront2', (0.46, 0.29, 0.15), rough=0.4), cname)
            cyl('dr_knob', xx + 0.29, y - 0.53, 0.19 + r * 0.29, 0.19 + r * 0.29 + 0.03, 0.018, mat('brass', (0.6, 0.45, 0.2)), cname, rot=(math.radians(90), 0, 0))
    box('mirror_frame', x - 0.45, x + 0.45, y - 0.05, y - 0.02, top + 0.05, top + 1.0, wood, cname)
    box('mirror', x - 0.4, x + 0.4, y - 0.055, y - 0.05, top + 0.1, top + 0.95, mat('mirror', (0.9, 0.9, 0.9), rough=0.02, metal=1), cname)
    perfume = cyl('perfume', x + 0.42, y - 0.3, top, top + 0.12, 0.03, mat('perfume', (0.8, 0.5, 0.6), rough=0.05, transmission=0.8), cname)
    jewelry_box(x - 0.15, y - 0.27, top, cname)


JBOX = {}


def jewelry_box(cx, cy, z, cname):
    """Wooden jewelry box, lid hinged at the back (+Y) edge, rings + necklace inside."""
    w, d, h = 0.26, 0.17, 0.09
    wood = mat('jbox_wood', (0.3, 0.1, 0.05), rough=0.3, noise=0.2, nscale=30)
    velvet = mat('velvet', (0.45, 0.02, 0.06), rough=1.0)
    gold = mat('gold', (1.0, 0.72, 0.3), rough=0.18, metal=1.0)
    gem = mat('gem', (0.1, 0.4, 1.0), rough=0.0, transmission=0.6, emit=(0.1, 0.3, 1), es=0.4)
    t = 0.012
    parts = [box('jb_bottom', cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, z, z + t, wood, cname),
             box('jb_front', cx - w / 2, cx + w / 2, cy - d / 2, cy - d / 2 + t, z, z + h, wood, cname),
             box('jb_back', cx - w / 2, cx + w / 2, cy + d / 2 - t, cy + d / 2, z, z + h, wood, cname),
             box('jb_l', cx - w / 2, cx - w / 2 + t, cy - d / 2, cy + d / 2, z, z + h, wood, cname),
             box('jb_r', cx + w / 2 - t, cx + w / 2, cy - d / 2, cy + d / 2, z, z + h, wood, cname),
             box('jb_velvet', cx - w / 2 + t, cx + w / 2 - t, cy - d / 2 + t, cy + d / 2 - t, z + t, z + h - 0.035, velvet, cname)]
    # lid pivot at back top edge
    piv = bpy.data.objects.new('jb_lid_pivot', None)
    bpy.context.scene.collection.objects.link(piv)
    put(piv, cname)
    piv.location = (cx, cy + d / 2, z + h)
    lid = box('jb_lid', cx - w / 2 - 0.004, cx + w / 2 + 0.004, cy - d / 2 - 0.004, cy + d / 2 + 0.004, z + h, z + h + 0.022, wood, cname, bevel=0.004)
    lidv = box('jb_lid_velvet', cx - w / 2 + t, cx + w / 2 - t, cy - d / 2 + t, cy + d / 2 - t, z + h - 0.002, z + h, velvet, cname)
    clasp = box('jb_clasp', cx - 0.012, cx + 0.012, cy - d / 2 - 0.006, cy - d / 2 - 0.002, z + h - 0.015, z + h + 0.012, gold, cname)
    for o in (lid, lidv, clasp):
        o.parent = piv
        o.matrix_parent_inverse = Matrix.Translation(-piv.location)
    # loot: 3 rings + a necklace (grouped under an empty so it can ride in the hand)
    loot = bpy.data.objects.new('loot', None)
    bpy.context.scene.collection.objects.link(loot)
    put(loot, cname)
    loot.location = (cx, cy, z + h - 0.035)
    items = []
    for i, (dx, dy) in enumerate(((-0.07, -0.03), (-0.035, 0.03), (0.0, -0.02))):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.011, minor_radius=0.0025, location=(cx + dx, cy + dy, z + h - 0.035 + 0.009))
        r = bpy.context.object
        r.name = 'ring%d' % i
        r.rotation_euler = (math.radians(80), 0, math.radians(30 * i))
        r.data.materials.append(gold)
        put(r, cname)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.005, location=(cx + dx, cy + dy, z + h - 0.035 + 0.022))
        g = bpy.context.object
        g.name = 'gem%d' % i
        g.data.materials.append(gem if i != 1 else mat('ruby', (1, 0.05, 0.1), rough=0, transmission=0.6, emit=(1, 0, 0.1), es=0.3))
        put(g, cname)
        items += [r, g]
    # necklace: a chain loop (curve) with a pendant
    cu = bpy.data.curves.new('necklace', 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('NURBS')
    pts = []
    for k in range(16):
        a = k / 16 * 2 * math.pi
        pts.append((cx + 0.06 + math.cos(a) * 0.035, cy + math.sin(a) * 0.05, z + h - 0.035 + 0.003))
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    sp.use_cyclic_u = True
    cu.bevel_depth = 0.0015
    neck = bpy.data.objects.new('necklace', cu)
    bpy.context.scene.collection.objects.link(neck)
    neck.data.materials.append(gold)
    put(neck, cname)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.008, location=(cx + 0.06, cy - 0.05, z + h - 0.035 + 0.008))
    pend = bpy.context.object
    pend.name = 'pendant'
    pend.data.materials.append(mat('emerald', (0.05, 0.9, 0.3), rough=0, transmission=0.6, emit=(0, 1, 0.3), es=0.3))
    put(pend, cname)
    items += [neck, pend]
    for it in items:
        mw = it.matrix_world.copy()
        it.parent = loot
        it.matrix_parent_inverse = loot.matrix_world.inverted()
    JBOX.update(piv=piv, loot=loot, center=Vector((cx, cy, z)), h=h, w=w, d=d)
    return piv, loot


# =========================================================================== exterior
def exterior():
    cname = 'exterior'
    grass = mat('grass', (0.08, 0.16, 0.05), rough=0.95, noise=0.5, nscale=6, bump=0.3, bscale=200)
    box('ground', -80, 80, -40, 60, -0.12, -0.02, grass, cname)
    asphalt = mat('asphalt', (0.06, 0.06, 0.065), rough=0.85, noise=0.3, nscale=80)
    box('road', -80, 80, -15.5, -9.5, -0.02, 0.0, asphalt, cname)
    for i in range(-8, 9):
        box('lane%d' % i, i * 8 - 1.5, i * 8 + 1.5, -12.56, -12.44, 0.0, 0.003, mat('paint_y', (0.8, 0.6, 0.1), rough=0.6), cname)
    sw = mat('sidewalk', (0.42, 0.42, 0.4), rough=0.9, noise=0.25, nscale=10)
    box('sidewalk', -80, 80, -9.5, -7.9, -0.02, 0.08, sw, cname)
    box('walkway', DOOR['x0'] - 0.1, DOOR['x1'] + 0.1, -7.9, -1.2, -0.02, 0.03, sw, cname)
    box('curb', -80, 80, -9.55, -9.45, -0.02, 0.12, sw, cname)
    # neighbor houses
    cols = [(0.62, 0.55, 0.42), (0.45, 0.5, 0.6), (0.7, 0.68, 0.6), (0.5, 0.42, 0.35), (0.55, 0.6, 0.5)]
    for i, xo in enumerate((-32, -16, 16, 32)):
        house('nb%d' % i, xo, 0.0 + R.uniform(-1, 1), siding=cols[i], roofc=[(0.15, 0.13, 0.12), (0.25, 0.12, 0.1)][i % 2])
    for i, xo in enumerate((-24, -8, 8, 24)):
        house('nbs%d' % i, xo, -25.0, siding=cols[(i + 2) % 5], rot=math.pi)
    # trees + street lamps
    for i in range(-5, 6):
        x = i * 8 + 4
        if abs(x) < 7:
            continue
        tree('tree%d' % i, x, -5.5 + R.uniform(-1, 1), cname)
    tree('tree_yard', 8.5, -4.0, cname)
    for i in range(-4, 5):
        streetlamp('slamp%d' % i, i * 14 + 2, -9.0, cname)
    # bushes under front windows
    bm = mat('bush', (0.05, 0.12, 0.04), rough=0.9, bump=0.6, bscale=30)
    for x in (2.0, 3.0, 4.0, -5.5, -2.6):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.45, location=(x, -0.5, 0.25))
        b = bpy.context.object
        b.name = 'bush'
        b.scale = (1.2, 0.9, 0.8)
        b.data.materials.append(bm)
        bpy.ops.object.shade_smooth()
        put(b, cname)
    # mailbox
    box('mailbox_post', 3.5, 3.58, -7.7, -7.62, 0, 1.0, mat('wood_post', (0.3, 0.2, 0.1)), cname)
    box('mailbox', 3.4, 3.68, -7.9, -7.45, 1.0, 1.2, mat('mailbox_m', (0.1, 0.1, 0.12), metal=0.6), cname, bevel=0.03)
    # parked car (box-ish sedan) down the street
    car(12.0, -14.3, cname)
    # moon
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=6, location=(-60, 120, 70))
    mo = bpy.context.object
    mo.name = 'moon'
    mo.data.materials.append(mat('moon', (0.9, 0.92, 1.0), emit=(0.85, 0.9, 1.0), es=6, noise=0.3, nscale=2))
    put(mo, cname)


def tree(name, x, y, cname):
    trunk = mat('bark', (0.15, 0.1, 0.06), rough=0.95, bump=0.5, bscale=20)
    leaf = mat('leaves', (0.05, 0.13, 0.04), rough=0.9, noise=0.4, nscale=4, bump=0.8, bscale=12)
    h = R.uniform(4.5, 6.5)
    cyl(name + '_trunk', x, y, 0, h * 0.5, 0.18, trunk, cname)
    for k in range(3):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=R.uniform(1.4, 1.9),
                                              location=(x + R.uniform(-0.6, 0.6), y + R.uniform(-0.6, 0.6), h * 0.55 + k * 0.8))
        b = bpy.context.object
        b.name = name + '_leaf'
        b.data.materials.append(leaf)
        d = b.modifiers.new('d', 'DISPLACE')
        tx = bpy.data.textures.new('tx', 'CLOUDS')
        tx.noise_scale = 0.6
        d.texture = tx
        d.strength = 0.5
        bpy.ops.object.shade_smooth()
        put(b, cname)


LAMPS = []


def streetlamp(name, x, y, cname):
    m = mat('lamp_metal', (0.08, 0.08, 0.09), rough=0.4, metal=0.8)
    cyl(name + '_pole', x, y, 0, 4.5, 0.07, m, cname)
    box(name + '_arm', x - 0.05, x + 0.05, y, y + 0.9, 4.4, 4.5, m, cname)
    box(name + '_head', x - 0.18, x + 0.18, y + 0.7, y + 1.1, 4.3, 4.42, m, cname)
    box(name + '_bulb', x - 0.14, x + 0.14, y + 0.74, y + 1.06, 4.28, 4.3, mat('sodium', (1, 0.7, 0.3), emit=(1, 0.65, 0.3), es=20), cname)
    LAMPS.append((x, y + 0.9, 4.25))


def car(x, y, cname):
    body = mat('carpaint', (0.35, 0.02, 0.03), rough=0.2, metal=0.6)
    box('car_body', x - 2.2, x + 2.2, y - 0.85, y + 0.85, 0.3, 0.95, body, cname, bevel=0.12)
    box('car_cabin', x - 1.2, x + 0.9, y - 0.75, y + 0.75, 0.95, 1.45, mat('cabin_glass', (0.03, 0.04, 0.05), rough=0.05, metal=0.3), cname, bevel=0.12)
    for dx in (-1.4, 1.4):
        for dy in (-0.8, 0.8):
            cyl('car_wheel', x + dx, y + dy, 0.0, 0.2, 0.33, mat('tire', (0.02, 0.02, 0.02), rough=0.8), cname, rot=(math.radians(90), 0, 0))
            bpy.context.object.location = (x + dx, y + dy, 0.33)


# =========================================================================== Parker's apartment (daytime)
APT = dict(ox=60.0, oy=0.0)


def apartment():
    cname = 'apartment'
    ox, oy = APT['ox'], APT['oy']
    floor = stripes_mat('apt_floor', (0.5, 0.38, 0.25), (0.58, 0.45, 0.3), 5, 'X', rough=0.5, bump=0.2)
    box('apt_floor', ox - 3, ox + 3, oy - 2.5, oy + 2.5, -0.05, 0.0, floor, cname)
    wm = mat('apt_wall', (0.7, 0.68, 0.55), rough=0.9, noise=0.1, nscale=4)
    # front wall at y=-2.5 with an open door (door at x ox+1.0..ox+2.0)
    wall('apt_front', 'x', oy - 2.65, ox - 3, ox + 3, 0, 2.6, 0.15, wm, [(ox + 0.6, ox + 1.6, 0, 2.15), (ox - 2.3, ox - 1.0, 0.95, 2.0)], cname)
    box('apt_back', ox - 3, ox + 3, oy + 2.5, oy + 2.65, 0, 2.6, wm, cname)
    box('apt_left', ox - 3.15, ox - 3, oy - 2.65, oy + 2.65, 0, 2.6, wm, cname)
    box('apt_right', ox + 3, ox + 3.15, oy - 2.65, oy + 2.65, 0, 2.6, wm, cname)
    box('apt_ceiling', ox - 3.15, ox + 3.15, oy - 2.65, oy + 2.65, 2.6, 2.7, mat('ceiling', (0.85, 0.84, 0.8)), cname)
    # open door (swung inward against the wall)
    dm = mat('apt_door', (0.55, 0.42, 0.28), rough=0.5)
    d = box('apt_door', ox + 0.6, ox + 0.65, oy - 2.5, oy - 1.55, 0, 2.12, dm, cname)
    trm = mat('trim_white', (0.92, 0.92, 0.9))
    frame('apt_doorframe', 'x', oy - 2.5, ox + 0.6, ox + 1.6, 0.0, 2.15, trm, cname, w=0.07, depth=0.0)
    frame('apt_win', 'x', oy - 2.5, ox - 2.3, ox - 1.0, 0.95, 2.0, trm, cname, w=0.07, depth=0.0)
    box('apt_win_glass', ox - 2.3, ox - 1.0, oy - 2.6, oy - 2.58, 0.95, 2.0, mat('glass', (0.8, 0.85, 0.9), rough=0.02, transmission=1.0), cname)
    # outside: porch floor + hallway-ish exterior wall color
    box('apt_porch', ox - 3, ox + 4, oy - 6, oy - 2.65, -0.05, 0.0, mat('concrete', (0.5, 0.5, 0.48)), cname)
    # couch facing the door (+Y back against back wall)
    cm = mat('apt_couch', (0.42, 0.3, 0.16), rough=0.9, noise=0.2, nscale=12, bump=0.2, bscale=80)
    cx, cy = ox - 0.3, oy + 1.6
    box('apt_couch_base', cx - 1.2, cx + 1.2, cy - 0.45, cy + 0.45, 0.08, 0.29, cm, cname, bevel=0.04)
    box('apt_couch_back', cx - 1.2, cx + 1.2, cy + 0.2, cy + 0.55, 0.29, 0.86, cm, cname, bevel=0.06)
    box('apt_couch_armL', cx - 1.35, cx - 1.1, cy - 0.45, cy + 0.55, 0.08, 0.58, cm, cname, bevel=0.05)
    box('apt_couch_armR', cx + 1.1, cx + 1.35, cy - 0.45, cy + 0.55, 0.08, 0.58, cm, cname, bevel=0.05)
    for i, x in enumerate((cx - 0.55, cx + 0.55)):
        box('apt_cushion%d' % i, x - 0.53, x + 0.53, cy - 0.45, cy + 0.22, 0.29, 0.385, cm, cname, bevel=0.05)
    # coffee table with pizza box + soda can, TV on the left
    wood = stripes_mat('wood', (0.25, 0.13, 0.06), (0.35, 0.19, 0.09), 25, 'X')
    box('apt_table', cx - 0.6, cx + 0.6, cy - 1.35, cy - 0.85, 0.38, 0.43, wood, cname)
    for (x, y) in ((cx - 0.55, cy - 1.3), (cx + 0.55, cy - 1.3), (cx - 0.55, cy - 0.9), (cx + 0.55, cy - 0.9)):
        box('apt_tleg', x - 0.025, x + 0.025, y - 0.025, y + 0.025, 0, 0.38, wood, cname)
    box('pizza_box', cx - 0.45, cx - 0.05, cy - 1.3, cy - 0.9, 0.43, 0.48, mat('cardboard', (0.6, 0.45, 0.28), rough=0.9), cname)
    cyl('soda', cx + 0.25, cy - 1.1, 0.43, 0.55, 0.033, mat('soda_red', (0.7, 0.03, 0.03), rough=0.3, metal=0.7), cname)
    # the loot: open sack with gold spilling on the table
    box('apt_rug', cx - 1.4, cx + 1.4, cy - 1.9, cy - 0.5, 0.0, 0.01, mat('apt_rug', (0.2, 0.3, 0.25), rough=1, noise=0.4, nscale=30), cname)
    box('tv_stand', ox - 2.95, ox - 2.55, oy - 0.8, oy + 0.8, 0, 0.5, wood, cname)
    box('tv', ox - 2.85, ox - 2.8, oy - 0.6, oy + 0.6, 0.55, 1.25, mat('black_plastic', (0.025, 0.025, 0.028)), cname)
    box('poster', ox + 2.98, ox + 3.0, oy - 0.4, oy + 0.6, 1.1, 1.9, mat('poster', (0.2, 0.25, 0.6), noise=0.6, nscale=3), cname)
