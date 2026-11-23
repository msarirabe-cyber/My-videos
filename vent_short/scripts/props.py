"""code-built small props (allowed by CLAUDE.md 2 when no model exists) - bevelled, real size"""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from common import mat


def _obj(name, me):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def smooth(o, levels=2, bevel=0.0):
    if bevel:
        b = o.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'
    s = o.modifiers.new('sub', 'SUBSURF'); s.levels = levels; s.render_levels = levels
    for p in o.data.polygons: p.use_smooth = True
    return o


def uv_sphere(name, r=1.0, seg=32, rings=16):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r); bm.to_mesh(me); bm.free()
    return _obj(name, me)


def rbox(name, size, bevel=0.02, material=None, levels=1):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free(); o = _obj(name, me)
    smooth(o, levels, bevel)
    if material: o.data.materials.append(material)
    return o


def cyl(name, r, depth, seg=32, material=None, r2=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r2 if r2 is not None else r, depth=depth)
    bm.to_mesh(me); bm.free(); o = _obj(name, me)
    for p in o.data.polygons: p.use_smooth = True
    if material: o.data.materials.append(material)
    return o


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    for o in objs:
        for m in list(o.modifiers):
            bpy.ops.object.modifier_apply({'object': o}, modifier=m.name) if False else None
    bpy.ops.object.join(); objs[0].name = name
    return objs[0]


def apply_mods(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


# ------------------------------------------------------------------ helmet
def fire_helmet(name, color, rx, ry, rz):
    """traditional firefighter helmet: dome with ridges, long rear brim, blank front shield.
    rx, ry, rz = inner half-sizes needed to clear the head/hair (metres)"""
    shell = mat(name + '_shell', color, 0.25)
    dome = uv_sphere(name + '_dome', 1.0, 48, 24)
    me = dome.data; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS')
    for v in bm.verts:
        v.co = Vector((v.co.x * (rx + 0.012), v.co.y * (ry + 0.012), v.co.z * (rz + 0.02)))
    bm.to_mesh(me); bm.free()
    sol = dome.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.008
    smooth(dome, 1); dome.data.materials.append(shell)
    # comb ridge
    ridge = rbox(name + '_ridge', (0.012, ry * 1.9, 0.02), 0.005, shell)
    ridge.location = (0, 0, rz + 0.012)
    # brim: ellipse ring, long at the back (+y here = back), tipped down at the back
    me = bpy.data.meshes.new(name + '_brim'); bm = bmesh.new()
    N = 64; outer = []; inner = []
    for i in range(N):
        a = 2 * math.pi * i / N; c, s = math.cos(a), math.sin(a)
        back = max(0.0, s)
        ro = Vector((c * (rx + 0.05), s * (ry + 0.04 + 0.11 * back * back), -0.02 * back * back - 0.004))
        ri = Vector((c * (rx + 0.004), s * (ry + 0.004), 0.0))
        outer.append(bm.verts.new(ro)); inner.append(bm.verts.new(ri))
    for i in range(N):
        j = (i + 1) % N
        bm.faces.new((inner[i], inner[j], outer[j], outer[i]))
    bm.to_mesh(me); bm.free(); brim = _obj(name + '_brim', me)
    s2 = brim.modifiers.new('thick', 'SOLIDIFY'); s2.thickness = 0.006; smooth(brim, 1); brim.data.materials.append(shell)
    # blank leather front shield
    leather = mat(name + '_leather', (0.05, 0.04, 0.035), 0.55)
    sh = rbox(name + '_shield', (0.075, 0.008, 0.085), 0.008, leather)
    sh.location = (0, -(ry + 0.022), rz * 0.55); sh.rotation_euler = (math.radians(-12), 0, 0)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for o in (dome, ridge, brim, sh): o.parent = root
    return root


def police_cap(name, rx, ry):
    navy = mat(name + '_navy', (0.02, 0.03, 0.08), 0.6)
    black = mat(name + '_black', (0.01, 0.01, 0.012), 0.15)
    silver = mat(name + '_silver', (0.8, 0.8, 0.78), 0.25, 1.0)
    band = cyl(name + '_band', 1.0, 0.045, 48, black); band.scale = (rx + 0.008, ry + 0.008, 1); band.location = (0, 0, 0.022)
    crown = cyl(name + '_crown', 1.0, 0.06, 48, navy, r2=1.18); crown.scale = (rx + 0.012, ry + 0.02, 1); crown.location = (0, -0.008, 0.075)
    smooth(crown, 1, 0.006)
    # visor: half ellipse at the front (-y)
    me = bpy.data.meshes.new(name + '_visor'); bm = bmesh.new(); N = 24; ring = []
    for i in range(N + 1):
        a = math.pi + math.pi * i / N; c, s = math.cos(a), math.sin(a)
        ring.append((bm.verts.new((c * (rx + 0.008), s * (ry + 0.008), 0)), bm.verts.new((c * (rx + 0.01), s * (ry + 0.07), -0.018))))
    for i in range(N):
        bm.faces.new((ring[i][0], ring[i + 1][0], ring[i + 1][1], ring[i][1]))
    bm.to_mesh(me); bm.free(); vis = _obj(name + '_visor', me)
    sv = vis.modifiers.new('t', 'SOLIDIFY'); sv.thickness = 0.004; smooth(vis, 1); vis.data.materials.append(black)
    badge = rbox(name + '_badge', (0.03, 0.004, 0.034), 0.004, silver); badge.location = (0, -(ry + 0.016), 0.06)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for o in (band, crown, vis, badge): o.parent = root
    return root


def backpack(name, color=(0.025, 0.03, 0.04)):
    nylon = mat(name + '_nylon', color, 0.7)
    trim = mat(name + '_trim', (0.03, 0.03, 0.035), 0.5)
    body = rbox(name + '_body', (0.27, 0.13, 0.36), 0.035, nylon, 2)
    pocket = rbox(name + '_pocket', (0.2, 0.05, 0.15), 0.02, nylon, 2); pocket.location = (0, 0.075, -0.07)
    zip1 = rbox(name + '_zip', (0.2, 0.012, 0.01), 0.003, trim, 1); zip1.location = (0, 0.1, -0.0)
    handle = rbox(name + '_handle', (0.08, 0.015, 0.02), 0.006, trim, 1); handle.location = (0, -0.02, 0.19)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for o in (body, pocket, zip1, handle): o.parent = root
    return root


def cutoff_saw(name='saw'):
    """firefighter's rescue cut-off saw: engine body, top handle, front hoop handle, arm, guarded disc. ~0.75 m long"""
    red = mat(name + '_red', (0.6, 0.04, 0.03), 0.35)
    dark = mat(name + '_dark', (0.03, 0.03, 0.03), 0.5)
    steel = mat(name + '_steel', (0.7, 0.7, 0.7), 0.25, 1.0)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    def add(o, loc, rot=(0, 0, 0)):
        o.location = loc; o.rotation_euler = rot; o.parent = root; return o
    add(rbox(name + '_engine', (0.3, 0.2, 0.24), 0.04, red, 2), (0, 0, 0))
    add(rbox(name + '_filter', (0.16, 0.18, 0.06), 0.02, dark, 1), (-0.02, 0, 0.14))
    add(rbox(name + '_rear_handle', (0.22, 0.03, 0.035), 0.012, dark, 1), (-0.22, 0, 0.13))
    add(rbox(name + '_rear_post', (0.03, 0.03, 0.12), 0.01, dark, 1), (-0.31, 0, 0.08))
    hoop = cyl(name + '_hoop', 0.016, 0.34, 16, dark); add(hoop, (0.14, 0, 0.12), (math.radians(90), 0, 0))
    for sy in (-0.16, 0.16):
        add(cyl(name + '_hoopleg', 0.016, 0.17, 12, dark), (0.14, sy, 0.04))
    add(rbox(name + '_arm', (0.42, 0.04, 0.07), 0.015, red, 1), (0.33, 0.12, -0.02))
    disc = cyl(name + '_disc', 0.15, 0.004, 64, steel); add(disc, (0.52, 0.15, -0.02), (math.radians(90), 0, 0))
    guard = cyl(name + '_guard', 0.165, 0.035, 48, red); add(guard, (0.52, 0.15, 0.03), (math.radians(90), 0, 0))
    # guard only covers the top half
    cut = rbox(name + '_gcut', (0.5, 0.1, 0.3), 0.0, None, 0); cut.location = (0.52, 0.15, -0.14); cut.parent = root
    b = guard.modifiers.new('half', 'BOOLEAN'); b.object = cut; b.operation = 'DIFFERENCE'; cut.hide_render = True; cut.hide_viewport = True
    gi = cyl(name + '_ginner', 0.155, 0.05, 48, None); gi.location = (0.52, 0.15, 0.03); gi.rotation_euler = (math.radians(90), 0, 0); gi.parent = root
    b2 = guard.modifiers.new('hollow', 'BOOLEAN'); b2.object = gi; b2.operation = 'DIFFERENCE'; gi.hide_render = True; gi.hide_viewport = True
    return root


def handcuffs(name='cuffs'):
    """pair of steel handcuffs: two hinged rings joined by a short chain"""
    steel = mat(name + '_steel', (0.75, 0.75, 0.74), 0.2, 1.0)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for sx in (-1, 1):
        me = bpy.data.meshes.new(name + '_ring'); bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=False, radius=0.038, segments=40)
        bm.to_mesh(me); bm.free(); o = _obj(name + '_ring', me)
        o.data.materials.append(steel)
        sk = o.modifiers.new('sk', 'SKIN')
        for v in o.data.skin_vertices[0].data: v.radius = (0.006, 0.0035)
        smooth(o, 1)
        o.location = (sx * 0.065, 0, 0); o.parent = root
        box = rbox(name + '_lock', (0.03, 0.012, 0.022), 0.004, steel, 1); box.location = (sx * 0.028, 0, 0); box.parent = root
    for k in range(3):
        l = P_link(name, steel); l.location = (-0.012 + k * 0.012, 0, 0); l.rotation_euler.x = math.radians(90 * (k % 2)); l.parent = root
    return root


def P_link(name, m):
    t = bpy.data.meshes.new(name + '_link'); bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=False, radius=0.0065, segments=16); bm.to_mesh(t); bm.free()
    o = _obj(name + '_link', t); o.scale = (1.3, 1, 1)
    sk = o.modifiers.new('sk', 'SKIN')
    for v in o.data.skin_vertices[0].data: v.radius = (0.0018, 0.0018)
    smooth(o, 1); o.data.materials.append(m)
    return o


def beanie(name, rx, ry, rz, material):
    """knit beanie: dome with a folded cuff; origin at the dome's base centre"""
    dome = uv_sphere(name + '_dome', 1.0, 48, 24)
    bm = bmesh.new(); bm.from_mesh(dome.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.05], context='VERTS')
    for v in bm.verts: v.co = Vector((v.co.x * rx, v.co.y * ry, v.co.z * rz))
    bm.to_mesh(dome.data); bm.free()
    s = dome.modifiers.new('t', 'SOLIDIFY'); s.thickness = 0.006; smooth(dome, 1); dome.data.materials.append(material)
    cuff = cyl(name + '_cuff', 1.0, 0.05, 48, material); cuff.scale = (rx + 0.008, ry + 0.008, 1); cuff.location = (0, 0, 0.012)
    hole = cyl(name + '_cuffhole', 1.0, 0.08, 48); hole.scale = (rx - 0.001, ry - 0.001, 1); hole.location = (0, 0, 0.012)
    b = cuff.modifiers.new('h', 'BOOLEAN'); b.object = hole; b.operation = 'DIFFERENCE'; hole.hide_render = hole.hide_viewport = True
    smooth(cuff, 1, 0.004)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for o in (dome, cuff, hole): o.parent = root
    return root


def hood(name, material):
    """a hoodie's hood lying bunched on the upper back (soft folded fabric)"""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        # a shallow scoop: wide, thin, opening upward, sagging at the bottom centre
        v.co = Vector((x * 0.13, y * 0.035 + 0.02 * (z + 1) * 0.5, z * 0.075 - 0.02 * (1 - abs(x))))
    bm.to_mesh(me); bm.free(); o = _obj(name, me)
    smooth(o, 2); o.data.materials.append(material)
    return o


def step_ladder(name, top_h, width=0.5):
    """aluminium A-frame step ladder; top platform at height top_h (m); legs splay 0.55 m front/back"""
    al = mat(name + '_al', (0.78, 0.79, 0.8), 0.3, 1.0); rub = mat(name + '_rubber', (0.02, 0.02, 0.02), 0.8)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    spread = 0.28 + top_h * 0.18
    def leg(x, y0, y1):
        L = math.hypot(top_h, y1 - y0); ang = math.atan2(y1 - y0, top_h)
        o = rbox(name + '_rail', (0.025, 0.07, L), 0.004, al, 1); o.location = (x, (y0 + y1) / 2, top_h / 2)
        o.rotation_euler.x = -ang; o.parent = root
        f = rbox(name + '_foot', (0.045, 0.09, 0.03), 0.008, rub, 1); f.location = (x, y0, 0.015); f.parent = root
    for sx in (-width / 2, width / 2):
        leg(sx, -spread, -0.06); leg(sx, spread, 0.06)
    n = max(2, int(top_h / 0.28))
    for k in range(1, n + 1):
        z = top_h * k / (n + 1); y = -spread + (spread - 0.06) * (z / top_h)
        st = rbox(name + '_step', (width, 0.09, 0.025), 0.006, al, 1); st.location = (0, y - 0.02, z); st.parent = root
    pl = rbox(name + '_top', (width + 0.04, 0.26, 0.035), 0.008, al, 1); pl.location = (0, 0, top_h - 0.0175); pl.parent = root
    return root


def sparks(name, origin, f0, f1, direction=(0, -1, -0.3), n=60, seed=3):
    """grinding sparks: small glowing streak particles on ballistic paths, keyed per frame (no motion blur)"""
    import random
    rnd = random.Random(seed)
    em = mat(name + '_glow', (1.0, 0.6, 0.2), 0.5, emit=(1.0, 0.55, 0.15), estr=40.0)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    dvec = Vector(direction).normalized(); g = 9.81 / 900.0   # per frame^2
    for i in range(n):
        o = cyl(f'{name}_{i}', 0.0016, 0.022, 6, em); o.parent = root; o.visible_shadow = False
        birth = f0 + rnd.randint(0, max(1, f1 - f0 - 8)); life = rnd.randint(6, 12)
        v = (dvec + Vector((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.3, 0.3), rnd.uniform(-0.2, 0.4)))).normalized() * rnd.uniform(0.05, 0.12)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=f0 - 1)
        p = Vector(origin)
        for k in range(life):
            f = birth + k
            pos = p + v * k + Vector((0, 0, -0.5 * g * k * k))
            vel = v + Vector((0, 0, -g * k))
            o.location = pos; o.rotation_euler = vel.to_track_quat('Z', 'Y').to_euler()
            o.hide_render = False
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); o.keyframe_insert('hide_render', frame=f)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=birth + life)
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT' if fc.data_path == 'hide_render' else 'LINEAR'
    return root
