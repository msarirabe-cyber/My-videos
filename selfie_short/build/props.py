"""Code-built small props (real sizes, bevelled, proper materials). Units: metres."""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

PH = '/home/user/My-videos/selfie_short/build/ph/'


def mat(name, color, rough=0.5, metal=0.0, emit=None, emit_strength=1.0, img=None, spec=0.5, coat=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    if img:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img, check_existing=True)
        t.extension = 'EXTEND'
        nt.links.new(t.outputs[0], b.inputs['Base Color'])
        if emit is not None:
            nt.links.new(t.outputs[0], b.inputs['Emission Color'])
            b.inputs['Emission Strength'].default_value = emit_strength
    elif emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_strength
    return m


def screen_mat(name, img, strength=1.0):
    """an LCD: image emits, slight gloss"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img, check_existing=False)
    t.extension = 'EXTEND'
    nt.links.new(t.outputs[0], b.inputs['Base Color'])
    nt.links.new(t.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = strength
    b.inputs['Roughness'].default_value = 0.15
    b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    return m, t


def _obj(name, me, coll=None, parent=None):
    o = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(o)
    if parent: o.parent = parent
    return o


def rbox(name, size, bevel=0.003, segs=3, material=None, loc=(0, 0, 0), parent=None, coll=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free()
    o = _obj(name, me, coll, parent); o.location = loc
    if bevel > 0:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = segs; md.limit_method = 'NONE'
    if material: me.materials.append(material)
    for p in me.polygons: p.use_smooth = True
    md = o.modifiers.new('wn', 'WEIGHTED_NORMAL') if bevel > 0 else None
    return o


def cyl(name, r, h, verts=32, material=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, parent=None, r2=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bm.to_mesh(me); bm.free()
    o = _obj(name, me, None, parent); o.location = loc; o.rotation_euler = rot
    for p in me.polygons: p.use_smooth = True
    if bevel:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 3; md.limit_method = 'ANGLE'
    if material: me.materials.append(material)
    return o


def torus(name, R, r, material=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, major=48, minor=16, arc=1.0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for i in range(major + (0 if arc >= 1 else 1)):
        a = 2 * math.pi * arc * i / major
        ring = []
        for j in range(minor):
            b = 2 * math.pi * j / minor
            p = Vector(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
            ring.append(bm.verts.new(p))
        rings.append(ring)
    n = len(rings)
    for i in range(n if arc >= 1 else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for j in range(minor):
            bm.faces.new((A[j], B[j], B[(j + 1) % minor], A[(j + 1) % minor]))
    bm.to_mesh(me); bm.free()
    o = _obj(name, me, None, parent); o.location = loc; o.rotation_euler = rot
    for p in me.polygons: p.use_smooth = True
    if material: me.materials.append(material)
    return o


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    for o in objs:
        bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    e.location = loc
    if parent: e.parent = parent
    return e


# ------------------------------------------------------------------ computer
M_PLASTIC = lambda: mat('plastic_black', (0.012, 0.012, 0.014), 0.35, coat=0.2)
M_KEY = lambda: mat('key_dark', (0.03, 0.03, 0.035), 0.55)
M_ALU = lambda: mat('alu', (0.55, 0.56, 0.58), 0.3, 1.0)


def monitor(name, screen_img, loc=(0, 0, 0), rot_z=0.0, size=0.60, lift=0.0):
    """24-27" monitor. Origin at the bottom of the stand foot. Returns root, screen_obj, screen tex node.
    screen faces -Y of the root."""
    root = empty(name, loc); root.rotation_euler = (0, 0, rot_z)
    w = size; h = w * 9 / 16
    bez = 0.012; depth = 0.025
    pc = M_PLASTIC()
    foot = rbox(name + '_foot', (0.24, 0.18, 0.012), 0.004, material=pc, loc=(0, 0.02, 0.006), parent=root)
    neck = rbox(name + '_neck', (0.05, 0.025, 0.30 + lift), 0.006, material=pc, loc=(0, 0.06, 0.16 + lift / 2), parent=root)
    zc = 0.12 + h / 2 + 0.02 + lift
    body = rbox(name + '_body', (w + 2 * bez, depth, h + 2 * bez + 0.015), 0.006, material=pc,
                loc=(0, 0.035, zc - 0.006), parent=root)
    back = rbox(name + '_back', (w * 0.5, 0.04, h * 0.5), 0.02, segs=4, material=pc, loc=(0, 0.06, zc), parent=root)
    # screen plane
    me = bpy.data.meshes.new(name + '_screen')
    bm = bmesh.new()
    vs = [bm.verts.new(Vector(c)) for c in [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)]]
    f = bm.faces.new(vs)
    uvl = bm.loops.layers.uv.new()
    for l, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        l[uvl].uv = uv
    bm.to_mesh(me); bm.free()
    scr = _obj(name + '_screen', me, None, root); scr.location = (0, 0.035 - depth / 2 - 0.0008, zc)
    m, tex = screen_mat(name + '_screen_mat', screen_img, 0.6)
    me.materials.append(m)
    return dict(root=root, screen=scr, tex=tex, mat=m, w=w, h=h, top=zc + h / 2 + bez, center=zc)


def keyboard(name, loc=(0, 0, 0), rot_z=0.0):
    """full-size keyboard 44 x 13 cm. origin at the bottom centre."""
    root = empty(name, loc); root.rotation_euler = (0, 0, rot_z)
    W, D = 0.44, 0.135
    base = rbox(name + '_base', (W, D, 0.018), 0.004, material=M_PLASTIC(), loc=(0, 0, 0.009), parent=root)
    base.rotation_euler = (math.radians(-3), 0, 0)
    keys = []
    kw = 0.0175; gap = 0.0019
    rows = [(15, 0), (15, 0), (14, 0), (13, 0), (12, 0)]
    mk = M_KEY()
    for r, (n, _) in enumerate(rows):
        y = -D / 2 + 0.018 + r * (kw + gap)
        x0 = -W / 2 + 0.012
        x = x0
        for i in range(n):
            ww = kw
            if r == 0 and i == 6:   # space bar row
                ww = kw * 6 + gap * 5
            k = rbox(f'{name}_k', (ww, kw, 0.009), 0.0022, segs=2, material=mk,
                     loc=(x + ww / 2, y + kw / 2, 0.022 + r * 0.0009), parent=root)
            keys.append(k)
            x += ww + gap
            if r == 0 and i == 6:
                pass
            if x > W / 2 - 0.12: break
    # numpad block
    for r in range(5):
        for c in range(4):
            k = rbox(f'{name}_n', (kw, kw, 0.009), 0.0022, segs=2, material=mk,
                     loc=(W / 2 - 0.085 + c * (kw + gap), -D / 2 + 0.018 + r * (kw + gap) + kw / 2, 0.022 + r * 0.0009), parent=root)
    return root


def mouse(name, loc=(0, 0, 0), rot_z=0.0):
    """computer mouse 11.5 x 6.2 x 3.8 cm, origin at bottom centre, front (cable end) to -Y... front = +Y"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.5)
    for v in bm.verts:
        x, y, z = v.co
        if z < 0: z *= 0.12
        y2 = y * 0.115
        # narrower at the front, hump at the back
        x2 = x * 0.062 * (1.0 - 0.18 * (y * 2 if y > 0 else 0))
        hump = 1.0 + 0.25 * (-y if y < 0 else 0) - 0.2 * (y if y > 0 else 0)
        v.co = Vector((x2, y2, z * 0.07 * hump + 0.006))
    bm.to_mesh(me); bm.free()
    o = _obj(name, me); o.location = loc; o.rotation_euler = (0, 0, rot_z)
    for p in me.polygons: p.use_smooth = True
    md = o.modifiers.new('sub', 'SUBSURF'); md.levels = 1; md.render_levels = 2
    me.materials.append(mat('mouse_mat', (0.02, 0.02, 0.022), 0.4, coat=0.3))
    # scroll wheel + button split line
    wh = cyl(name + '_wheel', 0.0055, 0.006, 20, mat('rubber', (0.05, 0.05, 0.05), 0.8), loc=(0, 0.022, 0.0415),
             rot=(0, math.radians(90), 0), parent=o)
    return o


def webcam(name, loc=(0, 0, 0), rot_z=0.0):
    """clip-on webcam 9 x 3 x 3 cm. origin at its clip bottom (sits on the monitor top edge)."""
    root = empty(name, loc); root.rotation_euler = (0, 0, rot_z)
    body = cyl(name + '_body', 0.016, 0.09, 32, M_PLASTIC(), loc=(0, -0.004, 0.026), rot=(0, math.radians(90), 0), parent=root)
    body.scale = (1, 1, 1)
    lens = cyl(name + '_lens', 0.009, 0.004, 32, mat('lens_glass', (0.01, 0.01, 0.02), 0.05, coat=1.0),
               loc=(0, -0.0205, 0.026), rot=(math.radians(90), 0, 0), parent=root)
    ring = torus(name + '_ring', 0.0098, 0.0012, M_ALU(), loc=(0, -0.0205, 0.026), rot=(math.radians(90), 0, 0), parent=root)
    led = cyl(name + '_led', 0.0012, 0.002, 12, mat('led_w', (0.2, 0.2, 0.2), 0.3, emit=(0.9, 0.95, 1.0), emit_strength=3.0),
              loc=(0.025, -0.0195, 0.026), rot=(math.radians(90), 0, 0), parent=root)
    clip = rbox(name + '_clip', (0.04, 0.03, 0.012), 0.003, material=M_PLASTIC(), loc=(0, 0.006, 0.006), parent=root)
    clipb = rbox(name + '_clipb', (0.04, 0.008, 0.05), 0.003, material=M_PLASTIC(), loc=(0, 0.024, -0.018), parent=root)
    return root


# ------------------------------------------------------------------ handcuffs
def handcuffs(name, loc=(0, 0, 0), wrist_r=0.036, gap=0.12):
    """two steel cuffs joined by a short chain. origin between the cuffs.
    each cuff ring lies in the XZ plane (wrist runs along Y)."""
    steel = mat('steel', (0.72, 0.73, 0.75), 0.22, 1.0)
    root = empty(name, loc)
    cuffs = []
    for s in (-1, 1):
        c = empty(f'{name}_cuff{"L" if s < 0 else "R"}', (s * gap / 2, 0, 0), root)
        ring = torus(c.name + '_ring', wrist_r + 0.006, 0.004, steel, rot=(math.radians(90), 0, 0), parent=c, major=40, minor=12)
        ring.scale = (1.0, 1.0, 1.7)
        ring2 = torus(c.name + '_ring2', wrist_r + 0.006, 0.0035, steel, loc=(0, 0.007, 0), rot=(math.radians(90), 0, 0), parent=c, major=40, minor=12)
        ring2.scale = (1.0, 1.0, 1.7)
        lock = rbox(c.name + '_lock', (0.03, 0.022, 0.016), 0.003, material=steel,
                    loc=(-s * (wrist_r + 0.018), 0.003, 0), parent=c)
        cuffs.append(c)
    # chain: 3 links between the lock boxes
    n = 3
    x0, x1 = -gap / 2 + wrist_r + 0.033, gap / 2 - wrist_r - 0.033
    for i in range(n):
        t = (i + 0.5) / n
        lk = torus(f'{name}_link{i}', 0.006, 0.0016, steel, loc=(x0 + (x1 - x0) * t, 0.003, 0),
                   rot=(0 if i % 2 else math.radians(90), 0, 0), parent=root, major=16, minor=8)
        lk.scale = (1.5, 1, 1)
    return root, cuffs


# ------------------------------------------------------------------ police cap + badge
def police_cap(name, head_r=0.098):
    """generic dark-blue police peaked cap (no logo/text): crown, band, black visor, small plain badge"""
    navy = mat('cap_navy', (0.02, 0.03, 0.08), 0.6)
    black = mat('cap_visor', (0.01, 0.01, 0.01), 0.15, coat=1.0)
    gold = mat('badge_gold', (0.85, 0.65, 0.25), 0.25, 1.0)
    root = empty(name)
    band = cyl(name + '_band', head_r + 0.004, 0.045, 48, mat('cap_band', (0.005, 0.005, 0.008), 0.4), loc=(0, 0, 0.0225), parent=root)
    # crown: flattened sphere wider than the band
    me = bpy.data.meshes.new(name + '_crown'); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=16, radius=1)
    for v in bm.verts:
        x, y, z = v.co
        if z < 0: z = z * 0.15
        v.co = Vector((x * (head_r + 0.018), y * (head_r + 0.024), z * 0.04 + 0.05))
    bm.to_mesh(me); bm.free()
    crown = _obj(name + '_crown', me, None, root)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(navy)
    # visor (front = -Y)
    me = bpy.data.meshes.new(name + '_visor'); bm = bmesh.new()
    N = 24; inner = []; outer = []
    for i in range(N + 1):
        a = math.radians(215 + 110 * i / N)
        inner.append(bm.verts.new(Vector((math.cos(a) * (head_r + 0.004), math.sin(a) * (head_r + 0.004), 0.004))))
        outer.append(bm.verts.new(Vector((math.cos(a) * (head_r + 0.04), math.sin(a) * (head_r + 0.05) - 0.0, -0.014))))
    for i in range(N):
        bm.faces.new((inner[i], inner[i + 1], outer[i + 1], outer[i]))
    bm.to_mesh(me); bm.free()
    vis = _obj(name + '_visor', me, None, root)
    sol = vis.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.004
    for p in me.polygons: p.use_smooth = True
    me.materials.append(black)
    badge = cyl(name + '_badge', 0.014, 0.003, 6, gold, loc=(0, -(head_r + 0.006), 0.03), rot=(math.radians(90), 0, 0), parent=root, bevel=0.001)
    return root


def chest_badge(name):
    gold = mat('badge_gold', (0.85, 0.65, 0.25), 0.25, 1.0)
    root = empty(name)
    # six-point star on a disc - no text
    me = bpy.data.meshes.new(name + '_star'); bm = bmesh.new()
    pts = []
    for i in range(12):
        a = math.pi / 2 + i * math.pi / 6
        r = 0.032 if i % 2 == 0 else 0.016
        pts.append(bm.verts.new(Vector((math.cos(a) * r, 0, math.sin(a) * r))))
    c = bm.verts.new(Vector((0, 0, 0)))
    for i in range(12):
        bm.faces.new((c, pts[i], pts[(i + 1) % 12]))
    bm.to_mesh(me); bm.free()
    st = _obj(name + '_star', me, None, root)
    so = st.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.003
    bv = st.modifiers.new('b', 'BEVEL'); bv.width = 0.0008; bv.segments = 2
    me.materials.append(gold)
    return root


# ------------------------------------------------------------------ cork board with photos
def cork_board(name, photos, loc=(0, 0, 0), rot_z=0.0, w=1.2, h=0.8):
    """wall board with pinned photos. photos = list of image paths. board faces -Y."""
    root = empty(name, loc); root.rotation_euler = (0, 0, rot_z)
    frame = rbox(name + '_frame', (w + 0.05, 0.025, h + 0.05), 0.006, material=mat('board_frame', (0.35, 0.22, 0.12), 0.55), loc=(0, 0.0125, 0), parent=root)
    cork = rbox(name + '_cork', (w, 0.006, h), 0.0, material=mat('cork', (0.55, 0.38, 0.22), 0.9), loc=(0, -0.001, 0), parent=root)
    pin = mat('pin_red', (0.7, 0.03, 0.03), 0.3, coat=0.5)
    cols = 3; rows = math.ceil(len(photos) / cols)
    out = []
    for i, p in enumerate(photos):
        r, c = divmod(i, cols)
        pw, ph = 0.22, 0.27
        x = -w / 2 + (c + 0.5) * w / cols
        z = h / 2 - (r + 0.5) * h / rows
        me = bpy.data.meshes.new('photo'); bm = bmesh.new()
        vs = [bm.verts.new(Vector(v)) for v in [(-pw / 2, 0, -ph / 2), (pw / 2, 0, -ph / 2), (pw / 2, 0, ph / 2), (-pw / 2, 0, ph / 2)]]
        f = bm.faces.new(vs); uvl = bm.loops.layers.uv.new()
        for l, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]): l[uvl].uv = uv
        bm.to_mesh(me); bm.free()
        ph_o = _obj(f'{name}_photo{i}', me, None, root)
        ph_o.location = (x, -0.0045, z); ph_o.rotation_euler = (0, math.radians((i * 37 % 7) - 3), 0)
        me.materials.append(mat('photo_' + os.path.basename(p), (1, 1, 1), 0.35, img=p))
        cyl(f'{name}_pin{i}', 0.006, 0.008, 16, pin, loc=(x, -0.009, z + ph / 2 - 0.02), rot=(math.radians(90), 0, 0), parent=root)
        out.append(ph_o)
    return root, out


def import_gltf(path, name, loc=(0, 0, 0), rot_z=0.0, scale=1.0, coll=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = empty(name, loc); root.rotation_euler = (0, 0, rot_z); root.scale = (scale,) * 3
    for o in new:
        if o.parent is None:
            o.parent = root
    return root, new


def ph_model(asset, name, loc=(0, 0, 0), rot_z=0.0, scale=1.0):
    return import_gltf(f'{PH}{asset}/{asset}_1k.gltf', name, loc, rot_z, scale)


def computer_desk(name, loc=(0, 0, 0), w=1.4, d=0.70, h=0.74, rot_z=0.0):
    """simple modern computer desk: oak top (bevelled), black steel legs + rear rail. origin floor centre."""
    root = empty(name, loc); root.rotation_euler = (0, 0, rot_z)
    wood = mat('desk_oak', (0.55, 0.38, 0.22), 0.45, coat=0.15)
    steel = mat('desk_steel', (0.03, 0.03, 0.035), 0.35, 0.8)
    top = rbox(name + '_top', (w, d, 0.03), 0.004, material=wood, loc=(0, 0, h - 0.015), parent=root)
    for sx in (-1, 1):
        for sy in (-1, 1):
            rbox(f'{name}_leg', (0.045, 0.045, h - 0.03), 0.004, material=steel,
                 loc=(sx * (w / 2 - 0.06), sy * (d / 2 - 0.06), (h - 0.03) / 2), parent=root)
        rbox(f'{name}_side', (0.04, d - 0.12, 0.04), 0.004, material=steel, loc=(sx * (w / 2 - 0.06), 0, h - 0.06), parent=root)
    rbox(name + '_rail', (w - 0.12, 0.04, 0.04), 0.004, material=steel, loc=(0, d / 2 - 0.06, h - 0.06), parent=root)
    return root


def office_chair(name, seat_top=0.48, loc=(0, 0, 0), rot_z=0.0):
    """swivel office chair: padded seat + backrest (front faces -Y), gas lift, 5-star base with casters.
    origin on the floor under the seat centre."""
    root = empty(name, loc); root.rotation_euler = (0, 0, rot_z)
    fab = mat('chair_fabric', (0.03, 0.03, 0.035), 0.8)
    blk = mat('chair_plastic', (0.015, 0.015, 0.017), 0.4, coat=0.2)
    alu = M_ALU()
    th = 0.08
    seat = rbox(name + '_seat', (0.50, 0.48, th), 0.035, segs=4, material=fab, loc=(0, 0.02, seat_top - th / 2), parent=root)
    shell = rbox(name + '_shell', (0.46, 0.44, 0.03), 0.01, material=blk, loc=(0, 0.02, seat_top - th - 0.01), parent=root)
    # backrest on a curved spine
    back = rbox(name + '_back', (0.46, 0.07, 0.52), 0.035, segs=4, material=fab, loc=(0, 0.30, seat_top + 0.36), parent=root)
    back.rotation_euler = (math.radians(-8), 0, 0)
    spine = rbox(name + '_spine', (0.06, 0.03, 0.30), 0.01, material=blk, loc=(0, 0.30, seat_top + 0.02), parent=root)
    arm_r = None
    # gas lift + base
    lift_h = seat_top - th - 0.025 - 0.12
    cyl(name + '_lift', 0.025, lift_h, 24, alu, loc=(0, 0.02, 0.12 + lift_h / 2), parent=root)
    cyl(name + '_hub', 0.045, 0.05, 24, blk, loc=(0, 0.02, 0.10), parent=root)
    for i in range(5):
        a = i * 2 * math.pi / 5
        leg = rbox(f'{name}_leg{i}', (0.32, 0.045, 0.035), 0.01, material=blk,
                   loc=(math.cos(a) * 0.16, 0.02 + math.sin(a) * 0.16, 0.085), parent=root)
        leg.rotation_euler = (0, 0, a)
        cyl(f'{name}_caster{i}', 0.028, 0.025, 20, blk, loc=(math.cos(a) * 0.30, 0.02 + math.sin(a) * 0.30, 0.03),
            rot=(0, math.radians(90), a), parent=root)
    return root
