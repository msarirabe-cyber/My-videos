"""Hot OIL in the fryer pot: calm shimmer -> violent boil + foam -> overflow down the pot
side -> drips onto the burner. Plus STEAM (Mantaflow smoke sim) at the contact moment.

    import props as P, oil as O
    pot = P.fryer_pot(); pot.location = (0, 0, 0.305)          # on the burner stand
    fx  = O.oil_boil(pot, start_frame=259, overflow_frame=285, contact_frame=303)
    st  = O.steam(fx['steam_pos'], start_frame=259, end_frame=330)   # bakes a smoke sim
    fx['contact_frame'], fx['contact_pos']   # -> hand to the fireball

Everything except the steam is procedural Geometry Nodes on meshes parented to the pot:
no bake, deterministic, renders the same on every machine. Times are scene frames (30 fps).
"""
import bpy, bmesh, math, os
from mathutils import Vector
import common as C
from gn import GN, add_modifier, key_input, set_inputs


# ================================================================= materials
def mat_oil():
    if 'FryOil' in bpy.data.materials:
        return bpy.data.materials['FryOil']
    m, n, bs = C.new_mat('FryOil')
    bs.inputs['Base Color'].default_value = (1.0, 0.72, 0.3, 1)
    bs.inputs['Transmission Weight'].default_value = 1.0
    bs.inputs['IOR'].default_value = 1.47
    bs.inputs['Roughness'].default_value = 0.015
    # clear golden oil: strong amber absorption + a touch of golden scattering (reads golden
    # even in a dark steel pot)
    va = n.new('ShaderNodeVolumePrincipled', inputs={'Density': 2.5, 'Anisotropy': 0.2})
    va.inputs['Color'].default_value = (1.0, 0.6, 0.14, 1)
    va.inputs['Absorption Color'].default_value = (0.92, 0.55, 0.1, 1)
    n.link(va.outputs[0], m.node_tree.nodes['Material Output'].inputs['Volume'])
    C.shadow_pass(m)
    return m


def mat_oil_film():
    """Thin oil (bubbles, running sheet): glossy amber, partly see-through, no volume."""
    if 'FryOilFilm' in bpy.data.materials:
        return bpy.data.materials['FryOilFilm']
    m, n, bs = C.new_mat('FryOilFilm')
    bs.inputs['Base Color'].default_value = (1.0, 0.55, 0.12, 1)
    bs.inputs['Transmission Weight'].default_value = 0.85
    bs.inputs['IOR'].default_value = 1.47
    bs.inputs['Roughness'].default_value = 0.03
    bs.inputs['Coat Weight'].default_value = 0.3
    C.shadow_pass(m, (1.0, 0.8, 0.45))
    return m


def mat_foam():
    if 'OilFoam' in bpy.data.materials:
        return bpy.data.materials['OilFoam']
    m, n, bs = C.new_mat('OilFoam')
    tc = n.new('ShaderNodeTexCoord')
    no = n.new('ShaderNodeTexNoise', inputs={'Scale': 40.0, 'Detail': 6.0})
    n.link(tc.outputs['Object'], no.inputs['Vector'])
    ramp = n.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].position = 0.35; e[0].color = (0.95, 0.55, 0.16, 1)
    e[1].position = 0.7; e[1].color = (1.0, 0.76, 0.36, 1)
    n.link(no.outputs['Fac'], ramp.inputs['Fac']); n.link(ramp.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Subsurface Weight'].default_value = 0.6
    bs.inputs['Subsurface Radius'].default_value = (1.0, 0.8, 0.5)
    bs.inputs['Subsurface Scale'].default_value = 0.004
    bs.inputs['Roughness'].default_value = 0.12
    bs.inputs['Coat Weight'].default_value = 0.6
    bs.inputs['Coat Roughness'].default_value = 0.05
    bs.inputs['IOR'].default_value = 1.47
    vor = n.new('ShaderNodeTexVoronoi', inputs={'Scale': 700.0})
    n.link(tc.outputs['Object'], vor.inputs['Vector'])
    bp = n.new('ShaderNodeBump', inputs={'Strength': 0.5, 'Distance': 0.001})
    n.link(vor.outputs['Distance'], bp.inputs['Height']); n.link(bp.outputs['Normal'], bs.inputs['Normal'])
    return m


def mat_foam_bubble():
    """Oil froth bubble: thin glossy amber film (mostly see-through, a little milky)."""
    if 'OilFoamBubble' in bpy.data.materials:
        return bpy.data.materials['OilFoamBubble']
    m, n, bs = C.new_mat('OilFoamBubble')
    bs.inputs['Base Color'].default_value = (1.0, 0.8, 0.45, 1)
    bs.inputs['Transmission Weight'].default_value = 0.9
    bs.inputs['IOR'].default_value = 1.2
    bs.inputs['Roughness'].default_value = 0.02
    bs.inputs['Subsurface Weight'].default_value = 0.0
    lw = n.new('ShaderNodeLayerWeight', inputs={'Blend': 0.35})
    # thin films look milky at grazing angles, clear face-on
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (1.0, 0.62, 0.2, 1); ramp.color_ramp.elements[1].color = (1.0, 0.84, 0.5, 1)
    n.link(lw.outputs['Facing'], ramp.inputs['Fac']); n.link(ramp.outputs['Color'], bs.inputs['Base Color'])
    n.link(n.math('MULTIPLY_ADD', lw.outputs['Facing'], -0.45, 0.6), bs.inputs['Transmission Weight'])
    bs.inputs['Subsurface Weight'].default_value = 0.25
    bs.inputs['Subsurface Scale'].default_value = 0.002
    bs.inputs['Coat Weight'].default_value = 0.8
    bs.inputs['Coat Roughness'].default_value = 0.02
    return m


def mat_steam():
    if 'Steam' in bpy.data.materials:
        return bpy.data.materials['Steam']
    m = bpy.data.materials.new('Steam'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); n = C.NT(nt)
    attr = n.new('ShaderNodeAttribute', attribute_name='density')
    tc = n.new('ShaderNodeTexCoord')
    no = n.new('ShaderNodeTexNoise', inputs={'Scale': 7.0, 'Detail': 8.0, 'Roughness': 0.65,
                                              'Distortion': 0.6}, noise_dimensions='4D')
    n.link(tc.outputs['Object'], no.inputs['Vector'])
    C.frame_driver(no.inputs['W'], 'default_value', 'frame/40')
    br = n.new('ShaderNodeMapRange', inputs={1: 0.42, 2: 0.78, 3: 0.0, 4: 1.0})
    n.link(no.outputs['Fac'], br.inputs[0])
    d = n.math('MULTIPLY', attr.outputs['Fac'], br.outputs[0])
    pv = n.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (0.93, 0.94, 0.96, 1)
    pv.inputs['Anisotropy'].default_value = 0.4
    n.link(n.math('MULTIPLY', d, 6.0), pv.inputs['Density'])
    out = n.new('ShaderNodeOutputMaterial'); n.link(pv.outputs[0], out.inputs['Volume'])
    return m


# ================================================================= meshes (built in python)
def _oil_body_mesh(name, r, z_bot, n_rings=70, n_seg=256):
    """Closed oil volume: fine polar top disk (attribute top=1) + side + bottom."""
    bm = bmesh.new()
    top = bm.verts.layers.float.new('top')
    rings = []
    zt = z_bot + 0.1           # built above the bottom so normals face out; GN sets the real level
    c = bm.verts.new((0, 0, zt)); c[top] = 1.0
    for i in range(1, n_rings + 1):
        rr = r * (i / n_rings) ** 0.85
        ring = []
        for j in range(n_seg):
            a = j / n_seg * math.tau
            v = bm.verts.new((rr * math.cos(a), rr * math.sin(a), zt)); v[top] = 1.0; ring.append(v)
        rings.append(ring)
    for j in range(n_seg):
        bm.faces.new((c, rings[0][j], rings[0][(j + 1) % n_seg]))
    for i in range(n_rings - 1):
        for j in range(n_seg):
            a, b = rings[i][j], rings[i][(j + 1) % n_seg]
            bm.faces.new((a, rings[i + 1][j], rings[i + 1][(j + 1) % n_seg], b))
    # side wall down to the bottom + bottom cap
    low = []
    for j in range(n_seg):
        a = j / n_seg * math.tau
        v = bm.verts.new((r * math.cos(a), r * math.sin(a), z_bot)); v[top] = 0.0; low.append(v)
    outer = rings[-1]
    for j in range(n_seg):
        bm.faces.new((outer[j], low[j], low[(j + 1) % n_seg], outer[(j + 1) % n_seg]))
    bm.faces.new(list(reversed(low)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    C.smooth(ob, None)
    return ob


def _sheet_profile(R, H):
    """(r, z, nr, nz) points of the outside path oil follows: over the rim bead, down the
    wall, round the bottom corner. Returns list and arc-lengths."""
    pts = []
    bead_c = (R + 0.0005, H - 0.0035); br = 0.0036 + 0.0004
    pts.append((R - 0.006, H + 0.0006, 0.0, 1.0))
    for i in range(0, 13):                      # over the bead: angle 120deg -> -60deg
        a = math.radians(110 - i * 15)
        pts.append((bead_c[0] + br * math.cos(a), bead_c[1] + br * math.sin(a), math.cos(a), math.sin(a)))
    zs = [H - 0.0075 - k * (H - 0.02) / 110 for k in range(111)]
    for z in zs:
        pts.append((R + 0.0004, z, 1.0, 0.0))
    for i in range(1, 9):                       # bottom corner (r 12 mm)
        a = -i / 8 * math.pi / 2
        pts.append((R - 0.012 + (0.012 + 0.0004) * math.cos(a), 0.012 + (0.012 + 0.0004) * math.sin(a),
                    math.cos(a), math.sin(a)))
    s = [0.0]
    for i in range(1, len(pts)):
        s.append(s[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    return pts, s


def _sheet_mesh(name, R, H, n_seg=320):
    pts, s = _sheet_profile(R, H)
    bm = bmesh.new()
    a_s = bm.verts.layers.float.new('s')
    a_ang = bm.verts.layers.float.new('ang')
    a_nx = bm.verts.layers.float.new('pnx'); a_ny = bm.verts.layers.float.new('pny')
    a_nz = bm.verts.layers.float.new('pnz')
    grid = []
    for j in range(n_seg):
        a = j / n_seg * math.tau; ca, sa = math.cos(a), math.sin(a)
        col = []
        for (r, z, nr, nz), si in zip(pts, s):
            v = bm.verts.new((r * ca, r * sa, z))
            v[a_s] = si; v[a_ang] = a; v[a_nx] = nr * ca; v[a_ny] = nr * sa; v[a_nz] = nz
            col.append(v)
        grid.append(col)
    for j in range(n_seg):
        c0, c1 = grid[j], grid[(j + 1) % n_seg]
        for i in range(len(pts) - 1):
            bm.faces.new((c0[i], c0[i + 1], c1[i + 1], c1[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    C.smooth(ob, None)
    return ob, s[-1], s


# ================================================================= GN: oil surface + bubbles + foam
def _height(g, p, t, boil, inner_r):
    """Oil surface displacement (m) at position p (pot-local), time t."""
    x, y, _ = g.sep(p)
    p = g.comb(x, y, 0.0)                     # the field only depends on x, y (and time)
    r = g.vmath('LENGTH', p)
    edge = g.maprange(r, inner_r, g.math('SUBTRACT', inner_r, 0.012), 0.25, 1.0, interp='SMOOTHSTEP')
    calm = g.math('MULTIPLY', g.math('SUBTRACT', g.noise(p, 30.0, w=g.math('MULTIPLY', t, 0.5), detail=3.0), 0.5),
                  0.0012)
    surge = g.math('SUBTRACT', g.noise(p, 7.0, w=g.math('MULTIPLY', t, 2.2), detail=2.0), 0.5)
    vor = g.n('ShaderNodeTexVoronoi', voronoi_dimensions='4D', inputs={'Vector': p, 'Scale': 22.0,
                                                                       'W': g.math('MULTIPLY', t, 3.5)})
    dome = g.maprange(vor.outputs['Distance'], 0.0, 0.55, 1.0, 0.0, interp='SMOOTHSTEP')
    dome = g.math('MULTIPLY', dome, dome)
    b = g.math('MULTIPLY_ADD', surge, 0.026, g.math('MULTIPLY', dome, 0.013))
    b = g.math('MULTIPLY', b, boil)
    return g.math('MULTIPLY', g.math('ADD', calm, b), edge)


def _cycle_rand(g, idx, t, rate_lo, rate_hi, seed):
    """Per-point life cycle: returns (phase 0..1, id that changes every cycle)."""
    rate = g.rand(rate_lo, rate_hi, seed, ident=idx)
    ph0 = g.rand(0.0, 1.0, seed + 1, ident=idx)
    cyc = g.math('MULTIPLY_ADD', t, rate, ph0)
    phase = g.math('FRACT', cyc)
    k = g.math('FLOOR', cyc)
    cid = g.math('MULTIPLY_ADD', k, 7919.0, idx)
    return phase, cid


def _disk_points(g, count, rmax, cid, seed):
    rr = g.math('MULTIPLY', g.math('SQRT', g.rand(0.0, 1.0, seed, ident=cid)), rmax)
    aa = g.rand(0.0, math.tau, seed + 1, ident=cid)
    return g.comb(g.math('MULTIPLY', rr, g.math('COSINE', aa)), g.math('MULTIPLY', rr, g.math('SINE', aa)), 0.0)


def oil_tree():
    g = GN('OilBoil')
    g.socket('Geometry', 'NodeSocketGeometry')
    g.socket('Level', default=0.24)
    g.socket('Boil', default=0.0, minv=0.0)
    g.socket('Foam', default=0.0)               # foam thickness (m) above the oil
    g.socket('Spill', default=0.0)              # 0..1 foam mushrooming over the rim
    g.socket('InnerR', default=0.17)
    g.socket('RimZ', default=0.39)
    g.socket('Geometry', 'NodeSocketGeometry', io='OUTPUT')
    t = g.time()
    boil, inner_r, level = g.i('Boil'), g.i('InnerR'), g.i('Level')
    # ---- oil body
    p = g.pos()
    topw = g.n('GeometryNodeInputNamedAttribute', data_type='FLOAT', inputs={'Name': 'top'}).outputs['Attribute']
    h = _height(g, p, t, boil, inner_r)
    px, py, pz = g.sep(p)
    z = g.n('ShaderNodeMix', data_type='FLOAT', inputs={0: topw, 2: pz, 3: g.math('ADD', level, h)}).outputs[0]
    body = g.n('GeometryNodeSetPosition', inputs={'Geometry': g.i('Geometry'),
                                                  'Position': g.comb(px, py, z)})
    body = g.n('GeometryNodeSetMaterial', inputs={'Geometry': body.outputs[0], 'Material': mat_oil()})
    # ---- boiling bubbles (vapour domes bursting through the surface)
    nb = g.n('FunctionNodeFloatToInt', inputs={0: g.math('MULTIPLY', g.math('MINIMUM', boil, 1.0), 1400.0)}).outputs[0]
    pts = g.n('GeometryNodePoints', inputs={'Count': nb})
    idx = g.n('GeometryNodeInputIndex').outputs[0]
    phase, cid = _cycle_rand(g, idx, t, 3.0, 7.0, 21)
    rmax = g.math('MULTIPLY', g.math('POWER', g.rand(0.0, 1.0, 41, ident=cid), 2.5), 0.017)
    rmax = g.math('ADD', rmax, 0.0025)
    life = g.math('POWER', g.math('SINE', g.math('MULTIPLY', g.math('POWER', phase, 0.7), math.pi)), 0.6)
    rad = g.math('MULTIPLY', rmax, life)
    bp = _disk_points(g, nb, g.math('SUBTRACT', inner_r, g.math('MULTIPLY_ADD', rmax, 1.15, 0.002)), cid, 31)
    bz = g.math('ADD', level, _height(g, bp, t, boil, inner_r))
    bpos = g.comb(g.sep(bp)[0], g.sep(bp)[1], g.math('SUBTRACT', bz, g.math('MULTIPLY', rad, 0.45)))
    sp = g.n('GeometryNodeSetPosition', inputs={'Geometry': pts.outputs[0], 'Position': bpos})
    sph = g.n('GeometryNodeMeshUVSphere', inputs={'Segments': 20, 'Rings': 10, 'Radius': 1.0})
    sphs = g.n('GeometryNodeSetShadeSmooth', inputs={'Geometry': sph.outputs['Mesh']})
    bub = g.n('GeometryNodeInstanceOnPoints', inputs={'Points': sp.outputs[0], 'Instance': sphs.outputs[0],
                                                      'Scale': g.comb(rad, rad, g.math('MULTIPLY', rad, 0.85))})
    bub = g.n('GeometryNodeSetMaterial', inputs={'Geometry': bub.outputs[0], 'Material': mat_oil_film()})
    # ---- foam: creamy body surface + thousands of small bubbles churning on top
    foam = g.i('Foam')
    has_foam = g.math('GREATER_THAN', foam, 0.002)
    sepg = g.n('GeometryNodeSeparateGeometry', domain='POINT',
               inputs={'Geometry': g.i('Geometry'), 'Selection': g.math('GREATER_THAN', topw, 0.5)})
    p2 = g.pos()
    thick_n = g.noise(p2, 9.0, w=g.math('MULTIPLY', t, 0.9), detail=3.0)
    thick = g.math('MULTIPLY', foam, g.math('MULTIPLY_ADD', thick_n, 0.9, 0.45))
    fz = g.math('ADD', g.math('ADD', level, _height(g, p2, t, boil, inner_r)), g.math('MULTIPLY', thick, 0.85))
    # over the rim: once the foam top passes the rim it mushrooms out and drapes over the bead
    x2, y2, _ = g.sep(p2)
    r2 = g.vmath('LENGTH', g.comb(x2, y2, 0))
    spill = g.i('Spill')
    grow = g.math('MULTIPLY_ADD', spill, 0.075, 1.0)
    edge_w = g.maprange(r2, g.math('SUBTRACT', inner_r, 0.03), inner_r, 0.0, 1.0, interp='SMOOTHSTEP')
    drape = g.math('MULTIPLY', g.math('MULTIPLY', edge_w, spill), 0.03)
    cap = g.math('ADD', g.i('RimZ'), g.math('MULTIPLY_ADD', spill, 0.035, 0.004))
    fz = g.math('SUBTRACT', g.math('MINIMUM', fz, g.math('ADD', cap, g.math('MULTIPLY', thick_n, 0.02))), drape)
    fpos = g.comb(g.math('MULTIPLY', x2, grow), g.math('MULTIPLY', y2, grow), fz)
    fb = g.n('GeometryNodeSetPosition', inputs={'Geometry': sepg.outputs['Selection'], 'Position': fpos})
    fb = g.n('GeometryNodeSetMaterial', inputs={'Geometry': fb.outputs[0], 'Material': mat_foam()})
    fbs = g.n('GeometryNodeSwitch', input_type='GEOMETRY', inputs={'Switch': has_foam, 'True': fb.outputs[0]})
    # foam bubbles
    nf = g.n('FunctionNodeFloatToInt', inputs={0: g.math('MULTIPLY', g.math('MINIMUM', g.math('DIVIDE', foam, 0.05), 1.0),
                                                         22000.0)}).outputs[0]
    fpts = g.n('GeometryNodePoints', inputs={'Count': nf})
    fidx = g.n('GeometryNodeInputIndex').outputs[0]
    fph, fcid = _cycle_rand(g, fidx, t, 1.5, 3.0, 51)
    frmax = g.math('MULTIPLY_ADD', g.math('POWER', g.rand(0.0, 1.0, 81, ident=fcid), 2.2), 0.011, 0.0015)
    q = _disk_points(g, nf, g.math('SUBTRACT', inner_r, g.math('MULTIPLY_ADD', frmax, 1.1, 0.001)), fcid, 61)
    qx, qy, _ = g.sep(q)
    qr = g.vmath('LENGTH', q)
    qn = g.noise(q, 9.0, w=g.math('MULTIPLY', t, 0.9), detail=3.0)
    qth = g.math('MULTIPLY', foam, g.math('MULTIPLY_ADD', qn, 0.9, 0.45))
    qz = g.math('ADD', level, _height(g, q, t, boil, inner_r))
    qz = g.math('ADD', qz, g.math('MULTIPLY', qth, g.math('POWER', g.rand(0.0, 1.0, 71, ident=fcid), 0.35)))
    qedge = g.maprange(qr, g.math('SUBTRACT', inner_r, 0.03), inner_r, 0.0, 1.0, interp='SMOOTHSTEP')
    qcap = g.math('ADD', cap, g.math('MULTIPLY', qn, 0.02))
    qz = g.math('SUBTRACT', g.math('MINIMUM', qz, qcap), g.math('MULTIPLY', g.math('MULTIPLY', qedge, spill), 0.03))
    qpos = g.comb(g.math('MULTIPLY', qx, grow), g.math('MULTIPLY', qy, grow), qz)
    frad = g.math('MULTIPLY', frmax, g.math('POWER', g.math('SINE', g.math('MULTIPLY', fph, math.pi)), 0.35))
    fsp = g.n('GeometryNodeSetPosition', inputs={'Geometry': fpts.outputs[0], 'Position': qpos})
    ico = g.n('GeometryNodeMeshIcoSphere', inputs={'Radius': 1.0, 'Subdivisions': 2})
    icos = g.n('GeometryNodeSetShadeSmooth', inputs={'Geometry': ico.outputs['Mesh']})
    fbub = g.n('GeometryNodeInstanceOnPoints', inputs={'Points': fsp.outputs[0], 'Instance': icos.outputs[0],
                                                       'Scale': frad})
    fbub = g.n('GeometryNodeSetMaterial', inputs={'Geometry': fbub.outputs[0], 'Material': mat_foam_bubble()})
    # ---- hot oil spatter: droplets thrown up by bursting bubbles (ballistic arcs)
    nd = g.n('FunctionNodeFloatToInt', inputs={0: g.math('MULTIPLY', g.math('MAXIMUM', g.math('SUBTRACT', boil, 0.2), 0.0),
                                                         120.0)}).outputs[0]
    dpts = g.n('GeometryNodePoints', inputs={'Count': nd})
    didx = g.n('GeometryNodeInputIndex').outputs[0]
    dph, dcid = _cycle_rand(g, didx, t, 1.6, 2.6, 91)
    dp0 = _disk_points(g, nd, g.math('SUBTRACT', inner_r, 0.02), dcid, 95)
    vup = g.rand(0.5, 1.4, 97, ident=dcid)
    vxy = g.rand((-0.35, -0.35, 0), (0.35, 0.35, 0), 99, 'FLOAT_VECTOR', ident=dcid)
    tt = g.math('MULTIPLY', dph, 0.42)                                  # seconds since launch
    z0 = g.math('ADD', g.math('ADD', level, g.math('MAXIMUM', foam, 0.0)), 0.0)
    dz = g.math('SUBTRACT', g.math('MULTIPLY', vup, tt), g.math('MULTIPLY', g.math('MULTIPLY', tt, tt), 4.905))
    dpos = g.vmath('ADD', g.vmath('ADD', dp0, g.vmath('SCALE', vxy, scale=tt)), g.comb(0, 0, g.math('ADD', z0, dz)))
    dalive = g.math('GREATER_THAN', dz, -0.01)
    dsp = g.n('GeometryNodeSetPosition', inputs={'Geometry': dpts.outputs[0], 'Position': dpos})
    dr = g.math('MULTIPLY', g.rand(0.0008, 0.0026, 93, ident=dcid), dalive)
    # stretch along the velocity so a droplet reads as a droplet, not a dot (no motion blur used)
    vel = g.vmath('ADD', vxy, g.comb(0, 0, g.math('SUBTRACT', vup, g.math('MULTIPLY', tt, 9.81))))
    dal = g.n('FunctionNodeAlignEulerToVector', axis='Z', inputs={'Vector': vel})
    dsc = g.comb(dr, dr, g.math('MULTIPLY', dr, 1.8))
    drop = g.n('GeometryNodeInstanceOnPoints', inputs={'Points': dsp.outputs[0], 'Instance': sphs.outputs[0],
                                                       'Rotation': dal.outputs[0], 'Scale': dsc})
    drop = g.n('GeometryNodeSetMaterial', inputs={'Geometry': drop.outputs[0], 'Material': mat_oil_film()})
    j = g.n('GeometryNodeJoinGeometry')
    for s in (body.outputs[0], bub.outputs[0], fbs.outputs[0], fbub.outputs[0], drop.outputs[0]):
        g.link(s, j.inputs[0])
    g.o('Geometry', j.outputs[0])
    return g.tree


# ================================================================= GN: overflow sheet
def overflow_tree():
    g = GN('OilOverflow')
    g.socket('Geometry', 'NodeSocketGeometry')
    g.socket('Front', default=0.0)              # metres of travel along the outside path
    g.socket('SpillAngle', default=-math.pi / 2)
    g.socket('Thick', default=0.0022)
    g.socket('Geometry', 'NodeSocketGeometry', io='OUTPUT')
    t = g.time()

    def attr(nm):
        return g.n('GeometryNodeInputNamedAttribute', data_type='FLOAT', inputs={'Name': nm}).outputs['Attribute']
    s, ang = attr('s'), attr('ang')
    pn = g.comb(attr('pnx'), attr('pny'), attr('pnz'))
    ca, sa = g.math('COSINE', ang), g.math('SINE', ang)
    circ = g.comb(ca, sa, 0.0)
    # which side spills most
    bias = g.math('COSINE', g.math('SUBTRACT', ang, g.i('SpillAngle')))
    bias = g.math('MAXIMUM', bias, -0.3)
    side_n = g.noise(g.vmath('SCALE', circ, scale=1.0), 2.2, detail=1.0)
    reach = g.math('MULTIPLY_ADD', bias, 0.55, g.math('MULTIPLY_ADD', side_n, 0.7, 0.2))
    front = g.math('MULTIPLY', g.i('Front'), g.math('MAXIMUM', reach, 0.0))
    along = g.math('SUBTRACT', front, s)
    head = g.maprange(along, -0.002, 0.02, 0.0, 1.0, interp='SMOOTHSTEP')
    # rivulets: broad sheet near the rim, splitting into streams lower down; they wobble
    stream_n = g.noise(g.vmath('ADD', g.vmath('SCALE', circ, scale=1.0),
                                g.comb(0, 0, g.math('SUBTRACT', g.math('MULTIPLY', s, 0.6),
                                                    g.math('MULTIPLY', t, 0.05)))), 6.0, detail=2.0)
    thr = g.maprange(s, 0.0, 0.3, 0.48, 0.66)
    thr = g.math('SUBTRACT', thr, g.math('MULTIPLY', bias, 0.12))
    mask = g.maprange(stream_n, thr, g.math('ADD', thr, 0.1), 0.0, 1.0, interp='SMOOTHSTEP')
    # drip-heads: oil bunches up at the moving front
    bulge = g.math('EXPONENT', g.math('MULTIPLY', g.math('POWER', g.math('DIVIDE', g.math('SUBTRACT', along, 0.012),
                                                                         0.012), 2.0), -1.0))
    ripple = g.noise(g.vmath('ADD', g.vmath('SCALE', circ, scale=3.0),
                              g.comb(0, 0, g.math('MULTIPLY_ADD', t, -1.2, g.math('MULTIPLY', s, 8.0)))), 4.0,
                     detail=2.0)
    th = g.math('MULTIPLY', g.math('MULTIPLY', head, mask), g.i('Thick'))
    th = g.math('MULTIPLY', th, g.math('ADD', g.math('MULTIPLY_ADD', bulge, 0.9, 0.7), g.math('MULTIPLY', ripple, 0.6)))
    off = g.vmath('SCALE', pn, scale=g.math('SUBTRACT', th, 0.0011))     # th=0 -> hidden inside the steel
    sp = g.n('GeometryNodeSetPosition', inputs={'Geometry': g.i('Geometry'), 'Offset': off})
    # foamy near the top, clear oil lower down: store a 'froth' attribute for the shader
    froth = g.maprange(s, 0.0, 0.02, 0.7, 0.0)
    st = g.n('GeometryNodeStoreNamedAttribute', data_type='FLOAT', domain='POINT',
             inputs={'Geometry': sp.outputs[0], 'Name': 'froth', 'Value': froth})
    # drop faces that are fully hidden (saves render time)
    st2 = g.n('GeometryNodeStoreNamedAttribute', data_type='FLOAT', domain='POINT',
              inputs={'Geometry': st.outputs[0], 'Name': 'th', 'Value': th})
    g.o('Geometry', st2.outputs[0])
    return g.tree


def mat_overflow():
    if 'OilOverflow' in bpy.data.materials:
        return bpy.data.materials['OilOverflow']
    m = bpy.data.materials.new('OilOverflow'); m.use_nodes = True
    nt = m.node_tree; n = C.NT(nt)
    bs = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
    bs.inputs['Base Color'].default_value = (1.0, 0.5, 0.06, 1)
    bs.inputs['Transmission Weight'].default_value = 0.9
    bs.inputs['Specular IOR Level'].default_value = 1.0
    bs.inputs['IOR'].default_value = 1.47
    bs.inputs['Roughness'].default_value = 0.015
    bs.inputs['Coat Weight'].default_value = 1.0
    bs.inputs['Coat Roughness'].default_value = 0.0
    fo = n.new('ShaderNodeBsdfPrincipled')
    fo.inputs['Base Color'].default_value = (1.0, 0.78, 0.4, 1)
    fo.inputs['Coat Weight'].default_value = 0.6
    fo.inputs['Subsurface Weight'].default_value = 0.5
    fo.inputs['Subsurface Scale'].default_value = 0.003
    fo.inputs['Roughness'].default_value = 0.15
    at = n.new('ShaderNodeAttribute', attribute_name='froth')
    mx = n.new('ShaderNodeMixShader')
    n.link(at.outputs['Fac'], mx.inputs[0]); n.link(bs.outputs[0], mx.inputs[1]); n.link(fo.outputs[0], mx.inputs[2])
    n.link(mx.outputs[0], out.inputs['Surface'])
    C.shadow_pass(m, (1.0, 0.8, 0.45))
    return m


# ================================================================= falling streams
def _streams(pot, angles, starts, fall_h, mat):
    R = pot['outer_radius']
    objs = []
    for k, (a, f0) in enumerate(zip(angles, starts)):
        x, y = (R - 0.006) * math.cos(a), (R - 0.006) * math.sin(a)
        cd = bpy.data.curves.new(f'OilStream_{k}', 'CURVE'); cd.dimensions = '3D'
        cd.bevel_depth = 0.0022 - 0.0003 * k; cd.bevel_resolution = 4; cd.use_fill_caps = True
        sp = cd.splines.new('POLY'); sp.points.add(24)
        for i, p in enumerate(sp.points):
            u = i / 24
            wob = 0.0015 * math.sin(u * 9 + k)
            p.co = (x + wob, y - wob, -u * fall_h, 1)
        ob = bpy.data.objects.new(f'OilStream_{k}', cd); bpy.context.scene.collection.objects.link(ob)
        ob.parent = pot; cd.materials.append(mat)
        cd.bevel_factor_mapping_end = 'SPLINE'
        cd.bevel_factor_start = 0.0
        cd.bevel_factor_end = 0.0; cd.keyframe_insert('bevel_factor_end', frame=f0)
        # free fall: d = g t^2 / 2  ->  fall_h reached after sqrt(2h/g) s
        tf = math.sqrt(2 * fall_h / 9.81) * C.FPS
        for i in range(1, 6):
            fr = f0 + tf * i / 5
            cd.bevel_factor_end = (i / 5) ** 2; cd.keyframe_insert('bevel_factor_end', frame=fr)
        for fc in cd.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
        objs.append(ob)
    return objs


# ================================================================= public API
def oil_boil(pot, start_frame, overflow_frame, contact_frame=None, level=0.24, level_rise=0.065,
             end_frame=None, spill_angle=-math.pi / 2, fall_h=0.30, foam_max=0.09):
    """Build the oil FX inside `pot` (from props.fryer_pot, any location, scale 1).

    start_frame    turkey touches the oil -> violent boil starts (bubbles, surge, foam).
    overflow_frame foam reaches the rim and starts to spill over.
    contact_frame  the spilled oil reaches the pot's bottom edge = the burner flames
                   (default overflow_frame + 15). Fireball starts here.
    level          calm oil height in the pot (m, from the pot bottom). level_rise = turkey displacement.
    spill_angle    pot-local angle (rad) of the side that spills most (-pi/2 = pot's -Y side).
    fall_h         drop from the pot bottom to the floor (stand seat height; 0.305 on burner_stand).
    Returns dict: surface, overflow, streams, modifiers, contact_frame, contact_pos (world Vector),
                  steam_pos (world Vector, oil surface centre).
    """
    contact_frame = contact_frame or overflow_frame + 15
    end_frame = end_frame or contact_frame + 90
    R_in, R, H = pot['inner_radius'], pot['outer_radius'], pot['height']
    # ---- oil body
    oil = _oil_body_mesh('Oil', R_in + 0.0002, pot['bottom_inner_z'] + 0.0005)
    oil.parent = pot
    om = add_modifier(oil, oil_tree(), InnerR=R_in, RimZ=H)
    f_in = start_frame
    key_input(om, 'Level', level, start_frame - 1)
    key_input(om, 'Level', level + level_rise * 0.6, start_frame + 8)
    key_input(om, 'Level', level + level_rise, start_frame + 30)
    key_input(om, 'Boil', 0.0, start_frame - 1)
    key_input(om, 'Boil', 1.25, start_frame + 4)       # eruption
    key_input(om, 'Boil', 1.0, start_frame + 20)
    key_input(om, 'Boil', 1.0, end_frame)
    # foam: needs to climb from the risen surface to the rim by overflow_frame
    climb = H - (level + level_rise)
    key_input(om, 'Foam', 0.0, start_frame)
    key_input(om, 'Foam', climb * 0.5, start_frame + max(3, (overflow_frame - start_frame) // 3))
    key_input(om, 'Foam', climb + 0.02, overflow_frame)
    key_input(om, 'Foam', climb + foam_max * 0.5, contact_frame)
    key_input(om, 'Foam', climb + foam_max, end_frame)
    key_input(om, 'Spill', 0.0, overflow_frame - 2)
    key_input(om, 'Spill', 0.6, contact_frame)
    key_input(om, 'Spill', 1.0, end_frame)
    # ---- overflow sheet
    sh, s_total, s_list = _sheet_mesh('OilOverflowSheet', R, H)
    sh.parent = pot
    sh.data.materials.append(mat_overflow())
    shm = add_modifier(sh, overflow_tree(), SpillAngle=spill_angle)
    # front speed so that the spill side (reach ~1.0-1.2) hits the bottom corner at contact_frame
    s_bottom = s_list[-9]
    key_input(shm, 'Front', 0.0, overflow_frame)
    key_input(shm, 'Front', s_total * 1.0, contact_frame)
    key_input(shm, 'Front', s_total * 2.2, end_frame)
    for fc in sh.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    sh.hide_render = False
    # ---- streams falling from the bottom edge to the floor
    film = mat_oil_film()
    angs = [spill_angle, spill_angle + 0.22, spill_angle - 0.35, spill_angle + 0.55]
    starts = [contact_frame, contact_frame + 4, contact_frame + 9, contact_frame + 16]
    streams = _streams(pot, angs, starts, fall_h, film)
    bpy.context.view_layer.update()
    mw = pot.matrix_world
    cpos = mw @ Vector(((R - 0.004) * math.cos(spill_angle), (R - 0.004) * math.sin(spill_angle), 0.0))
    spos = mw @ Vector((0, 0, level + level_rise))
    pot['oil_contact_frame'] = contact_frame
    return {'surface': oil, 'overflow': sh, 'streams': streams, 'mods': {'oil': om, 'overflow': shm},
            'contact_frame': contact_frame, 'contact_pos': cpos, 'steam_pos': spos,
            'start_frame': start_frame, 'overflow_frame': overflow_frame}


def steam_tree():
    """Stateless particle steam: every puff's path is a closed-form function of its age
    (buoyant burst + rise + spread + noise turbulence), turned into a volume each frame.
    Deterministic, no bake, any frame can be rendered on its own."""
    g = GN('Steam')
    g.socket('Geometry', 'NodeSocketGeometry')
    g.socket('Start', default=0.0)             # seconds
    g.socket('Radius', default=0.15)
    g.socket('Strength', default=1.0)
    g.socket('Burst', default=1.0)
    g.socket('Voxel', default=0.008)
    g.socket('Geometry', 'NodeSocketGeometry', io='OUTPUT')
    t = g.math('SUBTRACT', g.time(), g.i('Start'))
    N_B, N_S = 1600, 2400
    pts = g.n('GeometryNodePoints', inputs={'Count': N_B + N_S})
    idx = g.n('GeometryNodeInputIndex').outputs[0]
    is_b = g.math('LESS_THAN', idx, N_B)
    # burst puffs: born in the first 0.35 s, one life each.  sustained: cycling births
    life_b = g.rand(1.0, 1.8, 3, ident=idx)
    tb_b = g.rand(0.0, 0.35, 5, ident=idx)
    age_b = g.math('SUBTRACT', t, tb_b)
    tt = g.math('SUBTRACT', t, 0.25)
    ph, cid = _cycle_rand(g, idx, tt, 0.6, 0.9, 7)       # period ~1.1-1.7 s
    age_s = g.math('DIVIDE', ph, g.rand(0.6, 0.9, 7, ident=idx))
    age_s = g.math('MULTIPLY', age_s, g.math('GREATER_THAN', tt, g.math('MULTIPLY', ph, 0.0)))
    life_s = g.math('DIVIDE', 1.0, g.rand(0.6, 0.9, 7, ident=idx))
    ident = g.n('ShaderNodeMix', data_type='FLOAT', inputs={0: is_b, 2: cid, 3: idx}).outputs[0]
    age = g.n('ShaderNodeMix', data_type='FLOAT', inputs={0: is_b, 2: age_s, 3: age_b}).outputs[0]
    life = g.n('ShaderNodeMix', data_type='FLOAT', inputs={0: is_b, 2: life_s, 3: life_b}).outputs[0]
    # sustained puffs only exist once the burst has started (tt > age)
    alive = g.math('MULTIPLY', g.math('GREATER_THAN', age, 0.0), g.math('LESS_THAN', age, life))
    alive = g.math('MULTIPLY', alive, g.math('GREATER_THAN', t, 0.0))
    alive = g.math('MULTIPLY', alive, g.math('MAXIMUM', is_b, g.math('GREATER_THAN', tt, age)))
    # statistical fade: older puffs thin out
    keep = g.math('GREATER_THAN', g.rand(0.0, 1.0, 9, ident=ident), g.math('POWER', g.math('DIVIDE', age, life), 1.6))
    alive = g.math('MULTIPLY', alive, keep)
    alive = g.math('MULTIPLY', alive, g.math('MAXIMUM', g.math('SUBTRACT', 1.0, is_b), g.i('Burst')))
    # motion
    p0 = _disk_points(g, None, g.i('Radius'), ident, 11)
    v0 = g.math('MULTIPLY', g.rand(1.4, 2.6, 13, ident=ident), g.math('MULTIPLY_ADD', is_b, 0.8, 0.45))
    tau = 0.22
    rise = g.math('MULTIPLY', g.math('MULTIPLY', v0, tau), g.math('SUBTRACT', 1.0, g.math('EXPONENT', g.math('DIVIDE', age, -tau))))
    rise = g.math('MULTIPLY_ADD', age, g.rand(0.25, 0.45, 15, ident=ident), rise)
    spread = g.math('MULTIPLY_ADD', age, 0.9, 1.0)
    turb = g.n('ShaderNodeTexNoise', noise_dimensions='4D',
               inputs={'Vector': g.vmath('SCALE', p0, scale=6.0), 'W': g.math('MULTIPLY', age, 0.7),
                       'Scale': 1.5, 'Detail': 2.0}).outputs['Color']
    turb = g.vmath('SCALE', g.vmath('SUBTRACT', turb, (0.5, 0.5, 0.5)), scale=g.math('MULTIPLY', age, 0.55))
    pos = g.vmath('ADD', g.vmath('ADD', g.vmath('SCALE', p0, scale=spread), g.comb(0, 0, rise)), turb)
    rad = g.math('MULTIPLY_ADD', age, 0.07, g.rand(0.012, 0.026, 17, ident=ident))
    sp = g.n('GeometryNodeSetPosition', inputs={'Geometry': pts.outputs[0], 'Position': pos})
    sr = g.n('GeometryNodeSetPointRadius', inputs={'Points': sp.outputs[0], 'Radius': rad})
    dl = g.n('GeometryNodeDeleteGeometry', domain='POINT',
             inputs={'Geometry': sr.outputs[0], 'Selection': g.math('LESS_THAN', alive, 0.5)})
    vol = g.n('GeometryNodePointsToVolume', resolution_mode='VOXEL_SIZE',
              inputs={'Points': dl.outputs[0], 'Density': 1.0, 'Voxel Size': g.i('Voxel'),
                      'Radius': g.n('GeometryNodeInputRadius').outputs[0]})
    sm = g.n('GeometryNodeSetMaterial', inputs={'Geometry': vol.outputs[0], 'Material': mat_steam()})
    g.o('Geometry', sm.outputs[0])
    return g.tree


def steam(pos, start_frame, end_frame=None, radius=0.15, strength=1.0, burst=1.0, voxel=0.008, **_):
    """White steam bursting up from a disc of `radius` at world `pos`, starting at start_frame
    (big burst for ~0.4 s, then steady steaming). Returns the object (move/parent freely).
    Note: Mantaflow is broken in the pip bpy 4.2 build (see README), so this is a
    particle->volume effect computed per frame, no bake."""
    me = bpy.data.meshes.new('Steam')
    ob = bpy.data.objects.new('Steam', me); bpy.context.scene.collection.objects.link(ob)
    ob.location = pos
    add_modifier(ob, steam_tree(), Start=(start_frame - 1) / C.FPS, Radius=radius, Strength=strength,
                 Burst=burst, Voxel=voxel)
    ob.visible_shadow = True
    ob['start_frame'] = start_frame
    return ob


def bake_domain(dom):
    import time
    t0 = time.time()
    with bpy.context.temp_override(scene=bpy.context.scene, active_object=dom, object=dom,
                                   selected_objects=[dom]):
        bpy.ops.fluid.bake_all()
    dom['bake_seconds'] = round(time.time() - t0, 1)
    print('steam bake s', dom['bake_seconds'])
    return dom
