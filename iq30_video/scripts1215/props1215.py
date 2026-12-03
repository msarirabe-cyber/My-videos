"""iq30 scenes 12-15 small props built in code (real shapes and sizes, PS1-textured, no text anywhere).
traffic-cone hat, TV remote (with tooth marks), toaster, banana, glazed donut, fishing rod, control console with
blinking button lights (blank), wall light switch, magnifying glass, bread loaf, table lamp with cord + plug,
glow sticks, candle, blank snack bags, sandwich, fridge (door opens), park bench, wooden power pole + wires,
street lamp (light switches off), kiosk counter. Trash can / toothbrush / blob come from scripts/build.py,
the toe-fungus salad from scripts68/toeprops.py (baked by make_salad.py)."""
import bpy, bmesh, math, random, os, sys
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/../scripts')
from build import mat, noise_image, obj_from_bm
from build34 import _bev_box

def _flat(o, smooth=False):
    for p in o.data.polygons: p.use_smooth = smooth
    return o

def _box(name, size, loc, m, bevel=0.004, parent=None, segs=1):
    bm = _bev_box(size, bevel, segs); bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    o = _flat(obj_from_bm(bm, name, m))
    if parent: o.parent = parent
    return o

def _lathe(name, prof, m, steps=20, parent=None, smooth=True):
    bm = bmesh.new(); vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for a, b in zip(vs, vs[1:]): bm.edges.new((a, b))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=steps, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    o = _flat(obj_from_bm(bm, name, m), smooth)
    if parent: o.parent = parent
    return o

def _cyl(name, r, depth, m, loc=(0, 0, 0), rot=(0, 0, 0), seg=12, r2=None, parent=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    o = _flat(obj_from_bm(bm, name, m)); o.location = loc; o.rotation_euler = rot
    if parent: o.parent = parent
    return o

def _root(name):
    r = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(r); return r

def _tube(name, pts, radius, m, seg=8, parent=None, taper=None):
    """swept round tube through pts (list of Vector)."""
    bm = bmesh.new(); rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = t.orthogonal().normalized(); b = t.cross(a)
        r = radius * (taper[i] if taper else 1.0)
        rings.append([bm.verts.new(p + (a * math.cos(k * 2 * math.pi / seg) + b * math.sin(k * 2 * math.pi / seg)) * r) for k in range(seg)])
    for A, B in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    o = _flat(obj_from_bm(bm, name, m), True)
    if parent: o.parent = parent
    return o

# ---------------------------------------------------------------- the cone-hat man's hat
def make_cone_hat(name='CONEHAT', height=0.46, base=0.30):
    """real traffic cone (46 cm, 30 cm square rubber base), orange PVC with two white reflective bands.
    Hollow: the inner opening at the bottom is 17 cm wide (sits ON the crown of the head). Origin = centre of the
    bottom of the cone body (where it rests on the head), +Z up."""
    org = mat('cone_orange', (0.95, 0.30, 0.03), rough=0.45, spec=0.4)
    wht = mat('cone_white', (0.92, 0.92, 0.9), rough=0.3, spec=0.6)
    blk = mat('cone_base', (0.08, 0.08, 0.08), rough=0.8)
    root = _root(name)
    r0, r1 = 0.115, 0.03
    def rz(z): return r0 + (r1 - r0) * z / height
    prof = [(rz(0) - 0.006, 0.0), (rz(0), 0.0)] + [(rz(z), z) for z in np.linspace(0.02, height, 8)] + [(0.0, height)]
    parts = [_lathe(name + '_body', prof, org, 24, root)]
    for z0, z1 in ((0.16, 0.22), (0.28, 0.32)):
        parts.append(_lathe(name + '_band%d' % z0, [(rz(z0) + 0.002, z0), (rz(z1) + 0.002, z1)], wht, 24, root))
    # square base with a round hole (rests on the head too: the hole fits the crown)
    bm = _bev_box((base, base, 0.025), 0.01, 2); bmesh.ops.translate(bm, vec=(0, 0, 0.0125), verts=bm.verts)
    b = _flat(obj_from_bm(bm, name + '_base', blk)); b.parent = root
    bl = b.modifiers.new('hole', 'BOOLEAN'); hole = _cyl(name + '_hole', 0.085, 0.1, blk); bl.object = hole; hole.hide_render = True; hole.hide_viewport = True
    hole.parent = root
    bpy.context.view_layer.update()
    parts.append(b)
    return root, parts

# ---------------------------------------------------------------- living room
def make_remote(name='REMOTE', bitten=False):
    """TV remote 17.5 x 4.6 x 2.2 cm, dark plastic, rubber buttons (no labels). Bitten: a row of tooth notches
    + a chewed, roughened end. Origin = centre, long axis +Y."""
    body = mat('rem_body', (0.07, 0.07, 0.08), rough=0.4, spec=0.4)
    btn = mat('rem_btn', (0.35, 0.36, 0.4), rough=0.7); red = mat('rem_red', (0.6, 0.06, 0.05), rough=0.6)
    bm = _bev_box((0.046, 0.175, 0.022), 0.008, 3)
    if bitten:
        for v in bm.verts:
            if v.co.y > 0.07:
                v.co.z *= 0.86; v.co.x *= 0.95 + 0.05 * math.sin(v.co.y * 900)
    root = _flat(obj_from_bm(bm, name, body))
    for i in range(4):
        for j in range(3):
            _cyl(name + '_b%d%d' % (i, j), 0.0045, 0.004, btn, (-0.012 + j * 0.012, -0.03 + i * 0.016, 0.011), parent=root, seg=8)
    _cyl(name + '_pwr', 0.005, 0.004, red, (0.0, 0.065, 0.011), parent=root, seg=8)
    if bitten:   # tooth marks: dark dents across the top end, both faces
        dent = mat('rem_dent', (0.02, 0.02, 0.02), rough=0.9)
        for k in range(7):
            for zz in (0.0095, -0.0095):
                _box(name + '_tooth%d%g' % (k, zz), (0.004, 0.006, 0.0016), (-0.018 + k * 0.006, 0.078, zz), dent, 0.0006, root)
    return root

def make_toaster(name='TOASTER'):
    chrome = mat('toaster_chrome', (0.78, 0.79, 0.8), rough=0.18, spec=0.9)
    black = mat('toaster_black', (0.05, 0.05, 0.05), rough=0.6)
    root = _box(name, (0.28, 0.17, 0.19), (0, 0, 0.095), chrome, 0.03, None, 3)
    for x in (-0.05, 0.05):
        _box(name + '_slot%g' % x, (0.035, 0.13, 0.004), (x, 0, 0.19), black, 0.002, root)
    _box(name + '_lever', (0.02, 0.03, 0.012), (0.145, 0.0, 0.12), black, 0.004, root)
    _box(name + '_feet', (0.26, 0.15, 0.008), (0, 0, 0.004), black, 0.003, root)
    return root

# ---------------------------------------------------------------- power plant / water plant / tower props
def make_banana(name='BANANA'):
    yel = mat('banana_yel', (0.93, 0.78, 0.15), rough=0.5, spec=0.3, img=noise_image('ban_tex', (0.93, 0.78, 0.15), 0.03, 16, 2))
    brn = mat('banana_tip', (0.25, 0.18, 0.08), rough=0.8)
    pts = [Vector((0.0, math.sin(t) * 0.09, (1 - math.cos(t)) * 0.06)) for t in np.linspace(-1.1, 1.1, 12)]
    tap = [0.25, 0.6, 0.85, 0.95, 1, 1, 1, 1, 0.95, 0.85, 0.6, 0.3]
    o = _tube(name, pts, 0.017, yel, 6, taper=tap)
    _cyl(name + '_stem', 0.005, 0.03, brn, pts[0] + Vector((0, -0.012, -0.006)), (math.radians(60), 0, 0), parent=o, seg=6)
    return o

def make_donut(name='DONUT'):
    dough = mat('donut_dough', (0.72, 0.45, 0.2), rough=0.7)
    icing = mat('donut_icing', (0.95, 0.55, 0.7), rough=0.3, spec=0.5)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, segments=1, radius=1)
    bm.free(); bpy.ops.mesh.primitive_torus_add(major_radius=0.042, minor_radius=0.02, major_segments=16, minor_segments=8)
    o = bpy.context.object; o.name = name; o.data.materials.append(dough); o.scale.z = 0.8
    bpy.ops.mesh.primitive_torus_add(major_radius=0.042, minor_radius=0.0205, major_segments=16, minor_segments=8)
    ic = bpy.context.object; ic.name = name + '_icing'; ic.data.materials.append(icing); ic.scale.z = 0.8
    bm = bmesh.new(); bm.from_mesh(ic.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < 0.004], context='FACES')
    for v in bm.verts: v.co.z += 0.0015
    bm.to_mesh(ic.data); bm.free(); ic.parent = o; ic.scale = (1, 1, 1)
    for x in (o, ic): _flat(x, True)
    return o

def make_fishing_rod(name='ROD', length=1.9):
    blank = mat('rod_blank', (0.12, 0.12, 0.14), rough=0.3, spec=0.6); cork = mat('rod_cork', (0.66, 0.5, 0.32), rough=0.85)
    metal = mat('rod_metal', (0.7, 0.7, 0.72), rough=0.25, spec=0.8)
    root = _cyl(name, 0.008, length, blank, (0, length / 2, 0), (math.radians(-90), 0, 0), seg=8, r2=0.0025)
    _cyl(name + '_grip', 0.013, 0.3, cork, (0, 0.16, 0), (math.radians(-90), 0, 0), seg=10, parent=None).parent = root
    root.children[-1].location = (0, 0.15 - length / 2, 0); root.children[-1].rotation_euler = (0, 0, 0)
    reel = _cyl(name + '_reel', 0.03, 0.03, metal, (0.0, 0.33 - length / 2, -0.035), (0, math.radians(90), 0), seg=12)
    reel.parent = root
    return root

def make_console(name='CONSOLE', cols=14, rows=6, width=1.8):
    """control-room console: sloped desk (1.8 x 0.8 m, 0.76 m desk + 1.25 m tall panel) with a grid of square
    push-buttons whose lights blink (emission keyed by blink()); a row of round analogue dials WITHOUT numbers."""
    grey = mat('con_grey', (0.42, 0.45, 0.43), rough=0.5, spec=0.3, img=noise_image('con_g', (0.42, 0.45, 0.43), 0.01, 32, 8))
    dark = mat('con_dark', (0.08, 0.09, 0.09), rough=0.4)
    root = _root(name)
    _box(name + '_desk', (width, 0.8, 0.74), (0, 0, 0.37), grey, 0.012, root)
    _box(name + '_top', (width, 0.8, 0.03), (0, 0, 0.755), dark, 0.006, root)
    pan = _box(name + '_panel', (width, 0.12, 0.95), (0, 0, 0), grey, 0.012, root)
    pan.location = (0, 0.38, 0.76 + 0.47); pan.rotation_euler.x = math.radians(-12)
    btns = []; rnd = random.Random(5)
    cols_rgb = [(1.0, 0.15, 0.1), (0.15, 1.0, 0.2), (1.0, 0.75, 0.1), (0.2, 0.5, 1.0)]
    for i in range(cols):
        for j in range(rows):
            c = cols_rgb[rnd.randrange(4)]
            m = bpy.data.materials.new('btn_%d_%d' % (i, j)); m.use_nodes = True
            b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[x * 0.3 for x in c], 1)
            b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = 3.0
            x = -width / 2 + 0.12 + i * (width - 0.24) / (cols - 1)
            o = _box(name + '_btn%d_%d' % (i, j), (0.06, 0.02, 0.05), (x, -0.07, -0.25 + j * 0.1), m, 0.006, pan)
            btns.append(o)
    for i in range(6):
        d = _cyl(name + '_dial%d' % i, 0.06, 0.02, mat('con_dial', (0.9, 0.9, 0.85), rough=0.4), (-0.75 + i * 0.3, -0.07, 0.37), (math.radians(90), 0, 0), seg=16)
        d.parent = pan
        nd = _box(name + '_needle%d' % i, (0.004, 0.003, 0.05), (0, -0.012, 0.012), dark, 0.0005, d); nd.rotation_euler.y = math.radians(rnd.uniform(-50, 50))
        nd.location = (0, 0.012, 0); nd.rotation_euler = (math.radians(90), 0, 0)
    # big keys on the desk (where the banana mashes)
    for i in range(10):
        m = mat('con_key%d' % (i % 3), [(0.8, 0.1, 0.08), (0.9, 0.85, 0.8), (0.1, 0.5, 0.2)][i % 3], rough=0.4)
        _box(name + '_key%d' % i, (0.07, 0.07, 0.03), (-0.5 + i * 0.11, 0.05, 0.785), m, 0.008, root)
    return root, btns

def blink(btns, f0, f1, seed=0, rate=0.4, all_on=False):
    """every button light on/off at random times (real panel blinking: 2-6 Hz bursts, not every frame)."""
    rnd = random.Random(seed)
    for o in btns:
        m = o.data.materials[0]; s = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
        on = True; f = f0
        while f <= f1:
            s.default_value = 3.0 if (on or all_on) else 0.0; s.keyframe_insert('default_value', frame=f)
            f += rnd.randint(4, 14); on = rnd.random() < 0.6 if not all_on else True
        for fc in m.node_tree.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

def make_swivel_chair(name='CHAIR'):
    blk = mat('ch_black', (0.06, 0.06, 0.07), rough=0.6); met = mat('ch_metal', (0.6, 0.6, 0.62), rough=0.3, spec=0.7)
    root = _root(name)
    for k in range(5):
        a = k * 2 * math.pi / 5
        leg = _box(name + '_leg%d' % k, (0.03, 0.3, 0.03), (math.sin(a) * 0.15, math.cos(a) * 0.15, 0.06), met, 0.008, root); leg.rotation_euler.z = -a
        _cyl(name + '_wheel%d' % k, 0.025, 0.02, blk, (math.sin(a) * 0.29, math.cos(a) * 0.29, 0.025), (0, math.radians(90), -a), seg=10, parent=root)
    _cyl(name + '_post', 0.025, 0.38, met, (0, 0, 0.26), parent=root)
    _box(name + '_seat', (0.48, 0.46, 0.08), (0, 0, 0.47), blk, 0.03, root, 2)
    _box(name + '_back', (0.44, 0.06, 0.52), (0, 0.24, 0.8), blk, 0.03, root, 2)
    _box(name + '_brace', (0.06, 0.04, 0.3), (0, 0.23, 0.55), met, 0.01, root)
    return root

# ---------------------------------------------------------------- scene 13 living room
def make_switch(name='SWITCH'):
    """wall light switch: 7 x 11.5 cm cream plate (blank), toggle that flips up/down (rotate _toggle about X)."""
    cream = mat('sw_cream', (0.9, 0.88, 0.82), rough=0.35, spec=0.4)
    root = _box(name, (0.07, 0.008, 0.115), (0, 0, 0), cream, 0.003, None, 2)
    piv = bpy.data.objects.new(name + '_pivot', None); bpy.context.scene.collection.objects.link(piv); piv.parent = root; piv.location = (0, -0.004, 0)
    t = _box(name + '_toggle', (0.012, 0.018, 0.028), (0, -0.009, 0.006), cream, 0.003, piv)
    return root, piv

def make_magnifier(name='MAGNIFIER'):
    blk = mat('mag_handle', (0.1, 0.07, 0.05), rough=0.5); rim = mat('mag_rim', (0.65, 0.6, 0.45), rough=0.25, spec=0.8)
    glass = mat('mag_glass', (0.85, 0.9, 0.95), rough=0.02, spec=0.9, alpha=0.25)
    root = _cyl(name, 0.012, 0.12, blk, (0, 0, -0.06), seg=10)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.045, minor_radius=0.004, major_segments=20, minor_segments=6, location=(0, 0, 0.051), rotation=(math.radians(90), 0, 0))
    t = bpy.context.object; t.name = name + '_rim'; t.data.materials.append(rim); t.parent = root
    l = _cyl(name + '_lens', 0.044, 0.004, glass, (0, 0, 0.051), (math.radians(90), 0, 0), seg=20); l.parent = root
    for o in (t,): _flat(o, True)
    return root

def make_bread(name='BREAD'):
    crust = mat('bread_crust', (0.62, 0.38, 0.15), rough=0.8, img=noise_image('crust', (0.62, 0.38, 0.15), 0.05, 16, 9))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co; z = max(z, -0.55)
        v.co = Vector((x * 0.13, y * 0.065, (z + 0.55) * 0.07))
    return _flat(obj_from_bm(bm, name, crust), True)

def make_lamp(name='LAMP'):
    """table lamp 45 cm: weighted base, brass stem, fabric shade, bulb (emission off), cord ending in a 2-pin plug.
    Returns root, plug object (the plug is a separate object so it can be held)."""
    brass = mat('lamp_brass', (0.7, 0.55, 0.25), rough=0.3, spec=0.8); shade = mat('lamp_shade', (0.9, 0.85, 0.72), rough=0.9)
    blk = mat('lamp_cord', (0.06, 0.06, 0.06), rough=0.7); pin = mat('lamp_pin', (0.8, 0.8, 0.82), rough=0.2, spec=0.9)
    root = _lathe(name, [(0.0, 0.0), (0.08, 0.0), (0.085, 0.01), (0.06, 0.03), (0.0, 0.035)], brass, 20)
    _cyl(name + '_stem', 0.008, 0.3, brass, (0, 0, 0.18), parent=root, seg=8)
    _lathe(name + '_shade', [(0.15, 0.25), (0.095, 0.43)], shade, 20, root)
    plug = _box(name + '_plug', (0.035, 0.05, 0.022), (0, 0, 0), blk, 0.005)
    for x in (-0.009, 0.009): _box(name + '_pin%g' % x, (0.0035, 0.018, 0.0015), (x, 0.032, 0), pin, 0.0005, plug)
    return root, plug, blk

def cord(name, pts, m, r=0.004):
    return _tube(name, [Vector(p) for p in pts], r, m, 6)

# ---------------------------------------------------------------- scene 14 night
def make_glowstick(name='GLOW', color=(0.3, 1.0, 0.3)):
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = 6.0
    o = _cyl(name, 0.006, 0.15, m, seg=8)
    L = bpy.data.objects.new(name + '_light', bpy.data.lights.new(name + '_light', 'POINT')); bpy.context.scene.collection.objects.link(L)
    L.data.energy = 6; L.data.color = color; L.data.shadow_soft_size = 0.05; L.parent = o
    return o

def make_candle(name='CANDLE'):
    wax = mat('candle_wax', (0.95, 0.92, 0.85), rough=0.6)
    fl = bpy.data.materials.new('flame'); fl.use_nodes = True; b = fl.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (1.0, 0.6, 0.2, 1); b.inputs['Emission Strength'].default_value = 12
    root = _cyl(name, 0.025, 0.12, wax, (0, 0, 0.06), seg=12)
    bm = bmesh.new(); g = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.008)
    for v in bm.verts: v.co.z *= 2.0 if v.co.z > 0 else 1.0
    f = obj_from_bm(bm, name + '_flame', fl); f.parent = root; f.location = (0, 0, 0.075)
    L = bpy.data.objects.new(name + '_light', bpy.data.lights.new(name + '_light', 'POINT')); bpy.context.scene.collection.objects.link(L)
    L.data.energy = 4; L.data.color = (1.0, 0.65, 0.3); L.parent = root; L.location = (0, 0, 0.09)
    return root

# ---------------------------------------------------------------- scene 12 street
def make_snack_bag(name='SNACK', color=(0.85, 0.2, 0.15)):
    """blank foil chip bag 14 x 20 cm: pillow shape, crimped top/bottom seams, plain colour + a lighter band."""
    m = mat(name + '_foil', color, rough=0.3, spec=0.7)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=6, y_segments=8, size=0.5)
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        v.co = Vector((x * 0.14, 0, y * 0.20))
    top = bm.copy() if False else None
    o = obj_from_bm(bm, name, m)
    s = o.modifiers.new('sol', 'SOLIDIFY'); s.thickness = 0.002
    # puff: displace the centre outward on both sides
    for v in o.data.vertices:
        u = 1 - (abs(v.co.x) / 0.07) ** 2; w = 1 - (abs(v.co.z) / 0.1) ** 2
        v.co.y = 0.022 * max(0, u) * max(0, w)
    o2 = o.copy(); o2.data = o.data.copy(); bpy.context.scene.collection.objects.link(o2); o2.parent = o; o2.scale.y = -1
    _flat(o, True); _flat(o2, True)
    return o

def make_sandwich(name='SANDWICH'):
    bread = mat('sw_bread', (0.9, 0.78, 0.55), rough=0.8); crust = mat('sw_crust', (0.6, 0.38, 0.15), rough=0.85)
    let = mat('sw_lettuce', (0.35, 0.7, 0.2), rough=0.6); ham = mat('sw_ham', (0.85, 0.5, 0.5), rough=0.6)
    root = _box(name, (0.11, 0.11, 0.014), (0, 0, 0.007), bread, 0.008, None, 2)
    _box(name + '_ham', (0.115, 0.112, 0.006), (0, 0, 0.017), ham, 0.003, root)
    _box(name + '_let', (0.12, 0.118, 0.004), (0, 0, 0.022), let, 0.002, root)
    _box(name + '_top', (0.11, 0.11, 0.014), (0, 0, 0.031), bread, 0.008, root, 2)
    return root

def make_fridge(name='FRIDGE', w=0.7, d=0.68, h=1.78):
    """white fridge (bevelled cabinet, freezer + main doors hinged on the LEFT edge, chrome bar handles, lit
    interior with shelves and a few items). Origin = floor centre, front faces -Y. Door pivot = name_door_pivot."""
    wht = mat('fr_white', (0.88, 0.89, 0.9), rough=0.25, spec=0.5); grey = mat('fr_inner', (0.8, 0.82, 0.83), rough=0.4)
    chrome = mat('fr_chrome', (0.75, 0.76, 0.78), rough=0.15, spec=0.9)
    root = _root(name); t = 0.04
    for nm, sz, lc in (('back', (w, t, h), (0, d / 2 - t / 2, h / 2)), ('l', (t, d, h), (-w / 2 + t / 2, 0, h / 2)), ('r', (t, d, h), (w / 2 - t / 2, 0, h / 2)),
                       ('top', (w, d, t), (0, 0, h - t / 2)), ('bot', (w, d, 0.1), (0, 0, 0.05)), ('mid', (w, d, t), (0, 0, 1.25))):
        _box(name + '_' + nm, sz, lc, wht, 0.015, root)
    for z in (0.5, 0.85):
        _box(name + '_shelf%g' % z, (w - 2 * t, d - t, 0.01), (0, 0.0, z), grey, 0.002, root)
    for i, (c, z) in enumerate((((0.9, 0.2, 0.1), 0.6), ((0.95, 0.95, 0.85), 0.6), ((0.3, 0.6, 0.2), 0.95))):
        _cyl(name + '_item%d' % i, 0.04, 0.18, mat(name + '_it%d' % i, c, rough=0.5), (-0.15 + i * 0.15, 0.05, z), parent=root)
    L = bpy.data.objects.new(name + '_light', bpy.data.lights.new(name + '_light', 'POINT')); bpy.context.scene.collection.objects.link(L)
    L.data.energy = 15; L.data.color = (0.9, 0.95, 1.0); L.parent = root; L.location = (0, 0, 1.15)
    piv = bpy.data.objects.new(name + '_door_pivot', None); bpy.context.scene.collection.objects.link(piv); piv.parent = root
    piv.location = (-w / 2, -d / 2, 0)
    _box(name + '_door', (w, 0.05, 1.2), (w / 2, -0.025, 0.06 + 0.6), wht, 0.02, piv, 2)
    _box(name + '_fdoor', (w, 0.05, 0.5), (0, -d / 2 - 0.025, 1.27 + 0.25), wht, 0.02, root, 2)
    _box(name + '_handle', (0.025, 0.04, 0.45), (w - 0.06, -0.07, 0.95), chrome, 0.008, piv)
    return root, piv

def make_bench(name='BENCH', length=1.8):
    """park bench: 5 hardwood slats (seat + back), black cast-iron side frames. Seat top 0.45 m."""
    wood = mat('bench_wood', (0.45, 0.28, 0.14), rough=0.7, img=noise_image('bwood', (0.45, 0.28, 0.14), 0.04, 32, 3))
    iron = mat('bench_iron', (0.06, 0.06, 0.06), rough=0.5, spec=0.4)
    root = _root(name)
    for i in range(3): _box(name + '_seat%d' % i, (length, 0.12, 0.035), (0, -0.14 + i * 0.14, 0.43), wood, 0.008, root)
    for i in range(2):
        s = _box(name + '_back%d' % i, (length, 0.11, 0.03), (0, 0.27, 0.6 + i * 0.15), wood, 0.008, root); s.rotation_euler.x = math.radians(-12)
    for x in (-length / 2 + 0.12, length / 2 - 0.12):
        _box(name + '_legf%g' % x, (0.05, 0.05, 0.43), (x, -0.2, 0.215), iron, 0.01, root)
        _box(name + '_legb%g' % x, (0.05, 0.05, 0.85), (x, 0.24, 0.425), iron, 0.01, root)
        _box(name + '_rail%g' % x, (0.05, 0.5, 0.04), (x, 0.02, 0.4), iron, 0.01, root)
        _box(name + '_arm%g' % x, (0.06, 0.48, 0.04), (x, 0.0, 0.64), iron, 0.012, root)
        _box(name + '_armpost%g' % x, (0.04, 0.04, 0.22), (x, -0.2, 0.54), iron, 0.01, root)
    return root

def make_pole(name='POLE', h=9.0):
    wood = mat('pole_wood', (0.32, 0.24, 0.16), rough=0.9, img=noise_image('polew', (0.32, 0.24, 0.16), 0.04, 32, 6))
    ins = mat('pole_ins', (0.5, 0.65, 0.55), rough=0.3, spec=0.6)
    root = _cyl(name, 0.14, h, wood, (0, 0, h / 2), seg=10, r2=0.11)
    _box(name + '_arm', (2.4, 0.1, 0.1), (0, 0, h / 2 - 0.5), wood, 0.01, root)
    for x in (-1.0, -0.35, 0.35, 1.0): _cyl(name + '_ins%g' % x, 0.035, 0.12, ins, (x, 0, h / 2 - 0.39), parent=root, seg=8)
    return root

def wire(name, a, b, sag=0.6, r=0.012):
    m = mat('wire_black', (0.04, 0.04, 0.04), rough=0.5)
    pts = [Vector(a).lerp(Vector(b), t) - Vector((0, 0, sag * 4 * t * (1 - t))) for t in np.linspace(0, 1, 24)]
    return _tube(name, pts, r, m, 6)

def make_street_lamp(name='LAMPPOST', h=5.5):
    """steel street lamp, arm + cobra head, glowing lens (emission strength keyed by lamp_off)."""
    steel = mat('lp_steel', (0.32, 0.34, 0.36), rough=0.4, spec=0.5)
    lens = bpy.data.materials.new(name + '_lens'); lens.use_nodes = True; b = lens.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (1, 0.85, 0.6, 1); b.inputs['Emission Color'].default_value = (1, 0.78, 0.45, 1); b.inputs['Emission Strength'].default_value = 8
    root = _cyl(name, 0.07, h, steel, (0, 0, h / 2), seg=10, r2=0.05)
    _box(name + '_arm', (0.06, 1.2, 0.06), (0, -0.55, h - 0.05), steel, 0.01, root)
    _box(name + '_head', (0.28, 0.55, 0.14), (0, -1.15, h - 0.08), steel, 0.04, root, 2)
    _box(name + '_lens', (0.22, 0.45, 0.02), (0, -1.15, h - 0.155), lens, 0.008, root)
    L = bpy.data.objects.new(name + '_light', bpy.data.lights.new(name + '_light', 'SPOT')); bpy.context.scene.collection.objects.link(L)
    L.data.energy = 300; L.data.color = (1, 0.75, 0.45); L.data.spot_size = math.radians(110); L.parent = root; L.location = (0, -1.15, h - 0.2)
    return root, lens, L

def light_off(mat_or_list, lights, f_off, flicker=True, base=8.0, energy=300.0):
    """the light dies at f_off with a tiny flicker (on-off-on-off over 5 frames)."""
    seq = [(f_off - 6, 1), (f_off - 4, 0.15), (f_off - 3, 1), (f_off - 1, 0.3), (f_off, 0)] if flicker else [(f_off - 1, 1), (f_off, 0)]
    mats = mat_or_list if isinstance(mat_or_list, list) else [mat_or_list]
    for m in mats:
        s = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
        for f, k in seq: s.default_value = base * k; s.keyframe_insert('default_value', frame=f)
        for fc in m.node_tree.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    for L in lights:
        for f, k in seq: L.data.energy = energy * k; L.data.keyframe_insert('energy', frame=f)
        for fc in L.data.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

def make_kiosk(name='KIOSK', w=1.6):
    """street kiosk counter (raccoon cashier): wooden counter 1.6 x 0.6 x 1.0 m with a striped awning on posts,
    a till box (blank screen) and a few blank snack bags on the counter."""
    wood = mat('ki_wood', (0.5, 0.33, 0.18), rough=0.7, img=noise_image('kiw', (0.5, 0.33, 0.18), 0.03, 32, 12))
    top = mat('ki_top', (0.75, 0.72, 0.66), rough=0.5); red = mat('ki_red', (0.75, 0.12, 0.1), rough=0.7); wh = mat('ki_wh', (0.92, 0.9, 0.85), rough=0.7)
    root = _root(name)
    _box(name + '_body', (w, 0.6, 0.97), (0, 0, 0.485), wood, 0.012, root)
    _box(name + '_top', (w + 0.06, 0.66, 0.04), (0, 0, 0.99), top, 0.008, root)
    for x in (-w / 2 + 0.04, w / 2 - 0.04):
        _box(name + '_post%g' % x, (0.06, 0.06, 1.3), (x, 0.25, 1.65), wood, 0.01, root)
    for i in range(8):
        a = _box(name + '_awn%d' % i, (w / 8 + 0.002, 0.9, 0.02), (-w / 2 + w / 16 + i * w / 8, -0.1, 2.33), red if i % 2 == 0 else wh, 0.004, root)
        a.rotation_euler.x = math.radians(14)
    till = _box(name + '_till', (0.3, 0.25, 0.12), (0.45, 0.05, 1.07), mat('ki_till', (0.15, 0.15, 0.17), rough=0.4), 0.01, root)
    _box(name + '_screen', (0.2, 0.02, 0.12), (0.45, 0.0, 1.2), mat('ki_scr', (0.02, 0.03, 0.04), rough=0.1, spec=0.8), 0.004, root)
    return root
