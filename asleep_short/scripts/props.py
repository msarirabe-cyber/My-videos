"""Small props built in code (no model exists in assets/): real sizes, bevelled, real materials, no brands."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
from set import mat, block, noisy, wood


def _join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    for o in objs:
        for m in o.modifiers:
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.object; o.name = name
    return o


def rounded_box(name, size, r, m, segs=4, loc=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = r; bv.segments = segs
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def set_origin(o, point):
    """move object origin to world point without moving geometry"""
    mw = o.matrix_world.copy()
    d = mw.inverted() @ Vector(point)
    o.data.transform(Matrix.Translation(-d))
    o.matrix_world = mw @ Matrix.Translation(d)


# ---------------------------------------------------------------- TV (50" flat screen, 1.12 x 0.65 m)
def make_tv(scale=0.87):
    black = mat('tv_black', (0.01, 0.01, 0.012), 0.35)
    screen = mat('tv_screen', (0.003, 0.003, 0.004), 0.05, **{'Coat Weight': 0.5})
    steel = mat('tv_stand', (0.12, 0.12, 0.13), 0.35, 1.0)
    W, H, D = 1.12, 0.65, 0.035
    body = rounded_box('tv_body', (W, D, H), 0.006, black, loc=(0, 0, 0.09 + H / 2))
    scr = block('tv_screen', (-W / 2 + 0.012, -D / 2 - 0.0015, 0.09 + 0.012), (W / 2 - 0.012, -D / 2 + 0.001, 0.09 + H - 0.012), screen, 0)
    back = rounded_box('tv_back', (W * 0.7, 0.03, H * 0.6), 0.01, black, loc=(0, D / 2 + 0.012, 0.09 + H * 0.45))
    feet = []
    for sx in (-1, 1):
        f = rounded_box(f'tv_foot{sx}', (0.035, 0.22, 0.012), 0.004, steel, loc=(sx * 0.42, 0.0, 0.006))
        leg = rounded_box(f'tv_leg{sx}', (0.03, 0.02, 0.11), 0.004, steel, loc=(sx * 0.42, 0.0, 0.06))
        feet += [f, leg]
    tv = _join([body, scr, back] + feet, 'TV')
    set_origin(tv, (0, 0, 0))
    tv.scale = (scale, scale, scale); bpy.ops.object.select_all(action='DESELECT'); tv.select_set(True)
    bpy.context.view_layer.objects.active = tv; bpy.ops.object.transform_apply(scale=True)
    return tv        # origin: bottom centre (on the stand surface)


# ---------------------------------------------------------------- laptop (closed lid half way / closed)
def make_laptop(open_deg=0.0):
    alu = mat('laptop_alu', (0.45, 0.46, 0.48), 0.3, 1.0)
    keys = mat('laptop_keys', (0.02, 0.02, 0.025), 0.5)
    W, D, T = 0.32, 0.22, 0.009
    base = rounded_box('lap_base', (W, D, T), 0.004, alu, loc=(0, 0, T / 2))
    kb = block('lap_kb', (-W / 2 + 0.02, -0.01, T - 0.0005), (W / 2 - 0.02, D / 2 - 0.02, T + 0.0003), keys, 0)
    tp = block('lap_tp', (-0.05, -D / 2 + 0.015, T - 0.0004), (0.05, -D / 2 + 0.075, T + 0.0002), mat('laptop_tp', (0.38, 0.39, 0.41), 0.25, 1.0), 0)
    lid = rounded_box('lap_lid', (W, D, 0.006), 0.003, alu, loc=(0, 0, T + 0.003))
    set_origin(lid, (0, D / 2, T))
    lid.rotation_euler = (math.radians(-open_deg), 0, 0)
    seam = block('lap_seam', (-W / 2 + 0.002, -D / 2 + 0.0015, T - 0.0006), (W / 2 - 0.002, D / 2 - 0.002, T + 0.0006), mat('lap_dark', (0.05, 0.05, 0.055), 0.5), 0)
    lap = _join([base, kb, tp, seam], 'laptop')
    set_origin(lap, (0, 0, 0))
    mw = lid.matrix_world.copy(); lid.parent = lap; lid.matrix_world = mw
    return lap


# ---------------------------------------------------------------- jewelry box (wood, brass corners, pearls)
def make_jewelry_box():
    w = wood('jbox_wood', (0.12, 0.035, 0.015), (0.06, 0.015, 0.008), scale=6, rough=0.3)
    brass = mat('brass', (0.75, 0.55, 0.22), 0.25, 1.0)
    velvet = mat('velvet', (0.35, 0.02, 0.05), 0.9, **{'Sheen Weight': 1.0})
    W, D, H = 0.22, 0.14, 0.08
    parts = []
    parts.append(block('jb_floor', (-W / 2, -D / 2, 0), (W / 2, D / 2, 0.01), w, 0.002))
    for a, b in (((-W / 2, -D / 2), (W / 2, -D / 2 + 0.01)), ((-W / 2, D / 2 - 0.01), (W / 2, D / 2)),
                 ((-W / 2, -D / 2), (-W / 2 + 0.01, D / 2)), ((W / 2 - 0.01, -D / 2), (W / 2, D / 2))):
        parts.append(block('jb_side', (a[0], a[1], 0), (b[0], b[1], H), w, 0.002))
    parts.append(block('jb_velvet', (-W / 2 + 0.01, -D / 2 + 0.01, 0.01), (W / 2 - 0.01, D / 2 - 0.01, 0.03), velvet, 0.003))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(block('jb_corner', (sx * W / 2 - 0.012 - 0.002 * (sx < 0), sy * D / 2 - 0.012 - 0.002 * (sy < 0), 0),
                               (sx * W / 2 + 0.012 - 0.022 * (sx > 0) + 0.012 * (sx > 0), sy * D / 2 + 0.012 - 0.022 * (sy > 0) + 0.012 * (sy > 0), 0.02), brass, 0.002))
    box = _join(parts, 'jewelry_box')
    # lid open ~100 deg, hinged at the back
    lid = rounded_box('jb_lid', (W, D, 0.018), 0.004, w, loc=(0, 0, H + 0.009))
    set_origin(lid, (0, D / 2, H))
    lid.rotation_euler = (math.radians(-100), 0, 0)
    lid.parent = box
    # pearl necklace + gold chain + ring on the velvet
    pearl = mat('pearl', (0.92, 0.9, 0.85), 0.15, **{'Coat Weight': 1.0})
    for k in range(26):
        t = k / 26 * 2 * math.pi
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0055, segments=12, ring_count=8,
                                             location=(0.055 * math.cos(t) - 0.02, 0.035 * math.sin(t), 0.036))
        o = bpy.context.object; o.data.materials.append(pearl); o.parent = box
        for p in o.data.polygons: p.use_smooth = True
    bpy.ops.mesh.primitive_torus_add(major_radius=0.012, minor_radius=0.0025, location=(0.07, 0.0, 0.036))
    r = bpy.context.object; r.data.materials.append(brass); r.parent = box
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.006, location=(0.07, -0.012, 0.038))
    g = bpy.context.object; g.data.materials.append(mat('gem', (0.1, 0.4, 0.9), 0.0, **{'Transmission Weight': 0.8})); g.parent = box
    return box


# ---------------------------------------------------------------- small gadgets
def make_remote():
    blk = mat('remote', (0.02, 0.02, 0.022), 0.45)
    btn = mat('remote_btn', (0.25, 0.25, 0.27), 0.5)
    r = rounded_box('remote', (0.045, 0.17, 0.018), 0.008, blk, loc=(0, 0, 0.009))
    parts = [r]
    for i in range(4):
        for j in range(3):
            bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.0045, depth=0.004, location=(-0.012 + j * 0.012, -0.04 + i * 0.014, 0.0185))
            b = bpy.context.object; b.data.materials.append(btn); parts.append(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.006, depth=0.004, location=(0, 0.055, 0.0185))
    p = bpy.context.object; p.data.materials.append(mat('remote_red', (0.6, 0.05, 0.04), 0.4)); parts.append(p)
    return _join(parts, 'remote')


def make_phone():
    blk = mat('phone', (0.03, 0.03, 0.035), 0.3, 0.6)
    scr = mat('phone_screen', (0.004, 0.004, 0.006), 0.05)
    p = rounded_box('phone_body', (0.072, 0.15, 0.008), 0.006, blk, loc=(0, 0, 0.004))
    s = block('phone_scr', (-0.033, -0.071, 0.0079), (0.033, 0.071, 0.0083), scr, 0)
    return _join([p, s], 'phone')


def make_tablet():
    blk = mat('tablet', (0.5, 0.5, 0.52), 0.3, 1.0)
    scr = mat('phone_screen', (0.004, 0.004, 0.006), 0.05)
    p = rounded_box('tab_body', (0.17, 0.245, 0.007), 0.008, blk, loc=(0, 0, 0.0035))
    s = block('tab_scr', (-0.078, -0.115, 0.0069), (0.078, 0.115, 0.0073), scr, 0)
    return _join([p, s], 'tablet')


def make_watch():
    steel = mat('watch_steel', (0.6, 0.6, 0.62), 0.2, 1.0)
    face = mat('watch_face', (0.9, 0.9, 0.88), 0.3)
    strap = mat('watch_strap', (0.05, 0.04, 0.035), 0.6)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.019, depth=0.01, location=(0, 0, 0))
    case = bpy.context.object; case.data.materials.append(steel)
    bv = case.modifiers.new('b', 'BEVEL'); bv.width = 0.002; bv.segments = 3
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.016, depth=0.001, location=(0, 0, 0.0052))
    f = bpy.context.object; f.data.materials.append(face)
    hands = []
    for L, ang in ((0.011, 30), (0.008, 150)):
        b = block('hand', (-0.0006, 0, 0.0058), (0.0006, L, 0.0062), mat('watch_hand', (0.02, 0.02, 0.02), 0.5), 0)
        b.rotation_euler = (0, 0, math.radians(ang)); hands.append(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.03, depth=0.018, location=(0, 0, -0.027), rotation=(math.pi / 2, 0, 0))
    st = bpy.context.object; st.data.materials.append(strap)
    so = st.modifiers.new('t', 'SOLIDIFY'); so.thickness = 0.003
    bpy.context.view_layer.objects.active = st
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    import bmesh as _b
    bm = _b.new(); bm.from_mesh(st.data)
    _b.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4], context='FACES')
    bm.to_mesh(st.data); bm.free()
    return _join([case, f, st] + hands, 'watch')


# ---------------------------------------------------------------- handcuffs (two steel cuffs + chain)
def make_handcuffs(open_=False):
    steel = mat('cuff_steel', (0.7, 0.7, 0.72), 0.18, 1.0)
    parts = []
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.04, minor_radius=0.006, major_segments=40, minor_segments=10,
                                         location=(sx * 0.075, 0, 0), rotation=(math.pi / 2, 0, 0))
        r = bpy.context.object; r.scale = (1, 1, 1.6); bpy.ops.object.transform_apply(scale=True)
        r.data.materials.append(steel); parts.append(r)
        b = rounded_box('cuff_lock', (0.022, 0.016, 0.05), 0.004, steel, loc=(sx * 0.03, 0, 0))
        parts.append(b)
    for k in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.007, minor_radius=0.0018, major_segments=16, minor_segments=6,
                                         location=(-0.012 + k * 0.012, 0, 0), rotation=(0, math.pi / 2 * (k % 2), 0))
        c = bpy.context.object; c.data.materials.append(steel); parts.append(c)
    return _join(parts, 'handcuffs')


# ---------------------------------------------------------------- duffel bag (black nylon, zipper, handles)
def make_duffel(open_=True):
    nylon = noisy(mat('duffel', (0.025, 0.025, 0.03), 0.65), scale=300, amt=0.15, bump=0.05)
    trim = mat('duffel_trim', (0.03, 0.03, 0.035), 0.7)
    zip_m = mat('zipper', (0.5, 0.5, 0.5), 0.3, 1.0)
    L, R = 0.62, 0.17
    bm = bmesh.new()
    segs, rings = 40, 24
    vs = []
    for i in range(rings + 1):
        x = -L / 2 + L * i / rings
        e = abs(x) / (L / 2)
        sc = (1 - e ** 6) ** 0.25 * 0.98 + 0.02
        row = []
        for j in range(segs):
            a = 2 * math.pi * j / segs
            y = math.cos(a) * R * sc
            z = R + math.sin(a) * R * sc
            z = max(z, 0.006 + (z - 0.006) * 1.0)
            if z < 0.03: z = 0.03 - (0.03 - z) * 0.3      # flat-ish bottom
            row.append(bm.verts.new((x, y, z)))
        vs.append(row)
    for i in range(rings):
        for j in range(segs):
            bm.faces.new((vs[i][j], vs[i][(j + 1) % segs], vs[i + 1][(j + 1) % segs], vs[i + 1][j]))
    for i in (0, rings):
        bm.faces.new(vs[i] if i else list(reversed(vs[i])))
    if open_:
        # open zipper slot on top: remove the top faces in the middle
        kill = [f for f in bm.faces if f.calc_center_median().z > R * 1.75 and abs(f.calc_center_median().x) < L * 0.36]
        bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('duffel'); bm.to_mesh(me); bm.free()
    bag = bpy.data.objects.new('duffel_bag', me); bpy.context.scene.collection.objects.link(bag)
    me.materials.append(nylon)
    s = bag.modifiers.new('t', 'SOLIDIFY'); s.thickness = 0.004
    sb = bag.modifiers.new('s', 'SUBSURF'); sb.levels = 1
    for p in me.polygons: p.use_smooth = True
    parts = [bag]
    # zipper tracks along the top
    for sy in (-1, 1):
        y = sy * (0.105 if open_ else 0.004)
        z = 2 * R - (0.035 if open_ else 0.0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.0025, depth=L * 0.72, location=(0, y, z), rotation=(0, math.pi / 2, 0))
        t = bpy.context.object; t.data.materials.append(zip_m); parts.append(t)
    # handles: two straps arching over the top
    for sx in (-1, 1):
        bm = bmesh.new()
        pts = []
        for k in range(17):
            t = k / 16
            a = math.pi * t
            pts.append(Vector((sx * 0.12, -0.08 * math.cos(a), 2 * R - 0.02 + 0.11 * math.sin(a))))
        bpy.ops.curve.primitive_bezier_curve_add()
        cu = bpy.context.object
        sp = cu.data.splines[0]
        cu.data.splines.remove(sp)
        sp = cu.data.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts): p.co = (*q, 1)
        cu.data.bevel_depth = 0.008; cu.data.bevel_resolution = 2
        cu.data.materials.append(trim)
        bpy.ops.object.convert(target='MESH')
        h = bpy.context.object; h.scale = (1, 1, 1); parts.append(h)
        bm.free()
    # end caps trim
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=R * 0.86, minor_radius=0.007, location=(sx * L * 0.46, 0, R), rotation=(0, math.pi / 2, 0))
        t = bpy.context.object; t.data.materials.append(trim); parts.append(t)
    return _join(parts, 'duffel_bag')


def pillow_from_room(room, near=(2.9, -0.55)):
    """separate the couch pillow nearest to `near` from the room's pillow mesh (Object_19)"""
    src = room['Object_19']
    bpy.ops.object.select_all(action='DESELECT')
    src.hide_viewport = False
    bpy.context.view_layer.objects.active = src; src.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT')
    bm = bmesh.from_edit_mesh(src.data); bm.verts.ensure_lookup_table()
    mw = src.matrix_world
    best = min(bm.verts, key=lambda v: ((mw @ v.co).x - near[0]) ** 2 + ((mw @ v.co).y - near[1]) ** 2)
    best.select = True
    bmesh.update_edit_mesh(src.data)
    bpy.ops.mesh.select_linked()
    bpy.ops.mesh.separate(type='SELECTED')
    bpy.ops.object.mode_set(mode='OBJECT')
    new = [o for o in bpy.context.selected_objects if o is not src][0]
    new.name = 'hug_pillow'
    bpy.context.view_layer.objects.active = new
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    return new
