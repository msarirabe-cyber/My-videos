"""iq30 scenes 10-11 props built in code (realistic shapes, real sizes, PS1-textured):
checkout counter + conveyor belt + cash register (BLANK screen, open drawer), gum pack, generic play-money bills
(plain coloured paper, no numbers/faces/branding), bill stack, leaf bunch, cafe high table + stool, tray, cup,
phone (blank screen), flat cap. Toilet roll = build34.make_toilet_roll."""
import bpy, bmesh, math, random, os, sys
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, HERE + '/../scripts')
from build import mat, noise_image, obj_from_bm
from build34 import _bev_box, make_toilet_roll   # noqa

def _flat(o):
    for p in o.data.polygons: p.use_smooth = False
    return o

def _box(name, size, loc, m, bevel=0.004, parent=None):
    bm = _bev_box(size, bevel, 1); bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    o = _flat(obj_from_bm(bm, name, m))
    if parent: o.parent = parent
    return o

# ---------------- checkout lane ----------------
def make_checkout(name='CHECKOUT', length=1.9, drawer_open=0.0):
    """counter 1.9 x 0.62 x 0.88 m (laminate sides, steel top), rubber conveyor belt on the customer half,
    register at the +X end: base unit, open-able cash drawer (tray with 5 compartments), keypad, tilted
    display with a BLANK dark screen, small barcode scanner glass in the top. Origin: floor, register end at x=0;
    the counter runs toward -X. Cashier stands at -Y side, customers at +Y side. Returns root, parts, drawer."""
    lam = mat('co_laminate', (0.16, 0.30, 0.22), rough=0.55, spec=0.3, img=noise_image('co_lam', (0.16, 0.30, 0.22), 0.015, 32, 4))
    steel = mat('co_steel', (0.62, 0.63, 0.65), rough=0.3, spec=0.6)
    rubber = mat('co_belt', (0.06, 0.06, 0.065), rough=0.8, img=noise_image('co_belt', (0.06, 0.06, 0.065), 0.012, 32, 5))
    plast = mat('co_plastic', (0.18, 0.18, 0.2), rough=0.45, spec=0.4)
    beige = mat('co_beige', (0.78, 0.76, 0.70), rough=0.5)
    screen = mat('co_screen', (0.02, 0.03, 0.04), rough=0.15, spec=0.8)
    glass = mat('co_scanglass', (0.35, 0.05, 0.05), rough=0.1, spec=0.8)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    P = []
    L = length; W = 0.62; H = 0.88
    P.append(_box(name + '_body', (L, W, H - 0.03), (-L / 2, 0, (H - 0.03) / 2), lam, 0.01, root))
    P.append(_box(name + '_top', (L + 0.02, W + 0.03, 0.03), (-L / 2, 0, H - 0.015), steel, 0.006, root))
    P.append(_box(name + '_kick', (L - 0.02, W - 0.06, 0.08), (-L / 2, 0, 0.04), plast, 0.004, root))
    # conveyor: belt slightly raised on the far 60 % of the counter, rounded roller ends, side rails
    bl = L * 0.58; bx = -L + bl / 2 + 0.05
    P.append(_box(name + '_belt', (bl, 0.42, 0.025), (bx, 0.02, H + 0.0125), rubber, 0.01, root))
    for s in (-1, 1):
        P.append(_box(name + '_rail%d' % s, (bl + 0.04, 0.025, 0.05), (bx, 0.02 + s * 0.225, H + 0.025), steel, 0.006, root))
    # divider bar on the belt
    bm = bmesh.new(); g = bmesh.ops.create_cone(bm, cap_ends=True, segments=3, radius1=0.03, radius2=0.03, depth=0.4)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'), verts=g['verts'])
    o = _flat(obj_from_bm(bm, name + '_divider', plast)); o.location = (bx - bl * 0.25, 0.02, H + 0.045); o.parent = root; P.append(o)
    # scanner glass set in the top, near the register
    P.append(_box(name + '_scan', (0.22, 0.20, 0.004), (-0.42, 0.04, H + 0.001), glass, 0.002, root))
    # register: an open-front cabinet ON the counter top (cap, 2 sides, back) holding a sliding cash drawer
    rx, ry = -0.2, -0.12
    P.append(_box(name + '_regcap', (0.38, 0.36, 0.03), (rx, ry, H + 0.115), beige, 0.008, root))
    for sx in (-1, 1):
        P.append(_box(name + '_regside%d' % sx, (0.02, 0.36, 0.1), (rx + sx * 0.18, ry, H + 0.05), beige, 0.004, root))
    P.append(_box(name + '_regback', (0.34, 0.02, 0.1), (rx, ry + 0.17, H + 0.05), beige, 0.004, root))
    drawer = bpy.data.objects.new(name + '_drawer', None); bpy.context.scene.collection.objects.link(drawer)
    drawer.parent = root; drawer.location = (rx, ry - drawer_open, H + 0.003); P.append(drawer)
    # drawer = open box (floor, front panel, sides, back) + 4 coin/bill dividers
    P.append(_box(name + '_dfloor', (0.33, 0.32, 0.008), (0, 0, 0.004), plast, 0.002, drawer))
    P.append(_box(name + '_dfront', (0.335, 0.012, 0.095), (0, -0.166, 0.0475), beige, 0.003, drawer))
    P.append(_box(name + '_dback', (0.33, 0.01, 0.07), (0, 0.155, 0.035), plast, 0.002, drawer))
    for sx in (-1, 1):
        P.append(_box(name + '_dside%d' % sx, (0.01, 0.32, 0.07), (sx * 0.16, 0, 0.035), plast, 0.002, drawer))
    for i in range(4):
        P.append(_box(name + '_div%d' % i, (0.005, 0.30, 0.045), (-0.1 + i * 0.066, 0, 0.03), plast, 0.001, drawer))
    # keypad block (no printed keys: plain raised buttons)
    kp = _box(name + '_keypad', (0.2, 0.15, 0.04), (rx + 0.06, ry - 0.06, H + 0.15), plast, 0.008, root); kp.rotation_euler.x = math.radians(-12); P.append(kp)
    for i in range(4):
        for j in range(4):
            k = _box(name + '_key%d%d' % (i, j), (0.032, 0.026, 0.01), (-0.06 + i * 0.04, -0.045 + j * 0.032, 0.022), beige, 0.003, kp); P.append(k)
    # display: pole + tilted case + BLANK screen facing the cashier (-Y)
    bm = bmesh.new(); g = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.018, radius2=0.018, depth=0.16)
    bmesh.ops.translate(bm, vec=(rx - 0.08, ry + 0.1, H + 0.21), verts=g['verts'])
    pole = _flat(obj_from_bm(bm, name + '_pole', plast)); pole.parent = root; P.append(pole)
    case = _box(name + '_dispcase', (0.26, 0.05, 0.17), (rx - 0.08, ry + 0.1, H + 0.36), plast, 0.01, root)
    case.rotation_euler.x = math.radians(-15); P.append(case)
    scr = _box(name + '_screen', (0.22, 0.004, 0.13), (0, -0.026, 0), screen, 0.001, case); P.append(scr)
    BELT_Z = H + 0.025
    root['belt_z'] = BELT_Z; root['top_z'] = H
    return root, P, drawer

def make_bill(name='BILL', color=(0.45, 0.68, 0.42)):
    """generic play-money bill 15.6 x 6.6 cm: plain coloured paper with a lighter oval in the middle and a thin
    border - no numbers, no faces, no text, nothing copied from real money."""
    from PIL import Image, ImageDraw
    path = '/tmp/claude-0/bill_%02x%02x%02x.png' % tuple(int(c * 255) for c in color)
    if not os.path.exists(path):
        W, H = 64, 28; c = tuple(int(v * 255) for v in color); lt = tuple(min(255, int(v * 255 * 1.25 + 30)) for v in color)
        im = Image.new('RGB', (W, H), c); d = ImageDraw.Draw(im)
        d.rectangle((2, 2, W - 3, H - 3), outline=lt); d.ellipse((W // 2 - 10, 6, W // 2 + 10, H - 7), fill=lt)
        im.save(path)
    img = bpy.data.images.load(path, check_existing=True)
    m = mat('bill_%s' % os.path.basename(path)[5:11], color, rough=0.85, spec=0.1, img=img)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=4, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=(0.156, 0.066, 1), verts=bm.verts)
    uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / 0.156 + 0.5, l.vert.co.y / 0.066 + 0.5)
    o = obj_from_bm(bm, name, m); _flat(o)
    o.modifiers.new('thick', 'SOLIDIFY').thickness = 0.0005
    return o

def make_stack(name='STACK', n=120, color=(0.45, 0.68, 0.42), seed=2):
    """a fat stack of plain play bills (~1 cm per 100) with slightly uneven edges."""
    rnd = random.Random(seed)
    m = make_bill(name + '_tmp', color).active_material
    bpy.data.objects.remove(bpy.data.objects[name + '_tmp'])
    bm = bmesh.new(); h = 0.0001 * n
    for i in range(0, n, 6):
        g = bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=(0.156, 0.066, 0.0006 * 6), verts=g['verts'])
        bmesh.ops.translate(bm, vec=(rnd.uniform(-0.003, 0.003), rnd.uniform(-0.002, 0.002), i * 0.0001 + 0.0018), verts=g['verts'])
    uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / 0.156 + 0.5, l.vert.co.y / 0.066 + 0.5)
    o = _flat(obj_from_bm(bm, name, m))
    return o, [o]

def make_fan(name='FAN', colors=((0.85, 0.55, 0.65), (0.95, 0.85, 0.4), (0.5, 0.7, 0.9), (0.6, 0.8, 0.5), (0.95, 0.65, 0.35))):
    """a hand-held fan of 5 plain coloured play bills pivoting at one corner (held by the corner)."""
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root); parts = [root]
    for i, c in enumerate(colors):
        b = make_bill('%s_%d' % (name, i), c); b.parent = root
        b.data.transform(Matrix.Translation((0.07, 0.025, 0)))
        b.rotation_euler.z = math.radians(-36 + i * 18); b.location.z = i * 0.0008; parts.append(b)
    return root, parts

def make_gum(name='GUM'):
    """a stick-gum pack 7.5 x 2 x 1.8 cm: mint-green wrapper with a white band, no print."""
    g = mat('gum_wrap', (0.25, 0.70, 0.55), rough=0.35, spec=0.5)
    w = mat('gum_band', (0.92, 0.94, 0.92), rough=0.4)
    o = _box(name, (0.075, 0.02, 0.018), (0, 0, 0.009), g, 0.002)
    _box(name + '_band', (0.02, 0.0205, 0.0185), (0.015, 0, 0.009), w, 0.001, o)
    return o, [o, o.children[0]]

def make_leaves(name='LEAVES', n=14, seed=3, spread=0.06):
    """a bunch of real-shaped tree leaves (oval blade, pointed tip, stem, curled), autumn green/yellow/brown."""
    rnd = random.Random(seed)
    cols = [(0.35, 0.55, 0.15), (0.75, 0.6, 0.12), (0.55, 0.3, 0.1), (0.45, 0.5, 0.12)]
    ms = [mat('leaf_%d' % i, c, rough=0.7, spec=0.2) for i, c in enumerate(cols)]
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root); parts = [root]
    for i in range(n):
        bm = bmesh.new(); L = rnd.uniform(0.07, 0.1); Wd = L * 0.45
        pts = [(0, 0)] + [(L * t, Wd / 2 * math.sin(math.pi * t) ** 0.8) for t in (0.15, 0.35, 0.55, 0.75, 0.9)] + [(L, 0)] + \
              [(L * t, -Wd / 2 * math.sin(math.pi * t) ** 0.8) for t in (0.9, 0.75, 0.55, 0.35, 0.15)]
        vs = [bm.verts.new((x, y, 0.012 * math.sin(math.pi * x / L) + 0.01 * (y / Wd) ** 2)) for x, y in pts]
        bm.faces.new(vs); bmesh.ops.triangulate(bm, faces=bm.faces[:])
        st = [bm.verts.new((-0.02, 0, 0)), bm.verts.new((0, 0.002, 0)), bm.verts.new((0, -0.002, 0))]; bm.faces.new(st)
        o = _flat(obj_from_bm(bm, '%s_%d' % (name, i), ms[rnd.randrange(4)])); o.parent = root
        o.modifiers.new('t', 'SOLIDIFY').thickness = 0.0008
        o.location = (rnd.uniform(-spread, spread) * 0.4, rnd.uniform(-spread, spread) * 0.4, rnd.uniform(0, spread) * 0.5)
        o.rotation_euler = (rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), rnd.uniform(0, 2 * math.pi)); parts.append(o)
    return root, parts

# ---------------- cafe ----------------
def make_cafe_table(name='TABLE', h=1.05):
    """round high bistro table, 60 cm top, dark wood top with a metal rim, single column, round cast base."""
    wood = mat('cafe_wood', (0.30, 0.18, 0.10), rough=0.5, img=noise_image('cafe_wood', (0.30, 0.18, 0.10), 0.03, 32, 8))
    metal = mat('cafe_metal', (0.12, 0.12, 0.13), rough=0.35, spec=0.6)
    bm = bmesh.new()
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.30, radius2=0.30, depth=0.03); bmesh.ops.translate(bm, vec=(0, 0, h - 0.015), verts=g['verts'])
    top = obj_from_bm(bm, name, wood)
    bm = bmesh.new()
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.03, radius2=0.03, depth=h - 0.05); bmesh.ops.translate(bm, vec=(0, 0, (h - 0.05) / 2 + 0.02), verts=g['verts'])
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.24, radius2=0.2, depth=0.025); bmesh.ops.translate(bm, vec=(0, 0, 0.0125), verts=g['verts'])
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.12, radius2=0.12, depth=0.02); bmesh.ops.translate(bm, vec=(0, 0, h - 0.04), verts=g['verts'])
    leg = obj_from_bm(bm, name + '_leg', metal); leg.parent = top
    return top, [top, leg]

def make_stool(name='STOOL', h=0.75):
    """bar stool: round padded seat 36 cm, four splayed steel legs with a foot ring."""
    seat = mat('stool_seat', (0.45, 0.12, 0.1), rough=0.6)
    metal = mat('cafe_metal', (0.12, 0.12, 0.13), rough=0.35, spec=0.6)
    bm = bmesh.new(); g = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.18, radius2=0.17, depth=0.06)
    bmesh.ops.translate(bm, vec=(0, 0, h - 0.03), verts=g['verts'])
    top = obj_from_bm(bm, name, seat)
    bm = bmesh.new()
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.013, radius2=0.013, depth=h)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(0.12, 3, Vector((-math.sin(a), math.cos(a), 0))), verts=g['verts'])
        bmesh.ops.translate(bm, vec=(math.cos(a) * 0.17, math.sin(a) * 0.17, h / 2), verts=g['verts'])
    g = bmesh.ops.create_circle(bm, cap_ends=False, segments=16, radius=0.2)
    ring = bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if all(v in g['verts'] for v in e.verts)])
    bmesh.ops.translate(bm, vec=(0, 0, 0.012), verts=[v for v in ring['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.translate(bm, vec=(0, 0, 0.28), verts=g['verts'] + [v for v in ring['geom'] if isinstance(v, bmesh.types.BMVert)])
    legs = obj_from_bm(bm, name + '_legs', metal); legs.parent = top
    return top, [top, legs]

def make_tray(name='TRAY'):
    """round serving tray 35 cm, brushed steel with a raised lip."""
    m = mat('tray_steel', (0.7, 0.7, 0.72), rough=0.3, spec=0.7)
    bm = bmesh.new()
    prof = [(0.0, 0.0), (0.165, 0.0), (0.172, 0.004), (0.175, 0.018), (0.170, 0.018), (0.166, 0.006), (0.0, 0.006)]
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for a, b in zip(vs, vs[1:]): bm.edges.new((a, b))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=24, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return obj_from_bm(bm, name, m)

def make_cup(name='CUP'):
    """coffee cup on a saucer: white ceramic cup 8 cm, brown coffee surface, handle."""
    w = mat('ceramic', (0.92, 0.91, 0.88), rough=0.2, spec=0.6); cof = mat('coffee', (0.18, 0.09, 0.04), rough=0.1, spec=0.7)
    bm = bmesh.new()
    prof = [(0.0, 0.0), (0.075, 0.0), (0.078, 0.006), (0.07, 0.01), (0.03, 0.012), (0.03, 0.014), (0.042, 0.016), (0.046, 0.085),
            (0.042, 0.085), (0.038, 0.02), (0.0, 0.02)]
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for a, b in zip(vs, vs[1:]): bm.edges.new((a, b))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=16, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    o = obj_from_bm(bm, name, w)
    o.modifiers.new('h', 'SKIN') if False else None
    bm = bmesh.new(); g = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.04, radius2=0.04, depth=0.002)
    bmesh.ops.translate(bm, vec=(0, 0, 0.07), verts=g['verts'])
    c = obj_from_bm(bm, name + '_coffee', cof); c.parent = o
    # handle: a small torus half
    bpy.ops.mesh.primitive_torus_add(major_radius=0.019, minor_radius=0.005, major_segments=12, minor_segments=6,
                                     location=(0.046, 0, 0.052), rotation=(math.pi / 2, 0, 0))
    h = bpy.context.active_object; h.name = name + '_handle'; h.data.materials.append(w); h.parent = o
    return o, [o, c, h]

def make_phone(name='PHONE'):
    """smartphone 15 x 7.2 x 0.8 cm, rounded black case, BLANK dark glass front (no logo)."""
    case = mat('phone_case', (0.07, 0.07, 0.08), rough=0.4, spec=0.5); glass = mat('phone_glass', (0.01, 0.012, 0.02), rough=0.08, spec=0.9)
    o = _box(name, (0.072, 0.15, 0.008), (0, 0, 0.004), case, 0.003)
    _box(name + '_glass', (0.066, 0.142, 0.0008), (0, 0, 0.0082), glass, 0.0003, o)
    return o, [o, o.children[0]]

def make_cap(name='CAP', color=(0.32, 0.26, 0.2)):
    """tweed flat cap: soft crown 22 x 19 cm, 7 cm high, sloping toward a stiff 5 cm brim at the front (+X), button on top."""
    m = mat('cap_tweed', color, rough=0.95, img=noise_image('cap_tweed', color, 0.05, 32, 12))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=1.0)
    for v in bm.verts:
        z = max(0.0, v.co.z)
        v.co = Vector((v.co.x * 0.11, v.co.y * 0.095, z * (0.07 - 0.025 * max(0.0, v.co.x))))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z < 1e-6 for v in f.verts)], context='FACES')   # open underneath: a real hollow cap
    o = obj_from_bm(bm, name, m); sd = o.modifiers.new('shell', 'SOLIDIFY'); sd.thickness = 0.004; sd.offset = -1.0
    bm = bmesh.new(); vs = []
    for i in range(13):
        a = math.radians(-80 + i * 160 / 12)
        vs.append((0.11 * math.cos(a) * 0.98, 0.095 * math.sin(a)))
    outer = [(x + 0.05 * math.cos(math.atan2(y, x)) ** 2, y * 0.92) for x, y in vs]
    V = [bm.verts.new((x, y, 0.004)) for x, y in vs] + [bm.verts.new((x, y, -0.006)) for x, y in reversed(outer)]
    bm.faces.new(V); bmesh.ops.triangulate(bm, faces=bm.faces[:])
    b = _flat(obj_from_bm(bm, name + '_brim', m)); b.parent = o
    b.modifiers.new('t', 'SOLIDIFY').thickness = 0.004
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=4, radius=0.008)
    btn = obj_from_bm(bm, name + '_button', m); btn.parent = o; btn.location = (-0.01, 0, 0.068)
    return o, [o, b, btn]

def make_can(name='CAN', color=(0.72, 0.1, 0.08)):
    """a 330 ml soda can (6.6 cm x 12.2 cm): lathed profile with the tapered neck, rim and domed base;
    plain red with a silver band, no print."""
    prof = [(0.0, 0.002), (0.022, 0.0), (0.030, 0.004), (0.033, 0.012), (0.033, 0.105), (0.027, 0.117),
            (0.0265, 0.1215), (0.0255, 0.1222), (0.0245, 0.119), (0.0, 0.119)]
    bm = bmesh.new(); seg = 24; rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in prof])
    uv = bm.loops.layers.uv.new()
    for i in range(seg):
        r0, r1 = rings[i], rings[(i + 1) % seg]
        for k in range(len(prof) - 1):
            f = bm.faces.new((r0[k], r1[k], r1[k + 1], r0[k + 1]))
            for l in f.loops: l[uv].uv = (i / seg, l.vert.co.z / 0.122)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    from PIL import Image, ImageDraw
    path = '/tmp/claude-0/can_tex.png'
    im = Image.new('RGB', (32, 64), tuple(int(c * 255) for c in color)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 31, 7), fill=(200, 200, 205)); d.rectangle((0, 54, 31, 63), fill=(200, 200, 205)); d.rectangle((0, 30, 31, 34), fill=(235, 235, 235))
    im = im.transpose(Image.FLIP_TOP_BOTTOM); im.save(path)
    m = mat('can_' + name, color, rough=0.3, spec=0.8, img=bpy.data.images.load(path, check_existing=True))
    o = obj_from_bm(bm, name, m)
    for p in o.data.polygons: p.use_smooth = True
    return o, [o]
