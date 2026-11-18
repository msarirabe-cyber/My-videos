"""Everything built in code: factory hall + exterior, conveyor, boxes, robot arms,
the high-tech scale, the cheap fan, office, bathroom, letters desk."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Euler
from prep import mat

TEX = os.environ.get('TP_TEX', '')
FPS = 30
BELT_Z = 0.85          # top of belt
BELT_W = 0.70
BELT_V = 1.2           # m/s
BOX = (0.40, 0.22, 0.15)
SPACING = 1.4
BELT_X0, BELT_X1 = -23.0, 23.0
FAN_X = 3.6
SCALE_X = 6.3
OFFICE = Vector((300, 0, 0))
BATH = Vector((400, 0, 0))
LETTERS = Vector((500, 0, 0))


def col(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def link(o, c):
    for cc in o.users_collection:
        cc.objects.unlink(o)
    c.objects.link(o)
    return o


def img(name):
    p = os.path.join(TEX, name + '.png')
    return bpy.data.images.load(p, check_existing=True)


def tex_mat(name, image, rough=0.5, proj='FLAT', scale=(1, 1, 1), emit=0.0, metal=0.0, coords='UV', extension='REPEAT'):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(image); t.projection = proj; t.extension = extension
    if proj == 'BOX':
        t.projection_blend = 0.05
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = scale
    nt.links.new(tc.outputs[coords], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
    nt.links.new(t.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        nt.links.new(t.outputs[0], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit
    m['mapping'] = mp.name
    return m


def cube(name, size, loc, m, c, rot=(0, 0, 0), bevel=0.0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    if m:
        me.materials.append(m)
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 2
    uv_cube(me)
    return o


def uv_cube(me):
    me.uv_layers.new(name='UVMap')
    bm = bmesh.new(); bm.from_mesh(me)
    bm.normal_update()
    uv = bm.loops.layers.uv.active
    mn = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
    mx = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
    sz = mx - mn
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][ax]
        for l in f.loops:
            u = (l.vert.co[a] - mn[a]) / (sz[a] or 1)
            w = (l.vert.co[b] - mn[b]) / (sz[b] or 1)
            if (ax == 0 and n[0] > 0) or (ax == 1 and n[1] < 0):
                u = 1 - u
            l[uv].uv = (u, w)
    bm.to_mesh(me); bm.free()


def cyl(name, r, depth, loc, m, c, rot=(0, 0, 0), verts=24):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=depth)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = len(p.vertices) == 4
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    if m:
        me.materials.append(m)
    return o


def sphere(name, r, loc, m, c, seg=24):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me); c.objects.link(o); o.location = loc
    if m:
        me.materials.append(m)
    return o


def plane(name, w, h, loc, m, c, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    for i, co in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = co
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    if m:
        me.materials.append(m)
    return o


def key_vis(o, ranges, total=1500):
    """ranges: list of (f0, f1) frames where visible."""
    def setv(f, v):
        o.hide_render = not v; o.hide_viewport = not v
        o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
    setv(0, False)
    for f0, f1 in ranges:
        setv(f0, True); setv(f1, False)
    for o2 in o.children_recursive:
        pass


def lin(o):
    if o.animation_data and o.animation_data.action:
        for fc in fcurves(o.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = 'LINEAR'
            fc.extrapolation = 'LINEAR'


def fcurves(action):
    if hasattr(action, 'fcurves') and len(getattr(action, 'fcurves', [])):
        return action.fcurves
    out = []
    for layer in getattr(action, 'layers', []):
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


# ============================================================ MATERIALS
def M():
    return dict(
        steel=mat('steel', (0.62, 0.64, 0.66), 0.28, 0.9),
        chrome=mat('chrome', (0.9, 0.92, 0.95), 0.08, 1.0),
        dark=mat('darkmetal', (0.06, 0.06, 0.07), 0.45, 0.6),
        rubber=mat('rubber', (0.03, 0.03, 0.035), 0.8),
        teal=mat('teal', (0.0, 0.42, 0.40), 0.35),
        white=mat('whiteplastic', (0.85, 0.87, 0.88), 0.3),
        orange=mat('robot_orange', (0.95, 0.35, 0.03), 0.35),
        yellow=mat('safety_yellow', (0.95, 0.7, 0.02), 0.45),
        wall=mat('wall', (0.55, 0.60, 0.62), 0.85),
        red_led=mat('red_led', (1, 0.05, 0.02), 0.3, emit=(1, 0.05, 0.02), emit_str=6),
        green_led=mat('green_led', (0.1, 1, 0.3), 0.3, emit=(0.1, 1, 0.3), emit_str=5),
        blue_led=mat('blue_led', (0.1, 0.6, 1), 0.3, emit=(0.1, 0.6, 1), emit_str=5),
        lamp=mat('lamp', (1, 1, 1), 0.3, emit=(1, 0.97, 0.92), emit_str=12),
        glass=mat('glass', (0.85, 0.95, 1.0), 0.03, alpha=0.18),
        wood=mat('wood', (0.36, 0.22, 0.12), 0.5),
        cardboard=mat('cardboard', (0.62, 0.45, 0.28), 0.85),
        laser=mat('laser', (1, 0.0, 0.0), 0.3, emit=(1, 0.02, 0.0), emit_str=40, alpha=0.8),
        black=mat('black', (0.01, 0.01, 0.012), 0.4),
        blue_fan=mat('fan_blue', (0.15, 0.45, 0.85), 0.35),
    )


# ============================================================ FACTORY
def build_factory(nframes):
    C = col('factory'); m = M()
    rnd = random.Random(7)
    # floor
    fl = plane('floor', 60, 30, (0, 0, 0), tex_mat('concrete', 'concrete', 0.3, scale=(8, 4, 1)), C)
    fl.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_node.image.colorspace_settings.name = 'sRGB'
    # walls (inside the building shell)
    for nm, sz, loc in (('wall_n', (60, 0.3, 10), (0, 12.2, 5)), ('wall_s', (60, 0.3, 10), (0, -12.2, 5)),
                        ('wall_e', (0.3, 24.4, 10), (24.2, 0, 5)), ('wall_w', (0.3, 24.4, 10), (-24.2, 0, 5))):
        cube(nm, sz, loc, m['wall'], C)
    # teal stripe along walls
    cube('stripe_n', (48, 0.05, 0.6), (0, 12.03, 1.0), m['teal'], C)
    cube('stripe_s', (48, 0.05, 0.6), (0, -12.03, 1.0), m['teal'], C)
    ban = tex_mat('banner', 'banner', 0.6)
    plane('banner1', 6, 3, (-6, 12.0, 5.5), ban, C, rot=(math.radians(90), 0, 0))
    plane('banner2', 6, 3, (10, 12.0, 5.5), ban, C, rot=(math.radians(90), 0, 0))
    plane('banner3', 6, 3, (2, -12.0, 5.5), ban, C, rot=(math.radians(90), 0, math.radians(180)))
    # roof (interior ceiling) with skylight opening over x in [-4,4], y in [-4,4]
    roof_m = mat('roof', (0.55, 0.58, 0.6), 0.7)
    cube('roof_a', (20.4, 24.4, 0.4), (-14.0, 0, 10.2), roof_m, C)
    cube('roof_b', (20.4, 24.4, 0.4), (14.0, 0, 10.2), roof_m, C)
    cube('roof_c', (7.6, 8.2, 0.4), (0, 8.1, 10.2), roof_m, C)
    cube('roof_d', (7.6, 8.2, 0.4), (0, -8.1, 10.2), roof_m, C)
    # trusses and lamps
    for x in range(-22, 23, 4):
        cube(f'truss{x}', (0.25, 24, 0.4), (x, 0, 9.6), m['dark'], C)
    for x in range(-20, 21, 8):
        for y in (-6, 6):
            cube(f'lampbox{x}_{y}', (3.0, 0.5, 0.12), (x, y, 9.3), m['lamp'], C)
    # columns
    for x in range(-20, 21, 10):
        for y in (-8, 8):
            cube(f'col{x}_{y}', (0.5, 0.5, 10), (x, y, 5), m['yellow'], C)
    # floor safety lines
    hz = tex_mat('hazard', 'hazard', 0.6)
    for y in (-1.15, 1.15):
        o = plane(f'safety{y}', 46, 0.12, (0, y, 0.002), mat('lineyellow', (0.95, 0.75, 0.0), 0.5), C)
    # shelves / pallets / drums for clutter
    for i, x in enumerate(range(-20, 21, 6)):
        for sx in (-1.6, 1.6):
            for sy in (-0.45, 0.45):
                cube(f'shelfpost{i}{sx}{sy}', (0.08, 0.08, 3.3), (x + sx, 10.6 + sy, 1.65), m['orange'], C)
        for j in range(4):
            cube(f'shelfboard{i}_{j}', (3.3, 1.0, 0.05), (x, 10.6, 0.02 + j * 1.05), m['steel'], C)
        for j in range(3):
            for k in range(4):
                cube(f'crate{i}_{j}_{k}', (0.7, 0.8, 0.6), (x - 1.15 + k * 0.77, 10.6, 0.35 + j * 1.05),
                     tex_mat('crate', 'box_side', 0.8, proj='BOX', coords='Object', scale=(1.3, 1.3, 1.3)), C)
    for i in range(6):
        x = -18 + i * 7 + rnd.uniform(-1, 1)
        cube(f'pallet{i}', (1.2, 1.0, 0.15), (x, -9.5, 0.075), m['wood'], C)
        for j in range(2):
            cyl(f'drum{i}_{j}', 0.3, 0.9, (x - 0.3 + j * 0.6, -9.5, 0.6), m['teal'] if j else m['white'], C)
    belt = build_belt(C, m, nframes)
    boxes = build_boxes(C, m, nframes)
    robots = build_robots(C, m, nframes)
    scale = build_scale(C, m)
    fan = build_fan(C, m)
    pile = build_pile(C, m)
    stairs = build_stairs(C, m)
    ext = build_exterior(m)
    return dict(boxes=boxes, robots=robots, scale=scale, fan=fan, pile=pile, stairs=stairs, ext=ext)


def build_belt(C, m, nframes):
    L = BELT_X1 - BELT_X0
    cx = (BELT_X0 + BELT_X1) / 2
    bm_ = tex_mat('belt', 'belt', 0.7, scale=(L / 0.8, 1, 1))
    top = plane('belt_top', L, BELT_W, (cx, 0, BELT_Z), bm_, C)
    mp = bm_.node_tree.nodes[bm_['mapping']]
    # UV scroll: one texture repeat = 0.8 m
    mp.inputs['Location'].default_value[0] = 0
    mp.inputs['Location'].keyframe_insert('default_value', index=0, frame=0)
    mp.inputs['Location'].default_value[0] = -BELT_V * (nframes / FPS) / L
    mp.inputs['Location'].keyframe_insert('default_value', index=0, frame=nframes)
    for fc in fcurves(bm_.node_tree.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
    # side rails
    for y in (-BELT_W / 2 - 0.04, BELT_W / 2 + 0.04):
        cube(f'rail{y}', (L, 0.06, 0.16), (cx, y, BELT_Z - 0.05), m['steel'], C, bevel=0.01)
    cube('belt_body', (L, BELT_W, 0.10), (cx, 0, BELT_Z - 0.06), m['dark'], C)
    # rollers visible below the belt + legs
    rl = []
    for i, x in enumerate([BELT_X0 + 0.2 + k * 0.5 for k in range(int(L / 0.5))]):
        r = cyl(f'roller{i}', 0.045, BELT_W, (x, 0, BELT_Z - 0.16), m['chrome'], C, rot=(math.radians(90), 0, 0), verts=12)
        rl.append(r)
    for x in [BELT_X0 + 0.5 + k * 2.0 for k in range(int(L / 2.0) + 1)]:
        for y in (-BELT_W / 2, BELT_W / 2):
            cube(f'leg{x}_{y}', (0.06, 0.06, BELT_Z - 0.2), (x, y, (BELT_Z - 0.2) / 2), m['steel'], C)
        cube(f'brace{x}', (0.05, BELT_W, 0.05), (x, 0, 0.3), m['steel'], C)
    # roller spin (keyframed, linear)
    ang = BELT_V * (nframes / FPS) / 0.045
    for r in rl:
        r.rotation_mode = 'XYZ'
        r.keyframe_insert('rotation_euler', index=1, frame=0)
        r.rotation_euler[1] = ang
        r.keyframe_insert('rotation_euler', index=1, frame=nframes)
        lin(r)
    # sealer arch at x=-2.5 (closes flaps)
    for y in (-0.55, 0.55):
        cube(f'sealer_post{y}', (0.12, 0.12, 1.5), (-2.5, y, 0.75), m['teal'], C)
    cube('sealer_top', (0.5, 1.25, 0.25), (-2.5, 0, 1.55), m['white'], C, bevel=0.03)
    return top


# ---------------------------------------------------------------- boxes
def box_mesh(name, m_side):
    """Open-top box (walls + bottom) with UVs."""
    bx, by, bz = BOX
    me = bpy.data.meshes.new(name)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * bx, v.co.y * by, v.co.z * bz + bz / 2))
    top = [f for f in bm.faces if f.normal.z > 0.9]
    bmesh.ops.delete(bm, geom=top, context='FACES_ONLY')
    bm.to_mesh(me); bm.free()
    uv_cube(me)
    me.materials.append(m_side)
    return me


def flap_mesh(name, m_side, w, d):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, d, 0), (-w / 2, d, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    for i, co in enumerate(((0, 0), (1, 0), (1, 0.3), (0, 0.3))):
        uv.data[i].uv = co
    me.materials.append(m_side)
    return me


EMPTY_BOX_TIMES = {}  # filled by build_boxes: role -> box index


def box_x(i, t):
    return BOX_X0[i] + BELT_V * t


BOX_X0 = []
BOXES = []


def build_boxes(C, m, nframes):
    """Boxes ride the belt for the whole film. Positions are analytic: x = x0 + v t.
    Returns list of dicts with objects and roles."""
    side = tex_mat('boxprint', 'box_side', 0.6)
    side['bsdf_sss'] = 0
    T = nframes / FPS
    me = box_mesh('box_mesh', side)
    fw = flap_mesh('flap_mesh', side, BOX[0], BOX[1] / 2)
    n = int((BELT_X1 - BELT_X0 + BELT_V * T) / SPACING) + 2
    for i in range(n):
        x0 = BELT_X1 - i * SPACING
        BOX_X0.append(x0)
        o = bpy.data.objects.new(f'box{i:03d}', me); C.objects.link(o)
        o.location = (x0, 0, BELT_Z)
        o.keyframe_insert('location', index=0, frame=0)
        o.location.x = x0 + BELT_V * T
        o.keyframe_insert('location', index=0, frame=nframes)
        lin(o)
        flaps = []
        for s in (-1, 1):
            f = bpy.data.objects.new(f'box{i:03d}_flap{s}', fw); C.objects.link(f)
            f.parent = o
            f.location = (0, s * BOX[1] / 2, BOX[2])
            f.rotation_euler = (0, 0, 0 if s > 0 else math.pi)
            flaps.append(f)
        tube = None
        BOXES.append(dict(obj=o, flaps=flaps, tube=tube, empty=False, x0=x0))
    return BOXES


def set_flaps(b, f_close_start, f_close_end, open_ang=math.radians(-100)):
    """Flaps open (rotated outward) until the sealer, then fold closed."""
    for k, fl in enumerate(b['flaps']):
        fl.rotation_mode = 'XYZ'
        fl.rotation_euler[0] = open_ang
        fl.keyframe_insert('rotation_euler', index=0, frame=f_close_start)
        fl.rotation_euler[0] = 0.0
        fl.keyframe_insert('rotation_euler', index=0, frame=f_close_end)


# ---------------------------------------------------------------- robots
ROBOTS = []


def build_robots(C, m, nframes):
    tube_m = tex_mat('tube', 'tube', 0.25)
    for k, (xb, yb) in enumerate(((-7.0, 0.95), (-5.6, -0.95))):
        base = cyl(f'rb{k}_base', 0.22, 0.25, (xb, yb, 0.125), m['dark'], C)
        ped = cyl(f'rb{k}_ped', 0.14, 0.9, (xb, yb, 0.7), m['orange'], C)
        turret = bpy.data.objects.new(f'rb{k}_turret', None); C.objects.link(turret)
        turret.location = (xb, yb, 1.2)
        cyl(f'rb{k}_tbody', 0.16, 0.22, (0, 0, 0), m['orange'], C).parent = turret
        sh = bpy.data.objects.new(f'rb{k}_shoulder', None); C.objects.link(sh); sh.parent = turret
        sh.location = (0, 0, 0.1)
        u = cube(f'rb{k}_upper', (0.12, 0.12, 0.6), (0, 0, 0.3), m['orange'], C, bevel=0.03); u.parent = sh
        j = sphere(f'rb{k}_joint1', 0.09, (0, 0, 0), m['dark'], C); j.parent = sh
        el = bpy.data.objects.new(f'rb{k}_elbow', None); C.objects.link(el); el.parent = sh; el.location = (0, 0, 0.6)
        j2 = sphere(f'rb{k}_joint2', 0.08, (0, 0, 0), m['dark'], C); j2.parent = el
        f = cube(f'rb{k}_fore', (0.09, 0.09, 0.5), (0, 0, 0.25), m['white'], C, bevel=0.02); f.parent = el
        wr = bpy.data.objects.new(f'rb{k}_wrist', None); C.objects.link(wr); wr.parent = el; wr.location = (0, 0, 0.5)
        g = cyl(f'rb{k}_grip', 0.06, 0.08, (0, 0, 0.04), m['dark'], C); g.parent = wr
        fingers = []
        for s in (-1, 1):
            fg = cube(f'rb{k}_finger{s}', (0.02, 0.03, 0.09), (s * 0.04, 0, 0.12), m['steel'], C); fg.parent = wr
            fingers.append(fg)
        # feeder tray with tubes
        tray = cube(f'tray{k}', (0.6, 0.35, 0.06), (xb, yb + (0.45 if yb > 0 else -0.45), 0.95), m['steel'], C)
        cube(f'tray{k}_stand', (0.5, 0.3, 0.92), (xb, yb + (0.45 if yb > 0 else -0.45), 0.46), m['dark'], C)
        for t in range(8):
            tb = cyl(f'tray{k}_tube{t}', 0.025, 0.18, (xb - 0.24 + t * 0.065, yb + (0.45 if yb > 0 else -0.45), 1.0),
                     tube_m, C, rot=(math.radians(90), 0, 0), verts=12)
        ROBOTS.append(dict(turret=turret, sh=sh, el=el, wr=wr, base=(xb, yb), fingers=fingers,
                           tray=Vector((xb, yb + (0.45 if yb > 0 else -0.45), 1.04))))
    return ROBOTS


def robot_ik(r, target):
    """Point turret at target, 2-link planar IK (upper 0.6, fore 0.5 + 0.17 gripper)."""
    tb = Vector((r['base'][0], r['base'][1], 1.3))
    d = target - tb
    yaw = math.atan2(d.y, d.x)
    horiz = math.hypot(d.x, d.y)
    vert = d.z + 0.17  # gripper hangs down 0.17
    L1, L2 = 0.6, 0.5
    dist = max(0.15, min(L1 + L2 - 1e-3, math.hypot(horiz, vert)))
    a = math.atan2(vert, horiz)
    cb = (L1 * L1 + dist * dist - L2 * L2) / (2 * L1 * dist)
    b = math.acos(max(-1, min(1, cb)))
    th1 = a + b                       # elbow up
    ce = (L1 * L1 + L2 * L2 - dist * dist) / (2 * L1 * L2)
    th2 = math.pi - math.acos(max(-1, min(1, ce)))
    return yaw, th1, th2


def animate_robots(nframes, empty_idx):
    """Each robot handles alternate boxes. Returns tube objects placed in boxes."""
    empties = set(empty_idx) if isinstance(empty_idx, (list, tuple, set)) else {empty_idx}
    C = col('factory')
    tube_m = bpy.data.materials['tube']
    period = SPACING / BELT_V
    for k, r in enumerate(ROBOTS):
        xb, yb = r['base']
        r['turret'].rotation_mode = 'XYZ'
        for o in (r['sh'], r['el'], r['wr']):
            o.rotation_mode = 'XYZ'
    # which box is under robot k at time t: plan placements
    placements = []
    for i, b in enumerate(BOXES):
        # time the box centre passes robot x
        for k, r in enumerate(ROBOTS):
            if i % 2 != k:
                continue
            tx = (r['base'][0] - b['x0']) / BELT_V
            if 0 - 2 < tx < nframes / FPS + 2:
                placements.append((tx, k, i))
    placements.sort()
    targets = {k: [] for k in range(len(ROBOTS))}
    for tx, k, i in placements:
        targets[k].append((tx, i))
    tubes = {}
    for k, r in enumerate(ROBOTS):
        seq = targets[k]
        for f in range(0, nframes + 1):
            t = f / FPS
            # find current job: drop time tx; cycle = [tx-1.1 pick, tx-0.35 above, tx drop, tx+0.4 up]
            job = None
            for tx, i in seq:
                if tx - 1.4 <= t < tx + 1.4:
                    job = (tx, i)
                    if t < tx + 0.4:
                        break
            if job is None:
                p = r['tray'] + Vector((0, 0, 0.4))
                grip = 0
            else:
                tx, i = job
                bx = box_x(i, t)
                above = Vector((bx, 0, BELT_Z + BOX[2] + 0.35))
                inbox = Vector((bx, 0, BELT_Z + 0.08))
                pick = r['tray'].copy()
                if t < tx - 1.1:
                    p = pick + Vector((0, 0, 0.25)); grip = 0
                elif t < tx - 0.85:
                    p = pick; grip = 1
                elif t < tx - 0.3:
                    u = (t - (tx - 0.85)) / 0.55
                    u = u * u * (3 - 2 * u)
                    p = (pick + Vector((0, 0, 0.3))).lerp(above, u); grip = 1
                elif t < tx:
                    u = (t - (tx - 0.3)) / 0.3
                    p = above.lerp(inbox, u); grip = 1
                elif t < tx + 0.4:
                    u = (t - tx) / 0.4
                    inbox2 = Vector((bx, 0, BELT_Z + 0.08))
                    p = inbox2.lerp(Vector((bx, 0, BELT_Z + 0.6)), u); grip = 0
                else:
                    u = min(1, (t - tx - 0.4) / 0.6)
                    p = Vector((bx, 0, BELT_Z + 0.6)).lerp(pick + Vector((0, 0, 0.25)), u); grip = 0
                if i in empties:
                    # the robot "misses": it carries nothing for this box
                    grip = 0
            yaw, th1, th2 = robot_ik(r, p)
            r['turret'].rotation_euler = (0, 0, yaw)
            r['sh'].rotation_euler = (0, math.pi / 2 - th1, 0)
            r['el'].rotation_euler = (0, th2, 0)
            r['wr'].rotation_euler = (0, th1 - th2 - math.pi / 2 + math.pi, 0)
            for o, prop in ((r['turret'], 'rotation_euler'), (r['sh'], 'rotation_euler'), (r['el'], 'rotation_euler'), (r['wr'], 'rotation_euler')):
                o.keyframe_insert(prop, frame=f)
            for s, fg in zip((-1, 1), r['fingers']):
                fg.location.x = s * (0.03 if grip else 0.055)
                fg.keyframe_insert('location', index=0, frame=f)
        # tubes: carried, then inside the box
        for tx, i in seq:
            if i in empties:
                continue
            tb = cyl(f'tube_{i:03d}', 0.03, 0.30, (0, 0, 0), tube_m, C, rot=(0, math.radians(90), 0), verts=12)
            tubes[i] = tb
            f0 = max(0, int((tx - 0.85) * FPS)); f1 = min(nframes, int(math.ceil(tx * FPS)))
            fp = max(0, int((tx - 1.1) * FPS))
            # hidden before pick
            tb.hide_render = True; tb.keyframe_insert('hide_render', frame=0)
            tb.hide_render = False; tb.keyframe_insert('hide_render', frame=max(0, fp))
            for f in range(fp, nframes + 1):
                t = f / FPS
                if t < tx:
                    # follow gripper: recompute target point used above
                    bpy.context.scene.frame_set(f)
                    wp = r['wr'].matrix_world @ Vector((0, 0, 0.17))
                    tb.location = wp
                    tb.rotation_euler = (0, math.radians(90), r['turret'].rotation_euler[2])
                    tb.keyframe_insert('location', frame=f); tb.keyframe_insert('rotation_euler', frame=f)
                else:
                    tb.location = (box_x(i, t), 0, BELT_Z + 0.06)
                    tb.rotation_euler = (0, math.radians(90), 0)
                    tb.keyframe_insert('location', frame=f); tb.keyframe_insert('rotation_euler', frame=f)
                    break
            # after release: ride in box by parenting via constraint-free keyframes (linear)
            tb.location = (box_x(i, nframes / FPS), 0, BELT_Z + 0.06)
            tb.keyframe_insert('location', frame=nframes)
            for fc in fcurves(tb.animation_data.action):
                for kp in fc.keyframe_points:
                    if kp.co[0] >= int(math.ceil(tx * FPS)):
                        kp.interpolation = 'LINEAR'
    return tubes


# ---------------------------------------------------------------- high-tech scale
def build_scale(C, m):
    root = bpy.data.objects.new('SCALE', None); C.objects.link(root)
    root.location = (SCALE_X, 0, 0)
    parts = []

    def add(o):
        o.parent = root; parts.append(o); return o
    add(cube('sc_plate', (2.2, 1.3, 0.12), (0, 0, BELT_Z - 0.2), m['chrome'], C, bevel=0.02))
    add(cube('sc_base', (2.6, 1.8, 0.5), (0, 0, 0.25), m['dark'], C, bevel=0.04))
    add(cube('sc_baseglow', (2.62, 1.82, 0.04), (0, 0, 0.42), m['blue_led'], C))
    for s in (-1, 1):
        add(cube(f'sc_pillar{s}', (0.35, 0.35, 2.6), (0, s * 1.05, 1.3), m['chrome'], C, bevel=0.05))
        add(cube(f'sc_pglow{s}', (0.06, 0.37, 2.4), (0.18, s * 1.05, 1.3), m['blue_led'], C))
        for z in (0.95, 1.15):
            add(cube(f'sc_laser_emit{s}{z}', (0.14, 0.12, 0.08), (0, s * 0.86, z), m['dark'], C))
    add(cube('sc_beam', (0.6, 2.5, 0.5), (0, 0, 2.75), m['chrome'], C, bevel=0.05))
    screens = []
    for k, (nm, y) in enumerate((('scr_weight', -0.62), ('scr_scan', 0.62))):
        add(cube(f'sc_scrframe{k}', (0.06, 1.1, 0.72), (-0.33, y, 2.75), m['dark'], C))
        s = add(plane(f'sc_screen{k}', 1.0, 0.62, (-0.37, y, 2.75), tex_mat(nm, nm, 0.2, emit=2.0), C,
                      rot=(math.radians(90), 0, math.radians(-90))))
        screens.append(s)
    # side screen (stats) on a stand
    add(cube('sc_kiosk', (0.15, 0.7, 1.4), (1.2, 1.35, 0.7), m['dark'], C))
    add(plane('sc_kiosk_scr', 0.6, 0.4, (1.12, 1.35, 1.25), tex_mat('scr_stats', 'scr_stats', 0.2, emit=2.0), C,
              rot=(math.radians(90), 0, math.radians(-90))))
    # light strips (flash red during alarm)
    lights = []
    for k, y in enumerate((-1.0, -0.5, 0.0, 0.5, 1.0)):
        lights.append(add(sphere(f'sc_light{k}', 0.07, (-0.31, y, 3.05), m['green_led'], C, seg=12)))
    # siren on top
    add(cyl('sc_siren_base', 0.2, 0.1, (0, 0, 3.05), m['dark'], C))
    siren = add(sphere('sc_siren', 0.2, (0, 0, 3.15), mat('siren_red', (1, 0.05, 0.03), 0.2, emit=(1, 0.05, 0.02), emit_str=0.0), C))
    siren.scale = (1, 1, 1.2)
    # alarm light pole
    add(cyl('sc_pole', 0.04, 2.2, (1.3, -1.3, 1.1), m['steel'], C))
    alarm = add(sphere('sc_alarm', 0.16, (1.3, -1.3, 2.3), bpy.data.materials['siren_red'], C))
    # sensors pointing at belt
    for k, y in enumerate((-0.6, 0.0, 0.6)):
        add(cyl(f'sc_sensor{k}', 0.05, 0.25, (0, y, 2.35), m['dark'], C))
        add(sphere(f'sc_sensor_led{k}', 0.03, (0, y, 2.22), m['red_led'], C, seg=10))
    # laser beams across belt
    lasers = []
    for z in (0.95, 1.15):
        lb = add(cyl(f'sc_laser{z}', 0.006, 1.7, (0, 0, z), m['laser'], C, rot=(math.radians(90), 0, 0), verts=8))
        lasers.append(lb)
    # sparks particle-ish: small emissive cubes (animated in build)
    # red point light for the alarm
    ld = bpy.data.lights.new('alarm_light', 'POINT'); ld.color = (1, 0.1, 0.05); ld.energy = 0
    lo = bpy.data.objects.new('alarm_light', ld); C.objects.link(lo); lo.parent = root; lo.location = (0, 0, 2.2)
    sign = add(plane('sc_label', 1.6, 0.3, (-0.31, 0, 2.48), tex_mat('scale_label', 'sign', 0.3, emit=0.5), C,
                     rot=(math.radians(90), 0, math.radians(-90))))
    return dict(root=root, parts=parts, lights=lights, siren=siren, alarm=alarm, lasers=lasers, light=lo, screens=screens)


# ---------------------------------------------------------------- the $20 fan
def build_fan(C, m):
    root = bpy.data.objects.new('FAN', None); C.objects.link(root)
    # stool next to belt
    stool = cube('fan_stool', (0.4, 0.4, 0.04), (0, 0, 0.82), m['wood'], C); stool.parent = root
    for sx in (-1, 1):
        for sy in (-1, 1):
            l = cube(f'fan_stool_leg{sx}{sy}', (0.04, 0.04, 0.8), (sx * 0.16, sy * 0.16, 0.4), m['wood'], C); l.parent = root
    head = bpy.data.objects.new('FAN_head', None); C.objects.link(head); head.parent = root
    head.location = (0, 0, 1.12)
    base = cyl('fan_base', 0.12, 0.04, (0, 0, 0.86), m['white'], C); base.parent = root
    neck = cyl('fan_neck', 0.02, 0.24, (0, 0, 0.98), m['white'], C); neck.parent = root
    motor = cyl('fan_motor', 0.06, 0.1, (0, 0.06, 0), m['white'], C, rot=(math.radians(90), 0, 0)); motor.parent = head
    # cage: two rings + spokes
    for yy in (-0.05, 0.03):
        rg = bpy.data.objects.new(f'fan_ring{yy}', bpy.data.meshes.new('ring')); C.objects.link(rg)
        bm = bmesh.new(); bmesh.ops.create_circle(bm, segments=32, radius=0.17); bm.to_mesh(rg.data); bm.free()
        rg.rotation_euler = (math.radians(90), 0, 0); rg.location = (0, yy, 0)
        sk = rg.modifiers.new('sk', 'SKIN')
        rg.data.materials.append(m['white'])
        for v in rg.data.skin_vertices[0].data:
            v.radius = (0.006, 0.006)
        rg.parent = head
    for a in range(12):
        sp = cube(f'fan_spoke{a}', (0.004, 0.004, 0.34), (0, -0.05, 0), m['white'], C, rot=(0, math.radians(a * 15), 0))
        sp.rotation_euler = (0, math.radians(a * 15), 0); sp.parent = head
    rotor = bpy.data.objects.new('FAN_rotor', None); C.objects.link(rotor); rotor.parent = head
    rotor.location = (0, -0.01, 0); rotor.rotation_mode = 'XYZ'
    hub = cyl('fan_hub', 0.035, 0.04, (0, 0, 0), m['blue_fan'], C, rot=(math.radians(90), 0, 0)); hub.parent = rotor
    for a in range(3):
        bl = cube(f'fan_blade{a}', (0.06, 0.008, 0.13), (0, 0, 0.08), m['blue_fan'], C)
        piv = bpy.data.objects.new(f'fan_bpiv{a}', None); C.objects.link(piv); piv.parent = rotor
        piv.rotation_euler = (0, math.radians(a * 120), 0)
        bl.parent = piv; bl.rotation_euler = (0, 0.4, 0)
    # duct tape strips holding it to the stool
    tape = mat('ducttape', (0.55, 0.56, 0.58), 0.6)
    for x in (-0.13, 0.13):
        t = cube(f'fan_tape{x}', (0.05, 0.3, 0.005), (x, 0, 0.885), tape, C); t.parent = root
    # extension cord: curve from fan base to floor to a power strip
    cd = bpy.data.curves.new('cord', 'CURVE'); cd.dimensions = '3D'; cd.bevel_depth = 0.008
    sp = cd.splines.new('BEZIER'); pts = [(0.08, 0.12, 0.86), (0.2, 0.25, 0.6), (0.25, 0.4, 0.01), (0.9, 0.9, 0.01), (1.6, 1.2, 0.01)]
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cord = bpy.data.objects.new('fan_cord', cd); C.objects.link(cord); cord.parent = root
    cd.materials.append(mat('cord_orange', (0.95, 0.4, 0.05), 0.5))
    strip = cube('power_strip', (0.3, 0.08, 0.05), (1.75, 1.25, 0.025), m['white'], C, bevel=0.01); strip.parent = root
    plug = cube('fan_plug', (0.04, 0.03, 0.05), (1.62, 1.2, 0.03), m['black'], C); plug.parent = root
    root.location = (FAN_X, 0.62, 0)
    root.rotation_euler = (0, 0, 0)
    # fan faces -Y (blows across the belt toward the pile)
    return dict(root=root, rotor=rotor, head=head, plug=plug, cord=cord)


def build_pile(C, m):
    side = bpy.data.materials['boxprint']
    me = box_mesh('pile_box_mesh', side)
    rnd = random.Random(11)
    objs = []
    base = Vector((FAN_X + 0.6, -1.75, 0))
    k = 0
    layers = [(6, 0.0), (4, BOX[2]), (2, BOX[2] * 2)]
    for li, (n, z) in enumerate(layers):
        for j in range(n):
            o = bpy.data.objects.new(f'pile{k}', me); C.objects.link(o)
            o.location = base + Vector(((j - (n - 1) / 2) * 0.36 + rnd.uniform(-0.04, 0.04), rnd.uniform(-0.15, 0.15), z))
            o.rotation_euler = (0, 0, rnd.uniform(-0.5, 0.5))
            objs.append(o); k += 1
    # flat cardboard under pile
    plane('pile_floor', 2.4, 1.0, base + Vector((0, 0, 0.003)), m['cardboard'], C)
    return dict(objs=objs, top_z=BOX[2] * 3, base=base)


def build_stairs(C, m):
    """Mezzanine (office level) at z=3.2 with stairs down along +X, at y=6."""
    root = Vector((-16, 6.0, 0))
    cube('mezz', (6, 4, 0.25), root + Vector((-3, 0, 3.075)), m['steel'], C)
    for x in (-5.8, -0.2):
        for y in (-1.8, 1.8):
            cube(f'mezz_post{x}{y}', (0.2, 0.2, 3.0), root + Vector((x, y, 1.5)), m['yellow'], C)
    n = 16; rise = 3.2 / n; run = 0.30
    for i in range(n):
        z = 3.2 - (i + 1) * rise
        cube(f'step{i}', (run, 1.4, 0.06), root + Vector((i * run + run / 2, 0, z + rise - 0.03)), m['steel'], C)
    L = n * run
    ang = math.atan2(3.2, L)
    for y in (-0.72, 0.72):
        cube(f'stringer{y}', (math.hypot(L, 3.2), 0.05, 0.25), root + Vector((L / 2, y, 1.6)), m['yellow'], C, rot=(0, ang, 0))
        cube(f'handrail{y}', (math.hypot(L, 3.2), 0.04, 0.04), root + Vector((L / 2, y, 1.6 + 0.95)), m['yellow'], C, rot=(0, ang, 0))
    # office door up top with SMILEX sign
    cube('mezz_wall', (0.2, 4, 3.0), root + Vector((-6, 0, 4.7)), m['wall'], C)
    cube('office_door', (0.05, 1.0, 2.1), root + Vector((-5.88, 0, 4.25)), m['wood'], C)
    return dict(root=root, n=n, rise=rise, run=run)


def stair_height(x):
    """Floor height at world x on the staircase (y≈6)."""
    x0 = -16.0
    n, rise, run = 16, 0.2, 0.30
    if x < x0:
        return 3.2
    i = int((x - x0) / run)
    if i >= n:
        return 0.0
    return 3.2 - (i + 1) * rise + rise  # top of step i


def build_exterior(m):
    C = col('exterior')
    ground = plane('ground', 400, 400, (0, 0, -0.02), mat('grass', (0.18, 0.32, 0.12), 0.9), C)
    lot = plane('parking', 90, 50, (0, -10, -0.01), mat('asphalt', (0.12, 0.12, 0.13), 0.8), C)
    shell_m = mat('building', (0.9, 0.92, 0.93), 0.6)
    # outer shell walls (slightly outside interior walls)
    for nm, sz, loc in (('ext_n', (49.4, 0.3, 10.6), (0, 12.55, 5.3)), ('ext_s', (49.4, 0.3, 10.6), (0, -12.55, 5.3)),
                        ('ext_e', (0.3, 25.4, 10.6), (24.55, 0, 5.3)), ('ext_w', (0.3, 25.4, 10.6), (-24.55, 0, 5.3))):
        cube(nm, sz, loc, shell_m, C)
    for nm, sz, loc in (('band_n', (49.6, 0.4, 0.8), (0, 12.6, 10.6)), ('band_s', (49.6, 0.4, 0.8), (0, -12.6, 10.6)),
                        ('band_e', (0.4, 25.6, 0.8), (24.6, 0, 10.6)), ('band_w', (0.4, 25.6, 0.8), (-24.6, 0, 10.6))):
        cube(nm, sz, loc, m['teal'], C)
    # roof top skin with skylight hole
    rm = mat('roof_top', (0.4, 0.42, 0.45), 0.8)
    cube('rt_a', (20.6, 25.4, 0.1), (-14.1, 0, 10.45), rm, C)
    cube('rt_b', (20.6, 25.4, 0.1), (14.1, 0, 10.45), rm, C)
    cube('rt_c', (7.6, 8.6, 0.1), (0, 8.3, 10.45), rm, C)
    cube('rt_d', (7.6, 8.6, 0.1), (0, -8.3, 10.45), rm, C)
    # skylight frame
    for nm, sz, loc in (('sk1', (7.8, 0.2, 0.4), (0, 4.0, 10.7)), ('sk2', (7.8, 0.2, 0.4), (0, -4.0, 10.7)),
                        ('sk3', (0.2, 8.2, 0.4), (3.9, 0, 10.7)), ('sk4', (0.2, 8.2, 0.4), (-3.9, 0, 10.7))):
        cube(nm, sz, loc, m['steel'], C)
    # roof units
    for x in (-16, -10, 12, 18):
        cube(f'hvac{x}', (2.0, 1.4, 1.0), (x, 5, 11.0), m['steel'], C, bevel=0.05)
    # giant sign
    sg = tex_mat('sign', 'sign', 0.4, emit=0.6)
    cube('sign_frame', (20.4, 0.4, 5.2), (0, -12.9, 13.2), m['dark'], C)
    plane('sign_face', 20, 5, (0, -13.12, 13.2), sg, C, rot=(math.radians(90), 0, 0))
    for x in (-8, 8):
        cube(f'sign_leg{x}', (0.3, 0.3, 3), (x, -12.9, 11.2), m['dark'], C)
    # loading doors
    for x in (-15, -8, 8, 15):
        cube(f'dock{x}', (4, 0.1, 4.5), (x, -12.72, 2.25), mat('dockdoor', (0.3, 0.33, 0.36), 0.6), C)
    # trucks
    for i, x in enumerate((-15, -8, 15)):
        cube(f'truck{i}', (2.5, 7, 3.2), (x, -19, 1.8), m['white'], C, bevel=0.1)
        cube(f'truck{i}_stripe', (2.52, 7.02, 0.6), (x, -19, 2.4), m['teal'], C)
        cube(f'truckcab{i}', (2.4, 2.2, 2.6), (x, -23.6, 1.4), m['teal'], C, bevel=0.1)
        for wy in (-24, -20.5, -16.5):
            for sx in (-1.2, 1.2):
                cyl(f'wheel{i}{wy}{sx}', 0.5, 0.35, (x + sx, wy, 0.5), m['rubber'], C, rot=(0, math.radians(90), 0))
    # trees
    rnd = random.Random(5)
    tm = mat('leaves', (0.1, 0.35, 0.1), 0.8); trm = mat('trunk', (0.3, 0.2, 0.1), 0.8)
    for i in range(40):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(35, 70)
        x, y = math.cos(a) * r, math.sin(a) * r * 0.8
        cyl(f'trunk{i}', 0.25, 2, (x, y, 1), trm, C, verts=8)
        o = sphere(f'tree{i}', rnd.uniform(1.8, 3.0), (x, y, 3.6), tm, C, seg=12)
    for x in range(-40, 41, 4):
        cube(f'carline{x}', (0.12, 4, 0.01), (x, -28, 0.0), mat('white_paint', (0.9, 0.9, 0.9), 0.6), C)
    return C


# ============================================================ OFFICE (glass walls)
def build_office():
    C = col('office'); m = M()
    o = OFFICE
    plane('off_floor', 14, 12, o + Vector((0, 0, 0)), mat('office_floor', (0.55, 0.52, 0.5), 0.25), C)
    plane('off_ceiling', 14, 12, o + Vector((0, 0, 3.2)), mat('ceiling', (0.92, 0.92, 0.92), 0.9), C, rot=(math.pi, 0, 0))
    for x in (-3, 0, 3):
        cube(f'off_lamp{x}', (1.2, 0.6, 0.05), o + Vector((x, 0, 3.17)), m['lamp'], C)
    # glass walls with mullions
    for nm, w, loc, rz in (('gw_back', 14, (0, 6, 1.6), 0), ('gw_left', 12, (-7, 0, 1.6), math.pi / 2),
                           ('gw_right', 12, (7, 0, 1.6), math.pi / 2), ('gw_front', 14, (0, -6, 1.6), 0)):
        p = plane(nm, w, 3.2, o + Vector(loc), m['glass'], C, rot=(math.pi / 2, 0, rz))
        for k in range(int(w / 2) + 1):
            off = -w / 2 + k * 2
            pos = Vector((off, 0, 0)) if rz == 0 else Vector((0, off, 0))
            cube(f'{nm}_mull{k}', (0.06, 0.06, 3.2), o + Vector(loc) + pos, m['steel'], C)
    # skyline beyond the back glass
    plane('skyline', 60, 25, o + Vector((0, 30, 8)), tex_mat('skyline', 'skyline', 1.0, emit=1.0), C, rot=(math.pi / 2, 0, math.pi))
    # desk
    desk = Vector((0, 1.5, 0))
    cube('desk_top', (2.2, 1.0, 0.06), o + desk + Vector((0, 0, 0.75)), mat('desk_white', (0.92, 0.92, 0.9), 0.25), C, bevel=0.01)
    for sx in (-1, 1):
        cube(f'desk_leg{sx}', (0.06, 0.9, 0.72), o + desk + Vector((sx * 1.0, 0, 0.36)), m['chrome'], C)
    # laptop (screen hinge at back, facing -Y toward the CEO who sits at y<desk)
    lap = bpy.data.objects.new('LAPTOP', None); C.objects.link(lap); lap.location = o + desk + Vector((0, 0.05, 0.78))
    b = cube('lap_base', (0.40, 0.28, 0.02), (0, 0, 0.01), mat('lap_alu', (0.7, 0.72, 0.75), 0.3, 0.8), C); b.parent = lap
    lid = bpy.data.objects.new('LAPTOP_lid', None); C.objects.link(lid); lid.parent = lap; lid.location = (0, 0.14, 0.02)
    lc = cube('lap_lid', (0.40, 0.012, 0.27), (0, 0, 0.135), bpy.data.materials['lap_alu'], C); lc.parent = lid
    scr = plane('lap_screen', 0.37, 0.235, (0, -0.007, 0.135), tex_mat('dash_blank', 'dash_blank', 0.2, emit=1.6), C,
                rot=(math.pi / 2, 0, 0)); scr.parent = lid
    scr0 = plane('lap_screen0', 0.37, 0.235, (0, -0.0072, 0.135), tex_mat('dash_zero', 'dash_zero', 0.2, emit=1.6), C,
                 rot=(math.pi / 2, 0, 0)); scr0.parent = lid
    lid.rotation_mode = 'XYZ'
    # coffee mug
    mug = bpy.data.objects.new('MUG', None); C.objects.link(mug)
    mb = cyl('mug_body', 0.045, 0.1, (0, 0, 0.05), mat('mug_teal', (0.0, 0.5, 0.48), 0.2), C); mb.parent = mug
    cf = cyl('mug_coffee', 0.04, 0.005, (0, 0, 0.09), mat('coffee', (0.12, 0.05, 0.02), 0.1), C); cf.parent = mug
    hd = bpy.data.objects.new('mug_handle', bpy.data.meshes.new('mh')); C.objects.link(hd)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, segments=16, radius=0.03); bm.to_mesh(hd.data); bm.free()
    hd.modifiers.new('sk', 'SKIN'); hd.data.materials.append(bpy.data.materials['mug_teal'])
    for v in hd.data.skin_vertices[0].data:
        v.radius = (0.007, 0.007)
    hd.rotation_euler = (math.pi / 2, 0, 0); hd.location = (0.05, 0, 0.05); hd.parent = mug
    mug.location = o + desk + Vector((0.55, -0.15, 0.78))
    # chair
    cube('chair_seat', (0.55, 0.55, 0.08), o + desk + Vector((0, -0.95, 0.48)), m['black'], C, bevel=0.03)
    cube('chair_back', (0.55, 0.08, 0.7), o + desk + Vector((0, -1.25, 0.9)), m['black'], C, bevel=0.03)
    cyl('chair_post', 0.03, 0.44, o + desk + Vector((0, -0.95, 0.22)), m['chrome'], C)
    # plants, shelves, award
    for i, p in enumerate(((-5.8, 5, 0), (5.8, 5, 0), (-5.8, -4, 0))):
        cyl(f'pot{i}', 0.25, 0.5, o + Vector(p) + Vector((0, 0, 0.25)), m['white'], C)
        sphere(f'plant{i}', 0.45, o + Vector(p) + Vector((0, 0, 0.9)), mat('leaves', (0.1, 0.35, 0.1), 0.8), C, seg=12)
    plane('off_banner', 2.4, 1.2, o + Vector((3.5, 5.95, 1.9)), tex_mat('banner', 'banner', 0.6), C, rot=(math.pi / 2, 0, 0))
    # conference table for the money (left side of office)
    ct = Vector((-3.6, -1.5, 0))
    cube('conf_top', (2.6, 1.3, 0.07), o + ct + Vector((0, 0, 0.76)), mat('dark_wood', (0.16, 0.09, 0.05), 0.2), C, bevel=0.02)
    for sx in (-1, 1):
        cube(f'conf_leg{sx}', (0.1, 1.0, 0.72), o + ct + Vector((sx * 1.1, 0, 0.36)), m['chrome'], C)
    # money stacks (animated later)
    bill = tex_mat('bill', 'bill', 0.6)
    stacks = []
    for i in range(12):
        s = cube(f'money{i}', (0.16, 0.07, 0.06), (0, 0, 0), bill, C, bevel=0.003)
        band = cube(f'money{i}_band', (0.035, 0.072, 0.062), (0, 0, 0), mat('band', (0.85, 0.75, 0.3), 0.4), C)
        band.parent = s
        stacks.append(s)
    return dict(laptop=lap, lid=lid, screen=scr, screen0=scr0, mug=mug, desk=o + desk, stacks=stacks, conf=o + ct)


# ============================================================ BATHROOM
def build_bathroom():
    C = col('bathroom'); m = M()
    o = BATH
    tiles = tex_mat('tiles', 'tiles', 0.2, scale=(6, 6, 1))
    plane('bath_floor', 5, 5, o, tiles, C)
    plane('bath_wall', 5, 3, o + Vector((0, 1.0, 1.5)), tex_mat('tiles_w', 'tiles', 0.15, scale=(5, 3, 1)), C, rot=(math.pi / 2, 0, math.pi))
    plane('bath_wall_l', 5, 3, o + Vector((-1.6, -1.5, 1.5)), bpy.data.materials['tiles_w'], C, rot=(math.pi / 2, 0, -math.pi / 2))
    plane('bath_wall_r', 5, 3, o + Vector((1.6, -1.5, 1.5)), bpy.data.materials['tiles_w'], C, rot=(math.pi / 2, 0, math.pi / 2))
    cube('vanity', (1.4, 0.55, 0.85), o + Vector((0, 0.7, 0.425)), mat('vanity', (0.25, 0.3, 0.35), 0.4), C, bevel=0.02)
    cube('counter', (1.5, 0.6, 0.05), o + Vector((0, 0.68, 0.875)), mat('marble', (0.93, 0.93, 0.95), 0.1), C, bevel=0.01)
    sink = cyl('sink', 0.22, 0.12, o + Vector((0, 0.68, 0.86)), m['white'], C)
    sink.scale = (1.2, 0.8, 1)
    cyl('faucet', 0.02, 0.22, o + Vector((0, 0.9, 1.0)), m['chrome'], C)
    cube('faucet_spout', (0.03, 0.15, 0.03), o + Vector((0, 0.84, 1.1)), m['chrome'], C)
    cube('mirror', (1.2, 0.03, 0.9), o + Vector((0, 0.97, 1.65)), mat('mirror', (0.95, 0.95, 0.95), 0.02, 1.0), C)
    cube('mirror_frame', (1.26, 0.025, 0.96), o + Vector((0, 0.985, 1.65)), m['chrome'], C)
    cube('towel', (0.35, 0.05, 0.6), o + Vector((1.0, 0.95, 1.2)), mat('towel', (0.95, 0.6, 0.65), 0.9), C)
    cube('cup', (0.06, 0.06, 0.1), o + Vector((-0.5, 0.8, 0.95)), m['teal'], C)
    ld = bpy.data.lights.new('bath_light', 'AREA'); ld.energy = 120; ld.size = 1.0
    lo = bpy.data.objects.new('bath_light', ld); C.objects.link(lo); lo.location = o + Vector((0, -0.5, 2.8))
    return dict(origin=o)


# ============================================================ LETTERS + PHONE
def build_letters():
    C = col('letters'); m = M()
    o = LETTERS
    cube('l_desk', (2.0, 1.2, 0.06), o + Vector((0, 0, 0.75)), mat('desk_wood', (0.45, 0.3, 0.18), 0.4), C)
    plane('l_floor', 8, 8, o, mat('carpet', (0.3, 0.32, 0.4), 0.9), C)
    plane('l_wall', 8, 4, o + Vector((0, 1.5, 2)), mat('wall_blue', (0.7, 0.75, 0.82), 0.9), C, rot=(math.pi / 2, 0, math.pi))
    lm = tex_mat('letter', 'letter', 0.8)
    rnd = random.Random(2)
    letters = []
    for i in range(45):
        p = plane(f'letter{i}', 0.21, 0.28, o + Vector((rnd.uniform(-0.6, 0.6), rnd.uniform(-0.3, 0.35), 0.785 + i * 0.004)),
                  lm, C, rot=(0, 0, rnd.uniform(-0.8, 0.8)))
        letters.append(p)
    phone = bpy.data.objects.new('PHONE', None); C.objects.link(phone); phone.location = o + Vector((0.65, 0.2, 0.78))
    pr = mat('phone_red', (0.7, 0.03, 0.03), 0.25)
    cube('ph_body', (0.24, 0.2, 0.08), (0, 0, 0.04), pr, C, bevel=0.02).parent = phone
    hs = cube('ph_handset', (0.28, 0.06, 0.05), (0, 0, 0.11), pr, C, bevel=0.02); hs.parent = phone
    return dict(letters=letters, phone=phone, handset=hs, origin=o)


# ============================================================ LIGHTS / WORLD
def build_world():
    s = bpy.context.scene
    w = bpy.data.worlds.new('world'); s.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    sky = nt.nodes.new('ShaderNodeTexSky')
    try:
        sky.sky_type = 'NISHITA'
        sky.sun_elevation = math.radians(35); sky.sun_rotation = math.radians(200)
    except Exception:
        pass
    nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.35
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.5; sun.angle = math.radians(3)
    so = bpy.data.objects.new('sun', sun); s.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), math.radians(10), math.radians(25))
    # factory fill: big area lights under the ceiling
    for x in (-16, -6, 4, 14):
        ld = bpy.data.lights.new(f'fac_area{x}', 'AREA'); ld.energy = 900; ld.size = 8; ld.shape = 'RECTANGLE'; ld.size_y = 14
        lo = bpy.data.objects.new(f'fac_area{x}', ld); col('factory').objects.link(lo); lo.location = (x, 0, 9.0)
    for x in (296, 300, 304):
        ld = bpy.data.lights.new(f'off_area{x}', 'AREA'); ld.energy = 250; ld.size = 3
        lo = bpy.data.objects.new(f'off_area{x}', ld); col('office').objects.link(lo); lo.location = (x, 0, 3.0)
    ld = bpy.data.lights.new('letters_light', 'AREA'); ld.energy = 200; ld.size = 2
    lo = bpy.data.objects.new('letters_light', ld); col('letters').objects.link(lo); lo.location = LETTERS + Vector((0, -1, 2.6))
