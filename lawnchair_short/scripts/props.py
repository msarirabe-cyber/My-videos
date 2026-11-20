"""Small props built in code (allowed by CLAUDE.md s.2): curved shapes, bevels, real sizes, real materials."""
from lib import *
from chars import lathe, curve_tube
import random

def _conv(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH'); return bpy.context.view_layer.objects.active

def _apply(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    return o

def rbox(name, size, mat, bevel=.01, seg=3, loc=(0, 0, 0), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(scale=True)
    md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = seg; md.limit_method = 'ANGLE'
    assign(o, mat); _apply(o)
    for p in o.data.polygons: p.use_smooth = True
    return o

def cyl(name, r, h, mat, loc=(0, 0, 0), rot=(0, 0, 0), seg=24, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=seg, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 2; md.limit_method = 'ANGLE'; _apply(o)
    assign(o, mat)
    for p in o.data.polygons: p.use_smooth = True
    md = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); return o

def noise_bump(m, scale=40, strength=.1):
    nt = m.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 6
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; nt.links.new(n.outputs[0], b.inputs['Height'])
    nt.links.new(b.outputs[0], bsdf(m).inputs['Normal']); return m

def wood_mat(name, col=(.45, .30, .17), scale=(2, 2, 30)):
    m = new_mat(name, col, rough=.75); nt = m.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3; n.inputs['Detail'].default_value = 8; n.inputs['Distortion'].default_value = 1.2
    nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], n.inputs[0])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .3; cr.color_ramp.elements[0].color = (*[c * .72 for c in col], 1)
    cr.color_ramp.elements[1].position = .7; cr.color_ramp.elements[1].color = (*[min(1, c * 1.12) for c in col], 1)
    nt.links.new(n.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], bsdf(m).inputs['Base Color'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .25; nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs[0], bsdf(m).inputs['Normal'])
    return m

# ---------------------------------------------------------------- balloons
BALLOON_COLS = [(.93, .9, .82), (.93, .9, .82), (.9, .88, .8), (.85, .12, .1), (.95, .75, .1), (.15, .35, .8), (.95, .45, .1), (.93, .9, .82)]
_bmats = {}
def balloon_mat(col):
    if col not in _bmats:
        m = new_mat('balloon', col, rough=.28, spec=.6, coat=.3); b = bsdf(m)
        _bmats[col] = m
    return _bmats[col]

def balloon(r=.65, col=(.93, .9, .82), name='balloon', fill=1.0):
    """weather balloon: slightly pear shaped, rolled neck and knot at the bottom. Origin = the knot (tie point)."""
    prof = []; n = 22
    for i in range(n + 1):
        t = i / n; a = math.pi * t                      # 0 = bottom, pi = top
        z = -math.cos(a); rr = math.sin(a)
        rr *= (1 - .22 * (1 - t) ** 2.0); z2 = z * (1.0 + .12 * (z < 0) * abs(z))     # pear: narrower, longer bottom
        prof.append((max(rr, .0) * r * fill, (z2 + 1.12) * r * fill + .10))
    neck = [(.0, 0), (.016, 0), (.022, .008), (.016, .016), (.012, .03), (.014, .06), (.03, .10)]
    o = lathe(name, neck + prof[1:], balloon_mat(col), seg=28, cap=False)
    return o

def cluster_layout(n=45, r=.62, seed=3, spread=1.0):
    """balloon centres in tiers above the chair (0,0,0 = tie ring), relaxed so none overlap"""
    rnd = random.Random(seed); P = []
    tiers = [(3.0, 1.0, 6), (4.2, 1.9, 10), (5.4, 2.5, 13), (6.6, 2.2, 10), (7.6, 1.2, 6)]
    for z, R, k in tiers:
        for i in range(k):
            a = 2 * math.pi * (i + rnd.random() * .4) / k + z
            P.append([R * math.cos(a) * rnd.uniform(.75, 1), R * math.sin(a) * rnd.uniform(.75, 1), z + rnd.uniform(-.3, .3)])
    P = np.array(P[:n]); rs = np.array([r * rnd.uniform(.88, 1.1) for _ in range(len(P))])
    for it in range(200):
        for i in range(len(P)):
            d = P[i] - P; dist = np.linalg.norm(d, axis=1); dist[i] = 9
            need = (rs[i] + rs) * 1.02 - dist; m = need > 0
            if m.any(): P[i] += (d[m] / dist[m, None] * need[m, None] * .5).sum(0)
            P[i][:2] *= .995                                    # gentle pull to the axis keeps the bunch tight
            P[i][2] = max(P[i][2], 2.6 + .25 * np.linalg.norm(P[i][:2]))
    return P * spread, rs

def balloon_cluster(n=45, anchors=None, name='balloons', seed=3, rope_mat=None):
    """n balloons + one tether line each down to the chair's anchor points. Returns (root empty, balloons, ropes)"""
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    P, rs = cluster_layout(n, seed=seed); rnd = random.Random(seed); bl = []; ropes = []
    rope_mat = rope_mat or new_mat('tether', (.86, .84, .78), rough=.8)
    anchors = anchors or [(-.3, -.3, .5), (.3, -.3, .5), (-.3, .3, .9), (.3, .3, .9)]
    knots = [Vector((a_[0] * 2.2, a_[1] * 2.0 + .1, 2.05)) for a_ in anchors]
    main = new_mat('main_rope', (.72, .62, .42), rough=.9)
    for a_, k in zip(anchors, knots):
        rp = curve_tube(f'{name}_main', [tuple(a_), tuple((Vector(a_) + k) / 2), tuple(k)], .008, main, res=2); rp.parent = root; ropes.append(rp)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.022, segments=10, ring_count=6, location=k); kn = bpy.context.object; assign(kn, main); kn.parent = root
    for i, (p, r) in enumerate(zip(P, rs)):
        b = balloon(r, BALLOON_COLS[rnd.randrange(len(BALLOON_COLS))], f'{name}_{i:02d}')
        knot = Vector((p[0], p[1], p[2] - r * 1.22)); b.location = knot
        out = Vector((p[0], p[1], 0)); tilt = min(.5, out.length * .12)
        if out.length > 1e-3: b.rotation_euler = Vector((0, 0, 1)).rotation_difference((out.normalized() * math.sin(tilt) + Vector((0, 0, math.cos(tilt)))).normalized()).to_euler()
        b.parent = root; bl.append(b)
        a = min(knots, key=lambda q: (q - knot).length)
        rp = curve_tube(f'{name}_line_{i:02d}', [tuple(a), tuple((a + knot) / 2), tuple(knot)], .004, rope_mat, res=1); rp.parent = root; ropes.append(rp)
    return root, bl, ropes

def rope(name, pts, r=.006, mat=None):
    mat = mat or new_mat('rope', (.72, .62, .42), rough=.9)
    return curve_tube(name, pts, r, mat, res=2)

# ---------------------------------------------------------------- helium tank
def helium_tank(name='helium_tank'):
    steel = noise_bump(new_mat('tank_paint', (.16, .08, .04), rough=.45, metal=.4), 60, .05)
    brass = new_mat('tank_brass', (.75, .6, .25), rough=.3, metal=1); blk = new_mat('tank_blk', (.03, .03, .03), rough=.5)
    red = new_mat('tank_red', (.6, .05, .04), rough=.4)
    R = .115; H = 1.30
    prof = [(0, 0), (R * .8, 0), (R, .012), (R, H - .14), (R * .96, H - .09), (R * .8, H - .045), (R * .5, H - .012), (.03, H), (.03, H + .03), (.036, H + .03), (.036, H + .045), (0, H + .045)]
    parts = [lathe(name, prof, steel, 40, cap=False)]
    parts.append(lathe(name + '_foot', [(R * 1.03, 0), (R * 1.05, .01), (R * 1.05, .05), (R * 1.0, .06)], steel, 40, cap=False))
    parts.append(cyl(name + '_valve', .022, .09, brass, (0, 0, H + .09), seg=16, bevel=.003))
    parts.append(cyl(name + '_outlet', .014, .08, brass, (.045, 0, H + .085), (0, math.pi / 2, 0), 12, .002))
    wh = []; bpy.ops.mesh.primitive_torus_add(major_radius=.045, minor_radius=.007, major_segments=28, minor_segments=8, location=(0, 0, H + .15)); t = bpy.context.object; assign(t, red); wh.append(t)
    for a in range(4):
        wh.append(cyl('spoke', .005, .09, red, (0, 0, H + .15), (math.pi / 2, 0, a * math.pi / 4), 8))
    wh.append(cyl('hub', .012, .03, brass, (0, 0, H + .14), seg=10))
    wheel = join(wh, name + '_wheel')
    for p in wheel.data.polygons: p.use_smooth = True
    reg = cyl(name + '_gauge', .03, .02, brass, (.095, -.0, H + .085), (0, math.pi / 2, 0), 20, .003)
    face = cyl(name + '_gface', .026, .004, new_mat('gface', (.92, .92, .88), rough=.3), (.107, 0, H + .085), (0, math.pi / 2, 0), 20)
    hose = curve_tube(name + '_hose', [(.045, -.03, H + .085), (.06, -.12, H + .0), (.10, -.2, H - .35), (.2, -.25, H - .7), (.33, -.22, H - .95)], .009, blk, res=3)
    nozzle = cyl(name + '_nozzle', .011, .05, brass, (.335, -.218, H - .96), (0, .5, 0), 10)
    body = join(parts + [reg, face, _conv(hose), nozzle], name)
    wheel.parent = body; return body, wheel

# ---------------------------------------------------------------- cooler bag
def cooler(name='cooler', open_lid=False):
    blue = noise_bump(new_mat('cooler_blue', (.08, .22, .55), rough=.75), 300, .15); wht = noise_bump(new_mat('cooler_white', (.9, .9, .88), rough=.7), 300, .15)
    zipm = new_mat('cooler_zip', (.6, .6, .62), rough=.35, metal=1)
    W, D, Hh = .36, .24, .24
    parts = [rbox(name, (W, D, Hh), blue, .03, 5, (0, 0, Hh / 2))]
    parts.append(rbox(name + '_band', (W + .004, D + .004, .06), wht, .03, 5, (0, 0, Hh * .45)))
    lid = rbox(name + '_lid', (W + .008, D + .008, .05), wht, .022, 5, (0, 0, Hh + .012))
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=.004, major_segments=48, minor_segments=6, location=(0, 0, Hh - .012)); z = bpy.context.object
    z.scale = ((W + .008) / 2, (D + .008) / 2, 1); assign(z, zipm); parts.append(z)
    strap = curve_tube(name + '_strap', [(-W / 2 - .005, 0, Hh * .7), (-W / 2 - .06, 0, Hh + .1), (-W * .25, 0, Hh + .27), (W * .25, 0, Hh + .27), (W / 2 + .06, 0, Hh + .1), (W / 2 + .005, 0, Hh * .7)], .008, blue, res=1)
    strap.scale = (1, 2.2, 1) ; parts.append(_conv(strap))
    body = join(parts, name); lid.parent = body
    if open_lid: lid.location = (0, D / 2 + .02, Hh + .11); lid.rotation_euler = (math.radians(-80), 0, 0)
    return body, lid

# ---------------------------------------------------------------- soda can / sandwich
def soda_can(name='soda_can'):
    alu = new_mat('can_alu', (.8, .8, .82), rough=.25, metal=1)
    m = bpy.data.materials.new('can_paint'); m.use_nodes = True; nt = m.node_tree; b = bsdf(m); b.inputs['Metallic'].default_value = .7; b.inputs['Roughness'].default_value = .3
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sx.inputs[0])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 1.2; wv.inputs['Distortion'].default_value = 3; wv.bands_direction = 'Z'
    nt.links.new(tc.outputs['Object'], wv.inputs[0])
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = .47; e[0].color = (.75, .03, .03, 1); e[1].position = .53; e[1].color = (.95, .95, .95, 1)
    cr.color_ramp.interpolation = 'CONSTANT'; nt.links.new(wv.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    R = .033; H = .122
    body = lathe(name, [(.024, .004), (R, .012), (R, H - .016), (.028, H - .004)], m, 32, cap=False)
    base = lathe(name + '_b', [(0, .008), (.018, .004), (.024, .0), (.026, .004)], alu, 32, cap=False)
    topp = lathe(name + '_t', [(.028, H - .004), (.0275, H), (.026, H), (.025, H - .004), (0, H - .004)], alu, 32, cap=False)
    tab = rbox(name + '_tab', (.014, .022, .0015), alu, .0006, 2, (0, -.006, H - .002))
    return join([body, base, topp, tab], name)

def sandwich(name='sandwich', half=False):
    bread = noise_bump(new_mat('bread', (.93, .82, .58), rough=.95), 180, .5); crust = noise_bump(new_mat('crust', (.55, .33, .13), rough=.9), 80, .3)
    ham = new_mat('ham', (.86, .47, .45), rough=.5); cheese = new_mat('cheese', (.98, .72, .12), rough=.45); lettuce = new_mat('lettuce', (.16, .42, .07), rough=.5)
    S = .115; parts = []
    def slab(z, t, mat, s=S, wavy=0.0, nm='s'):
        o = rbox(nm, (s, s, t), mat, min(t * .45, .012), 3, (0, 0, z))
        if wavy:
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
            md = o.modifiers.new('sub', 'SUBSURF'); md.levels = 3; md.subdivision_type = 'SIMPLE'; _apply(o)
            for v in o.data.vertices: v.co.z += wavy * math.sin(v.co.x * 190) * math.cos(v.co.y * 170) * (abs(v.co.x) + abs(v.co.y)) / S
        return o
    for z, nm in ((.008, 'b0'), (.046, 'b1')):
        parts.append(slab(z, .015, bread, S - .004, nm=nm)); parts.append(slab(z, .0146, crust, S, nm=nm + 'c'))
    parts.append(slab(.019, .004, lettuce, S + .014, wavy=.004, nm='let')); parts.append(slab(.025, .006, ham, S + .004, wavy=.0015, nm='ham'))
    parts.append(slab(.031, .004, cheese, S + .002, nm='che')); parts.append(slab(.036, .004, lettuce, S + .012, wavy=.004, nm='let2'))
    o = join(parts, name)
    if half:
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data)
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(1, 1, 0), clear_outer=True)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary]); bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = True
    return o

# ---------------------------------------------------------------- pellet gun / knife
def pellet_gun(name='pellet_gun'):
    """break-barrel air rifle, 1.05 m: shaped wooden stock, blued barrel, trigger guard, sights. Lies along +X, muzzle at +X."""
    wood = wood_mat('gun_wood', (.38, .2, .09), (1.5, 25, 25)); blue = new_mat('gun_steel', (.05, .055, .07), rough=.3, metal=1)
    import bmesh
    # stock side profile (x, z), extruded in y and rounded
    prof = [(-.48, -.07), (-.48, .035), (-.44, .05), (-.25, .045), (-.14, .035), (-.08, .045), (.0, .045), (.28, .04), (.30, .02), (.28, .0), (.02, -.005), (-.06, -.015), (-.10, -.07), (-.14, -.075), (-.17, -.03), (-.26, -.035), (-.44, -.085)]
    vs = [(x, -.022, z) for x, z in prof] + [(x, .022, z) for x, z in prof]; n = len(prof)
    fs = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    st = mesh_obj(name, vs, fs, wood)
    md = st.modifiers.new('b', 'BEVEL'); md.width = .012; md.segments = 4; md.limit_method = 'ANGLE'; md.angle_limit = math.radians(50); _apply(st)
    for p in st.data.polygons: p.use_smooth = True
    parts = [st]
    parts.append(cyl('rec', .017, .34, blue, (.02, 0, .058), (0, math.pi / 2, 0), 20, .003))
    parts.append(cyl('barrel', .0085, .48, blue, (.42, 0, .058), (0, math.pi / 2, 0), 16, .001))
    parts.append(cyl('muzzle', .011, .03, blue, (.655, 0, .058), (0, math.pi / 2, 0), 16, .002))
    parts.append(cyl('pivot', .02, .05, blue, (.195, 0, .052), (math.pi / 2, 0, 0), 16, .003))
    parts.append(rbox('fsight', (.012, .004, .022), blue, .001, 2, (.64, 0, .078)))
    parts.append(rbox('rsight', (.03, .02, .012), blue, .002, 2, (.17, 0, .08)))
    g = _conv(curve_tube('guard', [(-.11, 0, -.02), (-.10, 0, -.055), (-.06, 0, -.065), (-.02, 0, -.05), (-.01, 0, -.012)], .003, blue, res=2)); parts.append(g)
    parts.append(_conv(curve_tube('trig', [(-.055, 0, -.012), (-.06, 0, -.03), (-.052, 0, -.045)], .0028, blue, res=2)))
    parts.append(rbox('pad', (.012, .04, .11), new_mat('gun_pad', (.02, .02, .02), rough=.8), .004, 2, (-.484, 0, -.018)))
    return join(parts, name)

def pocketknife(name='pocketknife'):
    """folding knife, open: 9 cm handle with wooden scales + brass bolsters, 7 cm steel blade. Along +X, edge down."""
    steel = new_mat('knife_steel', (.75, .76, .78), rough=.18, metal=1); brass = new_mat('knife_brass', (.8, .62, .25), rough=.3, metal=1); wood = wood_mat('knife_wood', (.45, .15, .08), (6, 80, 80))
    parts = [rbox(name, (.062, .012, .02), wood, .004, 3, (-.045, 0, 0))]
    for x in (-.083, -.007): parts.append(rbox('bolster', (.016, .0125, .0205), brass, .004, 3, (x, 0, 0)))
    prof = [(0, -.008), (0, .008), (.045, .008), (.062, .003), (.072, -.004), (.05, -.009), (.02, -.0095)]
    n = len(prof); vs = [(x, -.0011, z) for x, z in prof] + [(x, .0011, z) for x, z in prof] + [(x, 0, z - .0015) for x, z in prof[4:]]
    fs = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    bl = mesh_obj('blade', vs[:2 * n], fs, steel); parts.append(bl)
    parts.append(cyl('pin', .003, .014, brass, (-.004, 0, 0), (math.pi / 2, 0, 0), 10))
    return join(parts, name)

# ---------------------------------------------------------------- fence / pole / palm
def fence(length=10.0, height=1.8, name='fence', seed=1):
    """dog-eared cedar board fence with posts and rails. Runs along +X from 0, boards face -Y."""
    rnd = random.Random(seed); m = wood_mat('fence_wood', (.50, .36, .23), (2.3, 2.3, .25)); parts = []; bw = .14; x = 0; i = 0
    while x < length:
        h = height + rnd.uniform(-.015, .015); c = .03
        prof = [(0, 0), (bw - .006, 0), (bw - .006, h - c), (bw - .006 - c, h), (c, h), (0, h - c)]
        n = len(prof); vs = [(x + px, -.009, pz) for px, pz in prof] + [(x + px, .009, pz) for px, pz in prof]
        fs = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i_, (i_ + 1) % n, n + (i_ + 1) % n, n + i_) for i_ in range(n)]
        b = mesh_obj('board', vs, fs, m); b.rotation_euler = (rnd.uniform(-.01, .01), 0, 0); parts.append(b); x += bw; i += 1
    for z in (.3, height - .35): parts.append(rbox('rail', (length, .04, .09), m, .004, 2, (length / 2, .03, z)))
    px = 0
    while px <= length + .01:
        parts.append(rbox('post', (.09, .09, height + .05), m, .006, 2, (min(px, length), .075, (height + .05) / 2))); px += 2.4
    o = join(parts, name); return o

def power_pole(name='pole', height=10.5):
    """wooden utility pole: tapered creosote pole, crossarm with braces, 3 pin insulators, transformer can, lower crossarm"""
    wood = wood_mat('pole_wood', (.23, .16, .10), (14, 14, .6)); steel = new_mat('pole_steel', (.45, .47, .48), rough=.45, metal=.9)
    cer = new_mat('pole_ceramic', (.35, .2, .12), rough=.2, coat=1); can = new_mat('pole_can', (.5, .52, .5), rough=.5, metal=.5)
    parts = [lathe(name, [(.16, 0), (.155, 1), (.12, height - .2), (.115, height), (0, height + .01)], wood, 20, cap=False)]
    tops = []
    for z, L in ((height - .5, 2.4), (height - 1.6, 1.8)):
        parts.append(rbox('arm', (L, .10, .12), wood, .008, 2, (0, -.16, z)))
        for sx in (-1, 1):
            parts.append(cyl('brace', .012, L * .5, steel, (sx * L * .22, -.17, z - .28), (0, sx * math.radians(52), 0), 8))
        for fx in ((-.45, -.18, .45) if L > 2 else (-.42, .42)):
            x = fx * L; parts.append(cyl('pin', .012, .14, steel, (x, -.16, z + .12), seg=8))
            parts.append(lathe('ins', [(.0, 0), (.045, 0), (.05, .02), (.03, .035), (.045, .05), (.03, .065), (.035, .085), (.02, .1), (0, .1)], cer, 16, cap=False)); parts[-1].location = (x, -.16, z + .16)
            tops.append((x, -.16, z + .26))
    t = lathe('xfmr', [(0, 0), (.24, 0), (.26, .03), (.26, .78), (.24, .82), (.08, .86), (0, .86)], can, 28, cap=False); t.location = (.42, 0, height - 3.3); parts.append(t)
    for a in (-.5, .5):
        parts.append(lathe('bush', [(0, 0), (.035, 0), (.045, .04), (.03, .07), (.045, .1), (.03, .13), (.02, .18), (0, .18)], cer, 14, cap=False)); parts[-1].location = (.42 + .12 * math.cos(a * 3), .12 * math.sin(a * 3), height - 3.3 + .85)
    parts.append(rbox('bracket', (.3, .06, .5), steel, .005, 2, (.2, 0, height - 2.9)))
    o = join(parts, name); o['wire_points'] = [list(p) for p in tops]; return o

def wire(a, b, sag=.5, r=.008, name='wire', mat=None, n=14):
    mat = mat or new_mat('wire', (.03, .03, .03), rough=.5)
    a = Vector(a); b = Vector(b); pts = []
    for i in range(n + 1):
        t = i / n; p = a.lerp(b, t); p.z -= sag * 4 * t * (1 - t); pts.append(tuple(p))
    return curve_tube(name, pts, r, mat, res=1)

def palm(height=9.0, name='palm', seed=0, lean=.6):
    """Mexican fan palm (the LA street palm): tall thin ringed trunk with a slight curve, skirt of dead fronds, crown of fan leaves"""
    rnd = random.Random(seed); bark = wood_mat('palm_bark', (.36, .29, .22), (6, 6, 60)); green = new_mat('palm_green', (.06, .17, .035), rough=.5)
    dry = new_mat('palm_dry', (.55, .43, .24), rough=.8); parts = []
    nseg = 36; seg = 14; vs = []; fs = []; dirx = rnd.uniform(0, 6.28)
    def axis(t): return Vector((math.cos(dirx) * lean * t * t, math.sin(dirx) * lean * t * t, height * t))
    for j in range(nseg + 1):
        t = j / nseg; c = axis(t); r = (.21 - .08 * t) * (1 + .05 * (j % 2)) + .12 * max(0, .08 - t) / .08
        for i in range(seg):
            a = 2 * math.pi * i / seg; vs.append((c.x + r * math.cos(a), c.y + r * math.sin(a), c.z))
    for j in range(nseg):
        for i in range(seg): a = j * seg + i; b = j * seg + (i + 1) % seg; fs.append((a, b, b + seg, a + seg))
    tr = mesh_obj(name, vs, fs, bark)
    for p in tr.data.polygons: p.use_smooth = True
    parts.append(tr); top = axis(1.0)
    def frond(yaw, pitch, L, mat, droop):
        """fan leaf: stalk + pleated half-disc of ~18 segments"""
        fv = []; ff = []; k = 22; stalk = L * .5; R = L * .5
        fv.append((0, 0, 0)); 
        for i in range(k + 1):
            a = math.radians(-100 + 200 * i / k); rr = R * (1 - .25 * abs(math.sin(a * .9)) ** 2) * (.92 + .08 * (i % 2))
            fv.append((stalk + rr * math.cos(a), rr * math.sin(a), (.05 * R if i % 2 else 0) - droop * rr * rr / R * (0.4 + abs(math.sin(a)))))
        hub = len(fv); fv.append((stalk, 0, .0)); 
        for i in range(k): ff.append((hub, 1 + i, 2 + i))
        s0 = len(fv); fv += [(0, -.02, 0), (0, .02, 0), (stalk, .012, 0), (stalk, -.012, 0)]; ff.append((s0, s0 + 1, s0 + 2, s0 + 3))
        o = mesh_obj('frond', fv, ff, mat); o.rotation_euler = (rnd.uniform(-.3, .3), -pitch, yaw); o.location = top + Vector((0, 0, -.1)); return o
    for i in range(56):
        yaw = i * 2.399 + rnd.uniform(-.2, .2); pitch = math.radians(-35 + 115 * (i / 56) + rnd.uniform(-8, 8))
        parts.append(frond(yaw, pitch, rnd.uniform(2.3, 3.1), green, .3 + max(0, -pitch) * .6))
    for i in range(22):
        parts.append(frond(i * 2.399, math.radians(rnd.uniform(-85, -60)), rnd.uniform(1.6, 2.2), dry, .5))
    o = join(parts, name)
    return o
