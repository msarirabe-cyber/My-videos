"""Small props built in code for the Shower Burglar (realistic: curved, bevelled, proper materials, real size)."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix
from cast import principled, cloth_mat, terry_mat


def _obj(name, bm, mats=(), smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for m in mats: me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o


def _box(name, size, mat, bevel=0.003, seg=4, loc=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + Vector(loc)
    o = _obj(name, bm, [mat])
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
    return o


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers):
            try: bpy.ops.object.modifier_apply(modifier=m.name)
            except Exception: pass
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); o = bpy.context.object; o.name = name
    return o


def emission(name, color, strength=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = strength
    b.inputs['Roughness'].default_value = 0.15
    return m


def phone(name="Phone", body_color=(0.02, 0.02, 0.022), screen='feed', glow=1.6):
    """2011-style touchscreen phone, 115 x 59 x 9.5 mm. Origin at the centre, screen faces -Y, top is +Z.
    screen: 'feed' (video list - coloured thumbnails, no text), 'dial' (keypad dots, no digits), 'call', 'off'"""
    W, H, T = 0.059, 0.115, 0.0095
    case = principled(name + "_case", body_color, 0.35)
    body = _box(name + "_body", (W, T, H), case, bevel=0.0042, seg=6)
    glass = principled(name + "_glass", (0.01, 0.01, 0.012), 0.05)
    front = _box(name + "_front", (W - 0.004, 0.0008, H - 0.004), glass, bevel=0.003, seg=4, loc=(0, -T / 2 - 0.0002, 0))
    parts = [body, front]
    y = -T / 2 - 0.0008
    def tile(x0, z0, w, h, col, st=glow, r=0.0012):
        t = _box(name + "_t", (w, 0.0003, h), emission(name + "_e", col, st), bevel=0, loc=(x0 + w / 2, y, z0 + h / 2)); parts.append(t)
    sw, sh = 0.050, 0.086; sx, sz = -sw / 2, -sh / 2 + 0.004
    if screen != 'off':
        tile(sx, sz, sw, sh, (0.02, 0.022, 0.03), 0.25)
    y -= 0.0002
    if screen == 'feed':
        cols = [(0.8, 0.25, 0.2), (0.2, 0.55, 0.8), (0.85, 0.7, 0.2), (0.3, 0.7, 0.4), (0.7, 0.35, 0.75), (0.9, 0.5, 0.2), (0.25, 0.3, 0.8)]
        for i in range(7):
            z0 = sz + sh - 0.014 - i * 0.0125
            tile(sx + 0.002, z0, 0.017, 0.0105, cols[i])                       # thumbnail
            tile(sx + 0.0215, z0 + 0.0065, 0.024, 0.0022, (0.75, 0.75, 0.78), 0.9)   # title bar (a plain line)
            tile(sx + 0.0215, z0 + 0.002, 0.015, 0.0016, (0.4, 0.4, 0.43), 0.6)
    elif screen == 'dial':
        for r in range(4):
            for c in range(3):
                col = (0.82, 0.84, 0.9) if not (r == 3 and c != 1) else (0.5, 0.52, 0.58)
                tile(sx + 0.0045 + c * 0.0145, sz + 0.022 + (3 - r) * 0.0135, 0.012, 0.0105, col, 1.2)
        tile(sx + 0.012, sz + 0.004, 0.026, 0.012, (0.15, 0.75, 0.3), 2.0)     # green call key
        tile(sx + 0.004, sz + sh - 0.012, 0.042, 0.007, (0.3, 0.32, 0.38), 0.8)   # number bar (blank)
    elif screen == 'call':
        tile(sx + 0.015, sz + 0.045, 0.02, 0.02, (0.35, 0.4, 0.5), 1.0)
        tile(sx + 0.012, sz + 0.006, 0.026, 0.012, (0.85, 0.15, 0.12), 2.0)    # red end-call key
        tile(sx + 0.008, sz + 0.034, 0.034, 0.003, (0.7, 0.7, 0.75), 0.9)
    # home button + earpiece + camera
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.0045, depth=0.0006, location=(0, -T / 2 - 0.0005, -H / 2 + 0.008), rotation=(math.pi / 2, 0, 0))
    hb = bpy.context.object; hb.data.materials.append(principled(name + "_btn", (0.06, 0.06, 0.065), 0.3)); parts.append(hb)
    parts.append(_box(name + "_ear", (0.011, 0.0005, 0.0016), principled(name + "_ear", (0.08, 0.08, 0.08), 0.5), bevel=0, loc=(0, -T / 2 - 0.0006, H / 2 - 0.007)))
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.0038, depth=0.0008, location=(0.017, T / 2 + 0.0003, H / 2 - 0.012), rotation=(math.pi / 2, 0, 0))
    cam = bpy.context.object; cam.data.materials.append(principled(name + "_lens", (0.01, 0.01, 0.02), 0.05, metal=0.5)); parts.append(cam)
    return join(parts, name)


def messenger_bag(name="WorkBag"):
    """canvas/leather work bag 38 x 28 x 10 cm with a flap, buckles and a shoulder strap loop. Origin at top centre."""
    canvas = cloth_mat(name + "_canvas", (0.16, 0.11, 0.07), scale=1200, bump=0.4)
    leather = principled(name + "_leather", (0.07, 0.04, 0.025), 0.45)
    brass = principled(name + "_brass", (0.8, 0.6, 0.25), 0.3, metal=1.0)
    body = _box(name + "_b", (0.38, 0.10, 0.28), canvas, bevel=0.03, seg=6, loc=(0, 0, -0.14))
    flap = _box(name + "_f", (0.385, 0.012, 0.19), leather, bevel=0.005, seg=3, loc=(0, -0.056, -0.09))
    top = _box(name + "_t", (0.385, 0.112, 0.012), leather, bevel=0.005, seg=3, loc=(0, 0, 0.002))
    parts = [body, flap, top]
    for x in (-0.11, 0.11):
        parts.append(_box(name + "_s", (0.03, 0.006, 0.16), leather, bevel=0.002, seg=2, loc=(x, -0.064, -0.10)))
        parts.append(_box(name + "_k", (0.04, 0.008, 0.03), brass, bevel=0.003, seg=3, loc=(x, -0.068, -0.17)))
    # strap: a flat loop from one side over the shoulder (about 1.1 m of strap)
    bm = bmesh.new(); n = 40; pts = []
    for i in range(n + 1):
        t = i / n; a = math.pi * t
        pts.append(Vector((0.19 * math.cos(a) * (1 + 0.0), 0.0, 0.50 * math.sin(a) ** 0.8)))
    prev = None
    for p in pts:
        a = bm.verts.new(p + Vector((0, -0.019, 0))); b = bm.verts.new(p + Vector((0, 0.019, 0)))
        if prev: bm.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)
    strap = _obj(name + "_strap", bm, [leather]); sm = strap.modifiers.new('s', 'SOLIDIFY'); sm.thickness = 0.004
    parts.append(strap)
    return join(parts, name)


def handcuffs(name="Handcuffs"):
    """steel chain handcuffs: two hinged bracelets (8 cm) with lock bodies, joined by two chain links. Origin between the cuffs."""
    steel = principled(name + "_steel", (0.72, 0.73, 0.76), 0.22, metal=1.0)
    parts = []
    for sx in (-1, 1):
        cx = sx * 0.062
        bpy.ops.mesh.primitive_torus_add(major_radius=0.036, minor_radius=0.0042, major_segments=48, minor_segments=12, location=(cx, 0, 0), rotation=(math.pi / 2, 0, 0))
        r = bpy.context.object; r.data.materials.append(steel); r.scale = (1, 1, 1.9); parts.append(r)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.036, minor_radius=0.0025, major_segments=48, minor_segments=8, location=(cx, 0, 0), rotation=(math.pi / 2, 0, 0))
        r2 = bpy.context.object; r2.data.materials.append(steel); r2.scale = (1.0, 1, 3.0); parts.append(r2)
        parts.append(_box(name + "_lock", (0.02, 0.016, 0.03), steel, bevel=0.003, seg=3, loc=(cx - sx * 0.040, 0, 0)))
    for i, x in enumerate((-0.009, 0.009)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.008, minor_radius=0.002, major_segments=24, minor_segments=8, location=(x, 0, 0), rotation=(math.pi / 2 * (i % 2), 0, 0))
        l = bpy.context.object; l.scale = (1.5, 1, 1); l.data.materials.append(steel); parts.append(l)
    o = join(parts, name)
    for p in o.data.polygons: p.use_smooth = True
    return o


def pistol(name="Pistol", mat=None):
    """compact pistol shape (used only as a black silhouette in the thought bubble). ~18 cm. Barrel along -Y, grip down."""
    mat = mat or principled(name + "_m", (0.0, 0.0, 0.0), 0.9, spec=0.0)
    bm = bmesh.new()
    prof = [(-0.09, 0.03), (0.085, 0.03), (0.09, 0.02), (0.09, 0.0), (0.05, 0.0), (0.045, -0.012), (0.02, -0.014), (0.015, -0.002), (0.0, -0.004),
            (-0.03, -0.085), (-0.065, -0.085), (-0.05, -0.004), (-0.092, 0.006)]
    vs = [bm.verts.new((0, -x, z)) for x, z in prof]; f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for g in ext['geom']:
        if isinstance(g, bmesh.types.BMVert): g.co.x += 0.026
    for v in bm.verts: v.co.x -= 0.013
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = _obj(name, bm, [mat], smooth=False)
    b = o.modifiers.new('bev', 'BEVEL'); b.width = 0.004; b.segments = 3
    return o


def thought_bubble(name="Bubble", radius=0.32):
    """puffy white cartoon thought cloud + 3 trailing small bubbles. Disc facing -Y, centre at origin; trail goes down-left."""
    white = principled(name + "_white", (0.97, 0.97, 0.98), 0.6, spec=0.2)
    b = white.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1, 1, 1, 1); b.inputs['Emission Strength'].default_value = 0.35
    parts = []
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=radius, location=(0, 0, 0)); c = bpy.context.object; c.scale = (1.25, 0.16, 1.0); parts.append(c)
    n = 11
    for i in range(n):
        a = 2 * math.pi * i / n; r = radius * (0.34 + 0.07 * math.sin(i * 2.3))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r, location=(radius * 1.12 * math.cos(a), 0.01, radius * 0.86 * math.sin(a)))
        s = bpy.context.object; s.scale = (1, 0.42, 1); parts.append(s)
    for k, (dx, dz, r) in enumerate([(-0.30, -0.36, 0.075), (-0.40, -0.50, 0.05), (-0.46, -0.61, 0.03)]):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=(dx * radius / 0.32, 0, dz * radius / 0.32)); s = bpy.context.object; s.scale = (1, 0.5, 1); parts.append(s)
    for p in parts: p.data.materials.append(white)
    o = join(parts, name)
    for p in o.data.polygons: p.use_smooth = True
    return o


def laptop(name="Laptop"):
    """open 13-inch laptop, aluminium, screen glowing (no text). Origin at the base centre, screen at the back (+Y), opens toward -Y."""
    alu = principled(name + "_alu", (0.62, 0.63, 0.65), 0.3, metal=1.0); keys = principled(name + "_keys", (0.03, 0.03, 0.035), 0.5)
    parts = [_box(name + "_base", (0.32, 0.22, 0.014), alu, bevel=0.005, seg=4, loc=(0, 0, 0.007))]
    parts.append(_box(name + "_kb", (0.27, 0.10, 0.001), keys, bevel=0, loc=(0, 0.035, 0.0145)))
    for r in range(5):
        for c in range(13):
            parts.append(_box(name + "_k", (0.017, 0.016, 0.0018), keys, bevel=0.0006, seg=2, loc=(-0.126 + c * 0.021, -0.004 + r * 0.0195, 0.0155)))
    parts.append(_box(name + "_pad", (0.10, 0.06, 0.0006), principled(name + "_pad", (0.5, 0.5, 0.52), 0.25, metal=1.0), bevel=0, loc=(0, -0.065, 0.0143)))
    lid = _box(name + "_lid", (0.32, 0.008, 0.215), alu, bevel=0.004, seg=4, loc=(0, 0, 0.1075))
    scr = _box(name + "_scr", (0.29, 0.0006, 0.185), emission(name + "_screen", (0.25, 0.45, 0.85), 2.0), bevel=0, loc=(0, -0.0045, 0.1075))
    win = _box(name + "_win", (0.17, 0.0006, 0.11), emission(name + "_window", (0.9, 0.9, 0.92), 1.6), bevel=0, loc=(-0.03, -0.0052, 0.115))
    lidj = join([lid, scr, win], name + "_lidj")
    lidj.rotation_euler = (math.radians(-18), 0, 0); lidj.location = (0, 0.108, 0.012)
    bpy.context.view_layer.update()
    return join(parts + [lidj], name)


def jewelry_box(name="JewelryBox"):
    """open wooden jewellery box 22 x 15 x 9 cm with velvet lining, gold necklaces, pearls and rings spilling out."""
    wood = principled(name + "_wood", (0.20, 0.08, 0.035), 0.3); velvet = principled(name + "_velvet", (0.35, 0.02, 0.05), 0.95, spec=0.05)
    gold = principled(name + "_gold", (1.0, 0.76, 0.3), 0.2, metal=1.0); pearl = principled(name + "_pearl", (0.95, 0.92, 0.88), 0.15, spec=0.8)
    gem = principled(name + "_gem", (0.1, 0.5, 0.9), 0.05, metal=0.3)
    parts = [_box(name + "_b", (0.22, 0.15, 0.07), wood, bevel=0.006, seg=4, loc=(0, 0, 0.035)),
             _box(name + "_in", (0.20, 0.13, 0.01), velvet, bevel=0.002, seg=2, loc=(0, 0, 0.068))]
    lid = _box(name + "_lid", (0.22, 0.15, 0.022), wood, bevel=0.006, seg=4, loc=(0, 0.075, 0.011))
    lin = _box(name + "_lin", (0.20, 0.13, 0.004), velvet, bevel=0, loc=(0, 0.075, -0.001))
    lidj = join([lid, lin], name + "_lidj"); lidj.rotation_euler = (math.radians(105), 0, 0); lidj.location = (0, 0.075, 0.07)
    for sx in (-0.07, 0.07):
        parts.append(_box(name + "_clasp", (0.02, 0.004, 0.02), gold, bevel=0.002, seg=2, loc=(sx, -0.076, 0.055)))
    rng = np.random.RandomState(3)
    for i in range(26):          # pearl string draped over the front edge
        t = i / 25; x = -0.06 + 0.12 * t; z = 0.078 - 0.05 * math.sin(math.pi * t) ** 0.7 * (1 if 0.2 < t < 0.8 else 0.3)
        y = -0.03 - 0.055 * math.sin(math.pi * t)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.0042, location=(x, y, max(z, 0.076) if y > -0.074 else z)); s = bpy.context.object; s.data.materials.append(pearl); parts.append(s)
    for i in range(3):           # gold chains: tori lying in the box
        bpy.ops.mesh.primitive_torus_add(major_radius=0.03 + 0.008 * i, minor_radius=0.0016, major_segments=40, minor_segments=6, location=(-0.04 + 0.04 * i, 0.01 + 0.012 * i, 0.076 + 0.002 * i), rotation=(0.15 * i, 0.1, i))
        s = bpy.context.object; s.data.materials.append(gold); parts.append(s)
    for i in range(4):           # rings with stones
        x, y = 0.05 + 0.02 * (i % 2), -0.03 + 0.03 * (i // 2)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.009, minor_radius=0.0018, major_segments=24, minor_segments=8, location=(x, y, 0.083), rotation=(math.pi / 2, 0, i)); s = bpy.context.object; s.data.materials.append(gold); parts.append(s)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.004, location=(x, y, 0.094)); s = bpy.context.object; s.data.materials.append(gem); parts.append(s)
    o = join(parts + [lidj], name)
    return o


def steam_mat(name="Steam", density=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); df = nt.nodes.new('ShaderNodeEmission')
    df.inputs[0].default_value = (1, 1, 1, 1); df.inputs[1].default_value = 0.9
    mix = nt.nodes.new('ShaderNodeMixShader')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.name = 'flow'
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.2; n.inputs['Detail'].default_value = 5; n.inputs['Roughness'].default_value = 0.6
    gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    ramp = nt.nodes.new('ShaderNodeMapRange'); ramp.inputs[1].default_value = 0.42; ramp.inputs[2].default_value = 0.75; ramp.inputs[3].default_value = 0; ramp.inputs[4].default_value = density
    ramp.name = 'amount'
    nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], n.inputs['Vector'])
    mg = nt.nodes.new('ShaderNodeMapping'); mg.inputs['Location'].default_value = (-1, -1, -1); mg.inputs['Scale'].default_value = (2, 2, 2)
    nt.links.new(tc.outputs['Generated'], mg.inputs[0]); nt.links.new(mg.outputs[0], gr.inputs[0])
    nt.links.new(n.outputs['Fac'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], mul.inputs[0]); nt.links.new(gr.outputs['Fac'], mul.inputs[1])
    nt.links.new(mul.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(df.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    m.blend_method = 'BLEND'
    return m


def steam(name="Steam", n=14, size=(1.0, 1.0, 1.6), seed=0, density=0.5):
    """soft drifting steam: a stack of noise-textured translucent puffs (spheres), animated by sliding the noise upward"""
    rng = np.random.RandomState(seed); mat = steam_mat(name + "_m", density); parts = []
    for i in range(n):
        r = rng.uniform(0.22, 0.42) * min(size[0], size[1])
        loc = ((rng.rand() - 0.5) * size[0], (rng.rand() - 0.5) * size[1], rng.rand() * size[2])
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=r, location=loc); s = bpy.context.object
        s.scale = (1, 1, rng.uniform(1.0, 1.6)); s.data.materials.append(mat); s.name = f"{name}_{i}"
        s.visible_shadow = False
        parts.append(s)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for p in parts:
        p.parent = root
        for pl in p.data.polygons: pl.use_smooth = True
    return root, mat


def shower_water(name="Water", n=140, radius=0.09, height=1.2, seed=1):
    """falling shower streaks: thin stretched droplets in a cone below the shower head (origin = shower head). Animate with water_anim."""
    rng = np.random.RandomState(seed)
    mat = bpy.data.materials.new(name + "_m"); mat.use_nodes = True; b = mat.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.85, 0.92, 1, 1); b.inputs['Roughness'].default_value = 0.05
    b.inputs['Transmission Weight'].default_value = 0.8; b.inputs['Emission Color'].default_value = (0.8, 0.9, 1, 1); b.inputs['Emission Strength'].default_value = 0.25
    bm = bmesh.new(); info = []
    for i in range(n):
        a = rng.rand() * 2 * math.pi; r = radius * math.sqrt(rng.rand()); ph = rng.rand()
        m = bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.0022, radius2=0.0012, depth=rng.uniform(0.05, 0.11))
        for v in m['verts']:
            v.co += Vector((r * math.cos(a), r * math.sin(a), -ph * height))
            v.co.x *= 1 + (-v.co.z) * 0.9; v.co.y *= 1 + (-v.co.z) * 0.9      # the spray widens as it falls
    o = _obj(name, bm, [mat])
    return o
