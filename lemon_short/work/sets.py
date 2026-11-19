import bpy, math, random, bmesh
from mathutils import Vector, Matrix, Euler
from lib import *

TEX = "/home/user/My-videos/lemon_short/work/tex/"
M = {}
LIGHT_K = 0.4

def imgmat(name, path, density=1.0, rough=0.6, box=True, emit=0.0, metal=0.0):
    if name in M: return M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(path, check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if box:
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (density, density, density)
        nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], ti.inputs[0])
        ti.projection = "BOX"; ti.projection_blend = 0.15
    else:
        nt.links.new(tc.outputs["UV"], ti.inputs[0])
    nt.links.new(ti.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit:
        nt.links.new(ti.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    M[name] = m; return m

def base_mats():
    M.update(
        floor_tile=mat("floor_tile", (0.55, 0.55, 0.52), 0.4, noise=(40, 0.12)),
        wall_gray=mat("wall_gray", (0.55, 0.57, 0.58), 0.8, noise=(60, 0.05)),
        wall_cream=mat("wall_cream", (0.72, 0.66, 0.52), 0.85, noise=(60, 0.05)),
        wall_green=mat("wall_green", (0.36, 0.45, 0.36), 0.85, noise=(60, 0.05)),
        wall_blue=mat("wall_blue", (0.30, 0.38, 0.5), 0.85, noise=(60, 0.05)),
        wall_white=mat("wall_white", (0.8, 0.8, 0.78), 0.85, noise=(60, 0.04)),
        ceiling=mat("ceiling", (0.82, 0.82, 0.8), 0.9),
        marble=mat("marble", (0.78, 0.76, 0.72), 0.15, noise=(6, 0.18)),
        marble_dark=mat("marble_dark", (0.12, 0.13, 0.15), 0.15, noise=(6, 0.3)),
        wood_dark=mat("wood_dark", (0.16, 0.08, 0.04), 0.45, noise=(30, 0.25)),
        wood=imgmat("wood", TEX + "wood.png", 0.6, 0.55),
        glass=None,
        metal=mat("metal", (0.6, 0.6, 0.62), 0.3, metal=1.0),
        dark_metal=mat("dark_metal", (0.08, 0.08, 0.09), 0.35, metal=1.0),
        black=mat("black_plastic", (0.02, 0.02, 0.02), 0.4),
        white_plastic=mat("white_plastic", (0.85, 0.85, 0.83), 0.35),
        red_led=mat("red_led", (0.3, 0, 0), 0.4, emit=(1, 0.02, 0.02), estr=40),
        brass=mat("brass", (0.75, 0.55, 0.2), 0.25, metal=1.0),
        carpet=mat("carpet", (0.25, 0.08, 0.08), 0.95, noise=(200, 0.2)),
        carpet_blue=mat("carpet_blue", (0.08, 0.1, 0.22), 0.95, noise=(200, 0.2)),
        linoleum=mat("linoleum", (0.6, 0.58, 0.5), 0.5, noise=(25, 0.15)),
        porcelain=mat("porcelain", (0.9, 0.9, 0.88), 0.15),
        mirror=mat("mirror", (0.95, 0.95, 0.95), 0.02, metal=1.0),
        brick=imgmat("brick", TEX + "brick.png", 0.5, 0.85),
        asphalt=mat("asphalt", (0.07, 0.07, 0.075), 0.85, noise=(30, 0.25)),
        sidewalk=mat("sidewalk", (0.45, 0.44, 0.42), 0.85, noise=(20, 0.12)),
        grass=mat("grass", (0.12, 0.25, 0.06), 0.9, noise=(8, 0.3)),
        river=mat("river", (0.12, 0.22, 0.26), 0.3),
        bridge_yellow=mat("bridge_yellow", (0.85, 0.6, 0.05), 0.45, metal=0.4),
        paper=mat("paper", (0.9, 0.88, 0.82), 0.7),
        lemon=mat("lemon", (0.95, 0.78, 0.05), 0.35, noise=(900, 0.12)),
        chrome=mat("chrome", (0.9, 0.9, 0.9), 0.08, metal=1.0),
        couch=mat("couch", (0.32, 0.22, 0.12), 0.85, noise=(150, 0.15)),
        jail_bars=mat("jail_bars", (0.15, 0.16, 0.18), 0.35, metal=1.0),
        concrete=mat("concrete", (0.42, 0.42, 0.4), 0.9, noise=(15, 0.2)),
        whiteboard=mat("whiteboard", (0.92, 0.93, 0.93), 0.12),
        marker_blue=mat("marker_blue", (0.02, 0.08, 0.6), 0.5),
        marker_red=mat("marker_red", (0.7, 0.03, 0.03), 0.5),
        lamp_shade=mat("lamp_shade", (0.85, 0.75, 0.5), 0.8, emit=(1.0, 0.8, 0.5), estr=0.6),
        bulb=mat("bulb", (1, 1, 1), 0.2, emit=(1.0, 0.85, 0.6), estr=25),
        panel_light=mat("panel_light", (1, 1, 1), 0.3, emit=(1.0, 0.97, 0.92), estr=2.5),
        tv_plastic=mat("tv_plastic", (0.12, 0.11, 0.1), 0.45),
        door=mat("door", (0.38, 0.2, 0.1), 0.55, noise=(40, 0.15)),
        pistol=mat("pistol", (0.03, 0.03, 0.035), 0.35, metal=0.6),
        cash=mat("cash", (0.45, 0.6, 0.38), 0.7, noise=(300, 0.2)),
        bag=mat("bank_bag", (0.65, 0.6, 0.48), 0.9, noise=(250, 0.2)),
        beaker=None,
    )
    g = bpy.data.materials.new("glass"); g.use_nodes = True; b = g.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.02; b.inputs["IOR"].default_value = 1.45
    b.inputs["Base Color"].default_value = (0.92, 0.97, 0.96, 1)
    M["glass"] = g
    bk = bpy.data.materials.new("beaker"); bk.use_nodes = True; b = bk.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.05; b.inputs["Base Color"].default_value = (0.6, 0.9, 1.0, 1)
    M["beaker"] = bk

def col_(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c

def box(name, c, size, m, col, rot=0.0, bevel=0.0):
    o = add_prim("cube", name, loc=c, rot=(0, 0, rot), scale=(size[0] / 2, size[1] / 2, size[2] / 2), m=m, col=col)
    bpy.context.view_layer.objects.active = o
    o.select_set(True); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.select_set(False)
    if bevel:
        md = o.modifiers.new("bv", "BEVEL"); md.width = bevel; md.segments = 2
    return o

def cyl(name, c, r, h, m, col, rot=(0, 0, 0), verts=24, smooth=True):
    o = add_prim("cyl", name, loc=c, rot=rot, scale=(r, r, h / 2), m=m, col=col, vertices=verts)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
        o.data.polygons[-1].use_smooth = False
    return o

def plane_img(name, c, w, h, path, col, rot=(math.pi / 2, 0, 0), emit=0.0, rough=0.5):
    o = add_prim("plane", name, loc=c, rot=rot, scale=(w / 2, h / 2, 1), col=col)
    o.data.materials.append(imgmat(name + "_m", path, box=False, emit=emit, rough=rough))
    return o

def room(name, o, w, d, h, wallm, floorm, col, open_front=True, ceil=True, back_m=None):
    """room centered at o (floor at o.z); back wall at +y, front (camera side) at -y"""
    x, y, z = o
    box(name + "_floor", (x, y, z - 0.05), (w, d, 0.1), floorm, col)
    box(name + "_back", (x, y + d / 2 + 0.05, z + h / 2), (w, 0.1, h), back_m or wallm, col)
    box(name + "_left", (x - w / 2 - 0.05, y, z + h / 2), (0.1, d, h), wallm, col)
    box(name + "_right", (x + w / 2 + 0.05, y, z + h / 2), (0.1, d, h), wallm, col)
    if not open_front: box(name + "_front", (x, y - d / 2 - 0.05, z + h / 2), (w, 0.1, h), wallm, col)
    if ceil: box(name + "_ceil", (x, y, z + h + 0.05), (w + 0.2, d + 0.2, 0.1), M["ceiling"], col)

def area(name, loc, size, energy, color, col, tgt=None):
    L = bpy.data.lights.new(name, "AREA"); L.size = size; L.energy = energy * LIGHT_K; L.color = color
    o = bpy.data.objects.new(name, L); col.objects.link(o); o.location = loc
    if tgt is not None: o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o

def point(name, loc, energy, color, col, r=0.05):
    L = bpy.data.lights.new(name, "POINT"); L.energy = energy * LIGHT_K; L.color = color; L.shadow_soft_size = r
    o = bpy.data.objects.new(name, L); col.objects.link(o); o.location = loc; return o

def ceiling_panels(name, xs, ys, z, col):
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            box(f"{name}_pl{i}{j}", (x, y, z - 0.015), (1.1, 0.55, 0.03), M["panel_light"], col)

# ======================= LEMON & PROPS =======================
def lemon(name, c, col, r=0.038):
    o = add_prim("sphere", name, loc=c, scale=(r, r, r * 1.3), m=M["lemon"], col=col, segments=24, ring_count=14)
    for p in o.data.polygons: p.use_smooth = True
    # pointed tips
    bm = bmesh.new(); bm.from_mesh(o.data)
    for v in bm.verts:
        if abs(v.co.z) > 0.85: v.co.z *= 1.18
    bm.to_mesh(o.data); bm.free()
    return o

def apply_scale(o):
    for x in bpy.context.selected_objects: x.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.select_set(False)
    return o

def half_lemon(name, c, col, r=0.04):
    """cut lemon half: dome + slice face"""
    o = add_prim("sphere", name, loc=c, scale=(r, r, r * 1.25), m=M["lemon"], col=col, segments=24, ring_count=14)
    apply_scale(o)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.02], context="VERTS")
    bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = True
    from chars import lemon_slice_mat
    cap = add_prim("cyl", name + "_face", loc=c + Vector((0, 0, 0.0)), scale=(r * 0.98, r * 0.98, 0.002), m=lemon_slice_mat(), col=col, vertices=32)
    apply_scale(cap)
    cap.parent = o; cap.matrix_parent_inverse = o.matrix_world.inverted()
    return o

def pistol(name, col):
    """small revolver-ish pistol, origin at the grip center; barrel along +x, grip down -z"""
    root = bpy.data.objects.new(name, None); col.objects.link(root)
    parts = [box(name + "_slide", (0.06, 0, 0.035), (0.16, 0.026, 0.032), M["pistol"], col, bevel=0.004),
             box(name + "_frame", (0.035, 0, 0.012), (0.1, 0.024, 0.02), M["pistol"], col, bevel=0.003),
             box(name + "_grip", (0.0, 0, -0.035), (0.032, 0.028, 0.09), M["pistol"], col, bevel=0.006),
             cyl(name + "_barrel", (0.15, 0, 0.038), 0.006, 0.03, M["dark_metal"], col, rot=(0, math.pi / 2, 0), verts=12)]
    parts[2].rotation_euler = (0, math.radians(-14), 0)
    tg = add_prim("torus", name + "_guard", loc=(0.03, 0, -0.006), rot=(math.pi / 2, 0, 0), m=M["pistol"], col=col, major_radius=0.018, minor_radius=0.003)
    parts.append(tg)
    for p in parts: p.parent = root
    return root

def polaroid(name, col):
    root = bpy.data.objects.new(name, None); col.objects.link(root)
    body = box(name + "_body", (0, 0, 0), (0.15, 0.11, 0.1), M["black"], col, bevel=0.008)
    top = box(name + "_top", (0, -0.005, 0.06), (0.13, 0.08, 0.025), M["black"], col, bevel=0.006)
    stripe = box(name + "_stripe", (0, -0.0565, 0.0), (0.15, 0.002, 0.012), mat("rainbow", (0.85, 0.2, 0.15), 0.4), col)
    lens = cyl(name + "_lens", (0.03, -0.06, 0.005), 0.026, 0.02, M["dark_metal"], col, rot=(math.pi / 2, 0, 0))
    glassl = cyl(name + "_glass", (0.03, -0.0705, 0.005), 0.018, 0.002, mat("lens_glass", (0.02, 0.03, 0.06), 0.02, metal=0.5), col, rot=(math.pi / 2, 0, 0))
    flash = box(name + "_flash", (-0.04, -0.045, 0.06), (0.045, 0.006, 0.02), mat("flash_lens", (0.9, 0.9, 0.9), 0.1, emit=(1, 1, 1), estr=0.0), col)
    slot = box(name + "_slot", (0, -0.056, -0.04), (0.11, 0.002, 0.004), M["dark_metal"], col)
    for p in (body, top, stripe, lens, glassl, flash, slot): p.parent = root
    root["flash_mat"] = flash.data.materials[0].name
    return root   # lens faces -y

def photo(name, col, img=None):
    """instant photo: white frame with the image (ceiling light) - origin at the bottom edge center, image facing -y"""
    root = bpy.data.objects.new(name, None); col.objects.link(root)
    card = box(name + "_card", (0, 0, 0.044), (0.079, 0.0016, 0.088), mat("photo_white", (0.92, 0.92, 0.9), 0.4), col)
    pic = add_prim("plane", name + "_pic", loc=(0, -0.0009, 0.051), rot=(math.pi / 2, 0, 0), scale=(0.034, 0.034, 1), col=col)
    pic.data.materials.append(imgmat(name + "_picm", img or (TEX + "photo_ceiling.png"), box=False, rough=0.25))
    card.parent = root; pic.parent = root
    return root

def handcuffs(name, col):
    root = bpy.data.objects.new(name, None); col.objects.link(root)
    for i, dx in enumerate((-0.05, 0.05)):
        r = add_prim("torus", f"{name}_ring{i}", loc=(dx, 0, 0), rot=(0, math.pi / 2, 0), m=M["chrome"], col=col, major_radius=0.042, minor_radius=0.006)
        r.parent = root
    ch_ = cyl(name + "_chain", (0, 0, 0), 0.004, 0.02, M["chrome"], col, verts=8); apply_scale(ch_); ch_.parent = root
    return root

def phone(name, col):
    root = bpy.data.objects.new(name, None); col.objects.link(root)
    body = box(name + "_body", (0, 0, 0), (0.072, 0.009, 0.148), M["black"], col, bevel=0.006)
    scr_a = plane_img(name + "_scrA", (0, -0.0047, 0), 0.064, 0.13, TEX + "phone_sub.png", col, emit=1.5, rough=0.1)
    scr_b = plane_img(name + "_scrB", (0, -0.0048, 0), 0.064, 0.13, TEX + "phone_subbed.png", col, emit=1.5, rough=0.1)
    for p in (body, scr_a, scr_b): p.parent = root
    root["scrA"] = scr_a.name; root["scrB"] = scr_b.name
    return root  # screen faces -y

def money_bag(name, col):
    o = add_prim("sphere", name, loc=(0, 0, 0.13), scale=(0.13, 0.11, 0.15), m=M["bag"], col=col, segments=24, ring_count=14)
    bm = bmesh.new(); bm.from_mesh(o.data)
    for v in bm.verts:
        if v.co.z > 0.6: v.co.x *= 0.45; v.co.y *= 0.45
        if v.co.z < -0.7: v.co.z = -0.7 + (v.co.z + 0.7) * 0.3
    bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = True
    tie = add_prim("torus", name + "_tie", loc=(0, 0, 0.23), m=mat("rope", (0.4, 0.3, 0.15), 0.9), col=col, major_radius=0.035, minor_radius=0.008)
    tie.parent = o; tie.matrix_parent_inverse = o.matrix_world.inverted()
    lab = text_obj(name + "_sign", "$", 0.09, (0, -0.112, 0.12), (math.pi / 2, 0, 0), mat("bag_ink", (0.05, 0.25, 0.08), 0.6), col=col)
    lab.parent = o; lab.matrix_parent_inverse = o.matrix_world.inverted()
    o.location = (0, 0, 0)
    return o   # origin at the bag's bottom center

def cash_stack(name, c, col, n=1, rot=0.0):
    objs = []
    for i in range(n):
        s = box(f"{name}{i}", Vector(c) + Vector((0, 0, 0.008 + i * 0.017)), (0.156, 0.066, 0.016), M["cash"], col, rot=rot + random.uniform(-0.1, 0.1))
        band = box(f"{name}{i}_band", Vector(c) + Vector((0, 0, 0.008 + i * 0.017)), (0.03, 0.068, 0.0165), mat("band", (0.85, 0.8, 0.6), 0.6), col, rot=s.rotation_euler.z)
        objs += [s, band]
    return objs

def security_cam(name, c, yaw, col):
    """ceiling-mounted 90s security camera; returns (root, led)"""
    root = bpy.data.objects.new(name, None); col.objects.link(root); root.location = c; root.rotation_euler = (0, 0, yaw)
    mount = cyl(name + "_mount", (0, 0, -0.06), 0.012, 0.12, M["metal"], col, verts=10)
    body = box(name + "_body", (0, -0.07, -0.14), (0.1, 0.24, 0.1), M["white_plastic"], col, bevel=0.01)
    body.rotation_euler = (math.radians(-25), 0, 0)
    hood = box(name + "_hood", (0, -0.12, -0.11), (0.12, 0.2, 0.012), M["white_plastic"], col)
    hood.rotation_euler = (math.radians(-25), 0, 0)
    lensc = cyl(name + "_lens", (0, -0.19, -0.195), 0.03, 0.02, M["black"], col, rot=(math.radians(65), 0, 0))
    led = add_prim("sphere", name + "_led", loc=(0.035, -0.17, -0.155), scale=(0.008, 0.008, 0.008), m=M["red_led"], col=col, segments=10, ring_count=6)
    for p in (mount, body, hood, lensc, led): p.parent = root
    return root, led

# ======================= BOOKING ROOM + JAIL =======================
BOOK = Vector((0, 0, 0))
JAIL = Vector((12, 0, 0))
def booking(col):
    o = BOOK
    room("book", o, 6, 6, 3.0, M["wall_gray"], M["linoleum"], col)
    # height chart on the back wall
    plane_img("height_chart", o + Vector((0, 2.925, 1.2)), 1.6, 2.4, TEX + "height_chart.png", col, rough=0.7)
    box("chart_frame", o + Vector((0, 2.96, 1.2)), (1.7, 0.04, 2.5), M["wall_white"], col)
    # mugshot camera on tripod (front)
    cyl("tripod_post", o + Vector((0.0, -2.4, 0.75)), 0.02, 1.5, M["dark_metal"], col)
    for k in range(3):
        a = k * 2 * math.pi / 3
        leg = cyl(f"tripod_leg{k}", o + Vector((0.18 * math.cos(a), -2.4 + 0.18 * math.sin(a), 0.38)), 0.012, 0.8, M["dark_metal"], col)
        leg.rotation_euler = (math.cos(a + math.pi / 2) * 0.24, math.sin(a + math.pi / 2) * -0.24, 0)
    box("mug_cam_body", o + Vector((0, -2.4, 1.58)), (0.24, 0.18, 0.16), M["black"], col, bevel=0.01)
    cyl("mug_cam_lens", o + Vector((0, -2.29, 1.58)), 0.045, 0.1, M["dark_metal"], col, rot=(math.pi / 2, 0, 0))
    box("mug_cam_flash", o + Vector((0.2, -2.38, 1.72)), (0.14, 0.06, 0.1), M["black"], col)
    box("mug_cam_flashface", o + Vector((0.2, -2.346, 1.72)), (0.12, 0.004, 0.08), mat("flashface", (1, 1, 1), 0.1, emit=(1, 1, 1), estr=0.0), col)
    # desk + filing cabinet to the side
    box("book_desk", o + Vector((-2.2, -0.5, 0.375)), (1.2, 0.7, 0.75), M["wood_dark"], col)
    box("book_cab", o + Vector((2.5, 1.8, 0.65)), (0.5, 0.6, 1.3), mat("cab_green", (0.25, 0.3, 0.25), 0.4, metal=0.6), col)
    ceiling_panels("book", [-1.2, 1.2], [-1.0, 1.2], o.z + 3.0, col)
    area("book_key", o + Vector((0.6, -1.4, 2.7)), 1.6, 380, (1.0, 0.97, 0.92), col, tgt=o + Vector((0, 0.8, 1.4)))
    area("book_fill", o + Vector((-2.0, -0.5, 2.0)), 2.0, 120, (0.85, 0.9, 1.0), col, tgt=o + Vector((0, 0.8, 1.3)))
    fl = point("mug_flash_light", o + Vector((0.2, -2.25, 1.72)), 0, (1, 1, 1), col, r=0.08)
    # jail cell
    j = JAIL
    room("jail", j, 4, 4, 2.8, M["concrete"], M["concrete"], col)
    for i in range(15):
        cyl(f"bar{i}", j + Vector((-1.75 + i * 0.25, -1.3, 1.4)), 0.018, 2.8, M["jail_bars"], col, verts=10)
    box("bar_top", j + Vector((0, -1.3, 2.3)), (4, 0.06, 0.06), M["jail_bars"], col)
    box("bar_mid", j + Vector((0, -1.3, 1.05)), (4, 0.06, 0.04), M["jail_bars"], col)
    box("bunk", j + Vector((-1.2, 0.9, 0.45)), (1.4, 0.8, 0.12), M["dark_metal"], col)
    box("bunk_mat", j + Vector((-1.2, 0.9, 0.55)), (1.35, 0.75, 0.1), mat("mattress", (0.45, 0.48, 0.4), 0.9), col)
    for dx in (-0.6, 0.6):
        box(f"bunk_leg{dx}", j + Vector((-1.2 + dx, 0.9, 0.2)), (0.05, 0.7, 0.4), M["dark_metal"], col)
    cyl("toilet", j + Vector((1.4, 1.5, 0.22)), 0.2, 0.44, M["chrome"], col)
    box("jail_window", j + Vector((0.4, 1.96, 2.1)), (0.6, 0.04, 0.35), mat("night_win", (0.02, 0.03, 0.08), 0.2, emit=(0.15, 0.2, 0.4), estr=1.5), col)
    for i in range(4):
        cyl(f"jw_bar{i}", j + Vector((0.2 + i * 0.13, 1.93, 2.1)), 0.012, 0.35, M["jail_bars"], col, verts=8)
    area("jail_light", j + Vector((0, 0.2, 2.7)), 1.0, 220, (1.0, 0.9, 0.75), col, tgt=j + Vector((0, 0.2, 1)))
    area("jail_fill", j + Vector((0.5, -3.2, 2.0)), 2.0, 150, (0.7, 0.8, 1.0), col, tgt=j + Vector((0, 0, 1.4)))
    return fl

# ======================= APARTMENT =======================
APT = Vector((100, 0, 0))       # kitchen
BATH = Vector((108, 0, 0))      # bathroom
DOOR = Vector((116, 0, 0))      # front door / hallway
KTOP = 0.92
def apartment(col):
    k = APT
    room("kit", k, 5, 5, 2.6, M["wall_cream"], M["linoleum"], col)
    # counter along the back wall with cabinets
    box("kit_cab", k + Vector((0, 2.2, KTOP / 2 - 0.02)), (3.6, 0.6, KTOP - 0.04), M["wood"], col)
    box("kit_top", k + Vector((0, 2.18, KTOP - 0.02)), (3.7, 0.66, 0.04), mat("formica", (0.8, 0.78, 0.7), 0.35, noise=(80, 0.05)), col)
    box("kit_upper", k + Vector((0, 2.33, 1.9)), (3.6, 0.35, 0.7), M["wood"], col)
    box("fridge", k + Vector((2.15, 1.9, 0.85)), (0.75, 0.7, 1.7), mat("fridge90", (0.85, 0.82, 0.72), 0.3), col)
    box("kit_window", k + Vector((-0.6, 2.46, 1.5)), (1.0, 0.04, 0.6), mat("day_win", (0.6, 0.75, 0.9), 0.2, emit=(0.75, 0.85, 1.0), estr=3), col)
    # juicer + lemon bowl on the counter
    cyl("juicer_base", k + Vector((-0.3, 2.1, KTOP + 0.02)), 0.08, 0.04, M["glass"], col)
    co = add_prim("cone", "juicer_cone", loc=k + Vector((-0.3, 2.1, KTOP + 0.075)), m=M["glass"], col=col, vertices=16, radius1=0.04, radius2=0.004, depth=0.07)
    bowl = add_prim("sphere", "lemon_bowl", loc=k + Vector((0.4, 2.1, KTOP + 0.06)), scale=(0.15, 0.15, 0.08), m=mat("bowl", (0.2, 0.35, 0.55), 0.3), col=col)
    bm = bmesh.new(); bm.from_mesh(bowl.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.5], context="VERTS"); bm.to_mesh(bowl.data); bm.free()
    bowl.modifiers.new("s", "SOLIDIFY").thickness = 0.06
    for p in bowl.data.polygons: p.use_smooth = True
    for i, (dx, dy, dz) in enumerate(((0.36, 2.06, 0.09), (0.45, 2.13, 0.09), (0.4, 2.17, 0.14), (0.33, 2.15, 0.1))):
        l_ = lemon(f"bowl_lemon{i}", k + Vector((dx - 0.0, dy, KTOP + dz - 0.0)), col); l_.rotation_euler = (1.2, 0.3 * i, i)
    for i in range(3):
        l_ = lemon(f"counter_lemon{i}", k + Vector((-0.75 + i * 0.09, 2.0 - 0.04 * i, KTOP + 0.038)), col); l_.rotation_euler = (math.pi / 2, 0, 0.7 * i)
    half_lemon("counter_half", k + Vector((-0.5, 1.98, KTOP + 0.0)), col)
    # kitchen table (front-left) with the lamp and the paper
    box("ktable_top", k + Vector((-1.0, -0.4, 0.74)), (1.1, 0.8, 0.04), M["wood"], col)
    for dx in (-0.48, 0.48):
        for dy in (-0.33, 0.33):
            box(f"ktable_leg{dx}{dy}", k + Vector((-1.0 + dx, -0.4 + dy, 0.36)), (0.05, 0.05, 0.72), M["wood_dark"], col)
    TT = 0.76
    cyl("lamp_base", k + Vector((-1.3, -0.25, TT + 0.015)), 0.08, 0.03, M["brass"], col)
    cyl("lamp_stem", k + Vector((-1.3, -0.25, TT + 0.2)), 0.012, 0.36, M["brass"], col)
    sh = add_prim("cone", "lamp_shade", loc=k + Vector((-1.3, -0.25, TT + 0.36)), m=M["lamp_shade"], col=col, vertices=32, radius1=0.16, radius2=0.09, depth=0.18, end_fill_type="NOTHING")
    sh.modifiers.new("s", "SOLIDIFY").thickness = 0.005
    add_prim("sphere", "lamp_bulb", loc=k + Vector((-1.3, -0.25, TT + 0.31)), scale=(0.035, 0.035, 0.045), m=M["bulb"], col=col)
    point("lamp_light", k + Vector((-1.3, -0.25, TT + 0.29)), 35, (1.0, 0.75, 0.45), col, r=0.03)
    # paper + cup of lemon juice + brush (props are positioned per frame elsewhere)
    cyl("juice_cup", k + Vector((-0.75, -0.2, TT + 0.04)), 0.035, 0.08, M["glass"], col)
    cyl("juice_in_cup", k + Vector((-0.75, -0.2, TT + 0.03)), 0.031, 0.05, mat("juice", (0.95, 0.85, 0.3), 0.05, alpha=1.0), col)
    ceiling_panels("kit", [0.0], [0.5], k.z + 2.6, col)
    area("kit_key", k + Vector((1.2, -1.6, 2.4)), 1.5, 260, (1.0, 0.95, 0.88), col, tgt=k + Vector((0, 1.0, 1.4)))
    area("kit_win", k + Vector((-0.6, 2.2, 1.5)), 1.2, 140, (0.8, 0.9, 1.0), col, tgt=k + Vector((-0.4, 0, 1.3)))
    # ---------------- bathroom ----------------
    b = BATH
    room("bath", b, 3, 3, 2.5, mat("tile_blue", (0.55, 0.68, 0.72), 0.25, noise=(30, 0.06)), mat("bath_floor", (0.85, 0.85, 0.82), 0.3, noise=(30, 0.08)), col)
    box("vanity", b + Vector((0, 1.22, 0.42)), (1.0, 0.55, 0.84), mat("vanity", (0.85, 0.85, 0.8), 0.4), col)
    box("vanity_top", b + Vector((0, 1.2, 0.86)), (1.05, 0.6, 0.04), M["marble"], col)
    cyl("sink", b + Vector((0, 1.15, 0.87)), 0.18, 0.012, M["porcelain"], col)
    cyl("faucet", b + Vector((0, 1.38, 0.95)), 0.015, 0.16, M["chrome"], col)
    box("mirror", b + Vector((0, 1.47, 1.55)), (0.9, 0.02, 0.85), M["mirror"], col)
    box("mirror_frame", b + Vector((0, 1.48, 1.55)), (0.98, 0.02, 0.93), M["wood_dark"], col)
    # ceiling light fixture (what the Polaroid photographs)
    add_prim("sphere", "bath_ceil_light", loc=b + Vector((0, 0.3, 2.45)), scale=(0.2, 0.2, 0.08), m=mat("ceil_globe", (1, 1, 1), 0.3, emit=(1.0, 0.95, 0.85), estr=12), col=col)
    cyl("bath_ceil_base", b + Vector((0, 0.3, 2.49)), 0.22, 0.02, M["brass"], col)
    area("bath_key", b + Vector((0, 0.3, 2.35)), 0.5, 160, (1.0, 0.95, 0.85), col, tgt=b + Vector((0, 0.3, 0)))
    area("bath_fill", b + Vector((-1.2, -1.2, 1.9)), 1.0, 90, (0.9, 0.95, 1.0), col, tgt=b + Vector((0, 0.6, 1.5)))
    half_lemon("bath_half", b + Vector((0.35, 1.15, 0.88)), col)
    # ---------------- front door / hallway ----------------
    d = DOOR
    # inside room (+y) and the hallway (-y), wall at y = 0 with the door opening
    box("door_floor", d + Vector((0, 0, -0.05)), (6, 6, 0.1), M["carpet"], col)
    box("door_wall_l", d + Vector((-1.75, 0, 1.25)), (2.5, 0.12, 2.5), M["wall_cream"], col)
    box("door_wall_r", d + Vector((1.75, 0, 1.25)), (2.5, 0.12, 2.5), M["wall_cream"], col)
    box("door_wall_top", d + Vector((0, 0, 2.3)), (1.0, 0.12, 0.4), M["wall_cream"], col)
    box("door_frame_l", d + Vector((-0.48, 0, 1.05)), (0.06, 0.16, 2.1), M["wood_dark"], col)
    box("door_frame_r", d + Vector((0.48, 0, 1.05)), (0.06, 0.16, 2.1), M["wood_dark"], col)
    box("door_frame_t", d + Vector((0, 0, 2.11)), (1.02, 0.16, 0.06), M["wood_dark"], col)
    hinge = bpy.data.objects.new("door_hinge", None); col.objects.link(hinge); hinge.location = d + Vector((0.45, 0.0, 0))
    dp = box("door_panel", d + Vector((0.0, 0.0, 1.04)), (0.9, 0.045, 2.06), M["door"], col)
    knob = add_prim("sphere", "door_knob", loc=d + Vector((-0.36, -0.04, 1.0)), scale=(0.028, 0.028, 0.028), m=M["brass"], col=col)
    knob2 = add_prim("sphere", "door_knob2", loc=d + Vector((-0.36, 0.04, 1.0)), scale=(0.028, 0.028, 0.028), m=M["brass"], col=col)
    peep = cyl("door_number", d + Vector((0, -0.025, 1.6)), 0.03, 0.005, M["brass"], col, rot=(math.pi / 2, 0, 0))
    for o_ in (dp, knob, knob2, peep): o_.parent = hinge; o_.matrix_parent_inverse = hinge.matrix_world.inverted()
    box("hall_wall", d + Vector((0, -2.2, 1.25)), (6, 0.1, 2.5), mat("hall_wall", (0.5, 0.42, 0.3), 0.85, noise=(60, 0.06)), col)
    box("door_ceil", d + Vector((0, 0, 2.55)), (6, 6, 0.1), M["ceiling"], col)
    point("hall_light", d + Vector((0, -1.2, 2.3)), 80, (1.0, 0.82, 0.55), col, r=0.1)
    point("hall_light2", d + Vector((1.4, -1.0, 2.3)), 40, (1.0, 0.82, 0.55), col, r=0.1)
    point("inside_light", d + Vector((0, 1.3, 2.3)), 60, (1.0, 0.85, 0.6), col, r=0.1)
    area("hall_fill", d + Vector((0.5, -2.0, 1.6)), 1.0, 60, (0.8, 0.85, 1.0), col, tgt=d + Vector((0, 0, 1.5)))
    return hinge

# ======================= PITTSBURGH (aerial) + STREET =======================
CITY = Vector((0, 3000, 0))
def city(col):
    c = CITY; rnd = random.Random(7)
    box("city_ground", c + Vector((0, 0, -0.5)), (2400, 2400, 1), M["grass"], col)
    # rivers: Allegheny (from NE) + Monongahela (from SE) meet at the Point and become the Ohio (to W)
    def river(name, p0, p1, w):
        mid = (p0 + p1) / 2; d = p1 - p0
        o = add_prim("plane", name, loc=Vector((mid.x, mid.y, 0.03 + 0.01 * len(name) % 3 * 0.01)) + c, scale=(d.length / 2, w / 2, 1), m=M["river"], col=col)
        o.rotation_euler.z = math.atan2(d.y, d.x); return o
    river("ohio", Vector((-1200, 0, 0)), Vector((0, 0, 0)), 260)
    river("allegheny", Vector((0, 0, 0)), Vector((900, 700, 0)), 220)
    river("mon", Vector((0, 0, 0)), Vector((900, -700, 0)), 220)
    add_prim("circle", "confluence", loc=c + Vector((0, 0, 0.035)), scale=(150, 150, 1), m=M["river"], col=col, vertices=48, fill_type="NGON")
    # downtown triangle between the rivers: towers
    mats = [imgmat(n, TEX + n + ".png", 0.03, 0.4) for n in ("bldg_a", "bldg_b", "bldg_c")]
    for i in range(46):
        x = rnd.uniform(140, 620); y = rnd.uniform(-0.62, 0.62) * (x - 90) * 0.9
        h = rnd.uniform(25, 90) * (1.6 if i < 6 else 1.0)
        w = rnd.uniform(25, 45)
        box(f"tower{i}", c + Vector((x, y, h / 2)), (w, w * rnd.uniform(0.8, 1.2), h), mats[i % 3], col)
    # glass castle-ish tower
    box("ppg", c + Vector((330, 30, 70)), (40, 40, 140), mat("dark_glass", (0.05, 0.08, 0.12), 0.05, metal=0.8), col)
    # hills with houses
    for i in range(60):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(650, 1100)
        x, y = math.cos(a) * r, math.sin(a) * r
        if abs(y) < 160 and x < 0: continue
        h = add_prim("sphere", f"hill{i}", loc=c + Vector((x, y, -20)), scale=(rnd.uniform(120, 260), rnd.uniform(120, 260), rnd.uniform(40, 90)), m=M["grass"], col=col, segments=16, ring_count=8)
    for i in range(160):
        x = rnd.uniform(-900, 900); y = rnd.uniform(-900, 900)
        if (x < 60 and abs(y) < 170) or (x > 0 and abs(abs(y) - x * 0.78) < 150) or (100 < x < 650 and abs(y) < (x - 90) * 0.6): continue
        box(f"house{i}", c + Vector((x, y, 4)), (12, 10, 8), mat(f"house_m{i % 4}", [(0.55, 0.3, 0.2), (0.6, 0.6, 0.55), (0.35, 0.3, 0.28), (0.7, 0.65, 0.5)][i % 4], 0.8), col, rot=rnd.uniform(0, 3))
    # yellow bridges
    def bridge(name, x, y, length, ang):
        root = bpy.data.objects.new(name, None); col.objects.link(root); root.location = c + Vector((x, y, 0)); root.rotation_euler.z = ang
        deck = box(name + "_deck", (0, 0, 18), (length, 18, 2), M["bridge_yellow"], col)
        deck.parent = root
        for k in range(-1, 2, 2):
            for s in (-1, 1):
                arch = add_prim("torus", f"{name}_arch{k}{s}", loc=(k * length * 0.0, s * 8, 18), rot=(math.pi / 2, 0, 0), m=M["bridge_yellow"], col=col, major_radius=length * 0.42, minor_radius=1.5, major_segments=48)
                bm = bmesh.new(); bm.from_mesh(arch.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < 0], context="VERTS"); bm.to_mesh(arch.data); bm.free()
                arch.parent = root
                arch.scale = (1, 0.35, 1)
        for k in range(-5, 6):
            cyl(f"{name}_cable{k}", (k * length * 0.07, 8, 18 + 0.35 * length * 0.42 * math.cos(k / 6 * math.pi / 2) / 2), 0.4, 0.35 * length * 0.42 * math.cos(k / 6 * math.pi / 2), M["bridge_yellow"], col, verts=6).parent = root
        return root
    bridge("br_ohio", -300, 0, 300, math.pi / 2)
    bridge("br_alle1", 300, 240, 260, math.radians(-52))
    bridge("br_alle2", 520, 410, 260, math.radians(-52))
    bridge("br_mon1", 300, -240, 260, math.radians(52))
    bridge("br_mon2", 560, -440, 260, math.radians(52))
    # fountain at the point
    cyl("point_fountain", c + Vector((40, 0, 0.3)), 18, 0.6, M["concrete"], col)
    sun = bpy.data.objects.new("city_sun", bpy.data.lights.new("city_sun", "SUN")); col.objects.link(sun)
    sun.data.energy = 4.0; sun.rotation_euler = (math.radians(40), math.radians(10), math.radians(-30)); sun.data.angle = math.radians(2)
    return sun

STREET = Vector((0, 8000, 0))
def street(col):
    s = STREET; rnd = random.Random(11)
    box("st_road", s + Vector((0, -6, -0.05)), (200, 10, 0.1), M["asphalt"], col)
    box("st_walk", s + Vector((0, 0.5, 0.06)), (200, 3, 0.12), M["sidewalk"], col)
    box("st_curb", s + Vector((0, -1.05, 0.06)), (200, 0.12, 0.13), M["concrete"], col)
    for i in range(-20, 21):
        box(f"st_line{i}", s + Vector((i * 5, -6, 0.002)), (2.5, 0.12, 0.01), mat("line_y", (0.8, 0.6, 0.05), 0.6), col)
    # storefronts along +y
    shops = [("PIZZA", (0.75, 0.15, 0.1)), ("PAWN", (0.15, 0.3, 0.6)), ("VIDEO RENTAL", (0.2, 0.5, 0.25)), ("PHARMACY", (0.6, 0.6, 0.2)),
             ("DINER", (0.6, 0.2, 0.4)), ("BOOKS", (0.4, 0.25, 0.15)), ("HARDWARE", (0.7, 0.4, 0.1)), ("LAUNDRY", (0.2, 0.45, 0.55))]
    for i in range(-6, 8):
        x = i * 7.0; nm, cl = shops[i % len(shops)]
        h = rnd.choice((8, 10, 12))
        box(f"facade{i}", s + Vector((x, 5.0, h / 2)), (6.9, 6, h), M["brick"] if i % 3 else M["wall_cream"], col)
        box(f"shopwin{i}", s + Vector((x - 0.8, 1.98, 1.45)), (3.6, 0.06, 1.9), mat("shop_glass", (0.05, 0.07, 0.08), 0.05, metal=0.5), col)
        box(f"shopdoor{i}", s + Vector((x + 2.0, 1.98, 1.15)), (1.0, 0.07, 2.2), M["door"], col)
        box(f"awning{i}", s + Vector((x, 1.4, 2.9)), (6.4, 1.3, 0.12), mat(f"awn{i % 8}", cl, 0.8), col).rotation_euler.x = math.radians(-14)
        text_obj(f"shopsign{i}", nm, 0.55, s + Vector((x, 1.92, 3.5)), (math.pi / 2, 0, 0), mat("sign_white", (0.95, 0.95, 0.9), 0.4, emit=(1, 1, 0.9), estr=0.5), col=col, extrude=0.03)
        for r_ in range(2, int(h / 3)):
            for wx in (-2, 0, 2):
                box(f"upwin{i}_{r_}_{wx}", s + Vector((x + wx, 1.97, r_ * 3 + 0.5)), (1.0, 0.06, 1.4), mat("upwin", (0.1, 0.12, 0.15), 0.1, metal=0.3), col)
    # 90s boxy cars parked at the curb
    for i, x in enumerate((-30, -18, -9, 6, 14, 26, 38)):
        cm = mat(f"car{i % 5}", [(0.5, 0.05, 0.05), (0.1, 0.2, 0.45), (0.6, 0.6, 0.62), (0.08, 0.25, 0.12), (0.7, 0.65, 0.5)][i % 5], 0.25, metal=0.6)
        box(f"car{i}_body", s + Vector((x, -2.2, 0.55)), (4.6, 1.75, 0.65), cm, col, bevel=0.05)
        box(f"car{i}_cab", s + Vector((x - 0.2, -2.2, 1.12)), (2.5, 1.6, 0.55), cm, col, bevel=0.04)
        box(f"car{i}_win", s + Vector((x - 0.2, -2.2, 1.12)), (2.42, 1.64, 0.42), mat("car_glass", (0.03, 0.04, 0.05), 0.05, metal=0.5), col)
        for wx in (-1.4, 1.4):
            for wy in (-0.85, 0.85):
                cyl(f"car{i}_w{wx}{wy}", s + Vector((x + wx, -2.2 + wy, 0.33)), 0.33, 0.22, M["black"], col, rot=(math.pi / 2, 0, 0))
    for i in range(-8, 9):
        cyl(f"st_lamp{i}", s + Vector((i * 12 + 3, -0.7, 2.5)), 0.06, 5.0, M["dark_metal"], col, verts=10)
        cyl(f"st_tree{i}", s + Vector((i * 12 - 3, -0.4, 1.7)), 0.1, 3.4, M["wood_dark"], col, verts=8)
        add_prim("sphere", f"st_crown{i}", loc=s + Vector((i * 12 - 3, -0.4, 4.2)), scale=(1.1, 1.1, 1.2), m=mat("leaves", (0.1, 0.25, 0.06), 0.8, noise=(5, 0.3)), col=col, segments=12, ring_count=8)
    box("st_far", s + Vector((0, -16, 6)), (200, 2, 12), M["brick"], col)
    sun = bpy.data.objects.new("street_sun", bpy.data.lights.new("street_sun", "SUN")); col.objects.link(sun)
    sun.data.energy = 4.0; sun.rotation_euler = (math.radians(50), 0, math.radians(-25))
    return sun

# ======================= BANKS =======================
BANK1 = Vector((300, 0, 0)); BANK2 = Vector((400, 0, 0))
CTOP = 1.05     # teller counter height
def bank(col, o, tag, wall, floor, accent, sign_img):
    room(tag, o, 12, 10, 4.0, wall, floor, col)
    # teller counter across the room at y = +2 (tellers behind at y > 2.4)
    box(f"{tag}_counter", o + Vector((0, 2.0, CTOP / 2)), (8, 0.8, CTOP), accent, col)
    box(f"{tag}_ctop", o + Vector((0, 2.0, CTOP + 0.025)), (8.1, 0.86, 0.05), M["marble"], col)
    for i in range(-3, 4):
        box(f"{tag}_glass{i}", o + Vector((i * 1.2 + 0.6, 2.22, CTOP + 0.6)), (1.1, 0.012, 1.1), M["glass"], col)
        box(f"{tag}_post{i}", o + Vector((i * 1.2, 2.22, CTOP + 0.6)), (0.05, 0.05, 1.2), M["brass"], col)
        box(f"{tag}_slot{i}", o + Vector((i * 1.2 + 0.6, 2.22, CTOP + 0.05)), (0.5, 0.04, 0.1), M["brass"], col)
    box(f"{tag}_glass_top", o + Vector((0, 2.22, CTOP + 1.22)), (8.0, 0.06, 0.05), M["brass"], col)
    box(f"{tag}_back_counter", o + Vector((0, 4.4, 0.45)), (8, 0.6, 0.9), accent, col)
    plane_img(f"{tag}_sign", o + Vector((0, 4.93, 3.0)), 6.0, 0.9, sign_img, col, emit=0.4)
    box(f"{tag}_vault", o + Vector((4.6, 4.92, 1.4)), (1.6, 0.1, 2.4), M["metal"], col)
    cyl(f"{tag}_vaultwheel", o + Vector((4.6, 4.85, 1.4)), 0.35, 0.05, M["chrome"], col, rot=(math.pi / 2, 0, 0))
    # lobby: stanchions with ropes, plant, clock, writing desk
    for i in range(5):
        p = o + Vector((-2.4 + i * 1.2, 0.2, 0))
        cyl(f"{tag}_stan{i}", p + Vector((0, 0, 0.47)), 0.025, 0.94, M["brass"], col)
        cyl(f"{tag}_stanbase{i}", p + Vector((0, 0, 0.015)), 0.15, 0.03, M["brass"], col)
        if i < 4:
            r_ = cyl(f"{tag}_rope{i}", p + Vector((0.6, 0, 0.82)), 0.02, 1.15, mat("velvet", (0.45, 0.03, 0.05), 0.7), col, rot=(0, math.pi / 2, 0))
    box(f"{tag}_desk", o + Vector((-4.5, -1.0, 0.55)), (1.4, 0.7, 1.1), M["wood_dark"], col)
    cyl(f"{tag}_pot", o + Vector((5.2, -1.0, 0.3)), 0.3, 0.6, M["black"], col)
    add_prim("sphere", f"{tag}_plant", loc=o + Vector((5.2, -1.0, 1.3)), scale=(0.6, 0.6, 0.9), m=mat("leaves", (0.1, 0.25, 0.06), 0.8, noise=(5, 0.3)), col=col, segments=12, ring_count=8)
    cyl(f"{tag}_clock", o + Vector((-3.5, 4.93, 3.0)), 0.35, 0.04, M["white_plastic"], col, rot=(math.pi / 2, 0, 0))
    # entrance doors at the front wall (y = -5)
    box(f"{tag}_front_l", o + Vector((-3.75, -5.05, 2.0)), (4.5, 0.1, 4.0), wall, col)
    box(f"{tag}_front_r", o + Vector((3.75, -5.05, 2.0)), (4.5, 0.1, 4.0), wall, col)
    box(f"{tag}_front_t", o + Vector((0, -5.05, 3.3)), (3.0, 0.1, 1.4), wall, col)
    for dx in (-0.75, 0.75):
        box(f"{tag}_entry{dx}", o + Vector((dx, -5.05, 1.3)), (1.4, 0.05, 2.6), M["glass"], col)
        box(f"{tag}_entryframe{dx}", o + Vector((dx, -5.05, 1.3)), (1.48, 0.06, 2.66), M["brass"], col).modifiers.new("w", "WIREFRAME").thickness = 0.04
    box(f"{tag}_outside", o + Vector((0, -12, -0.05)), (30, 14, 0.1), M["sidewalk"], col)
    ceiling_panels(tag, [-3.5, 0, 3.5], [-2.5, 0.5, 3.5], o.z + 4.0, col)
    # security cameras (blinking leds keyed later)
    cams = [security_cam(f"{tag}_seccam{i}", o + Vector(p), yaw, col) for i, (p, yaw) in enumerate((((-5.5, 4.6, 4.0), math.radians(-140)), ((5.5, 4.6, 4.0), math.radians(140)), ((0, -4.6, 4.0), math.pi), ((-5.5, -4.6, 4.0), math.radians(-135))))]
    area(f"{tag}_key", o + Vector((0, -1.0, 3.8)), 5.0, 900, (1.0, 0.96, 0.9), col, tgt=o + Vector((0, 1, 0)))
    area(f"{tag}_tellerl", o + Vector((0, 3.4, 3.6)), 4.0, 400, (1.0, 0.95, 0.85), col, tgt=o + Vector((0, 3.0, 0)))
    area(f"{tag}_win", o + Vector((0, -4.8, 2.0)), 3.0, 500, (0.85, 0.92, 1.0), col, tgt=o + Vector((0, 0, 1.2)))
    area(f"{tag}_sunlit", o + Vector((0, -9.0, 4.0)), 6.0, 1600, (1.0, 0.97, 0.9), col, tgt=o + Vector((0, -6.0, 0.5)))
    return cams

# ======================= TV ROOM (night) + NEWS STUDIO =======================
TVROOM = Vector((500, 0, 0)); STUDIO = Vector((600, 0, 0))
def tv_room(col):
    t = TVROOM
    room("tvr", t, 5, 5, 2.6, mat("wallpaper", (0.42, 0.36, 0.28), 0.85, noise=(80, 0.1)), M["carpet_blue"], col)
    box("tv_stand", t + Vector((0, 1.6, 0.3)), (1.2, 0.5, 0.6), M["wood_dark"], col)
    box("tv_body", t + Vector((0, 1.62, 0.9)), (0.78, 0.6, 0.6), M["tv_plastic"], col, bevel=0.04)
    box("tv_back", t + Vector((0, 1.85, 0.9)), (0.55, 0.4, 0.45), M["tv_plastic"], col, bevel=0.06)
    scr = add_prim("plane", "tv_screen", loc=t + Vector((-0.06, 1.315, 0.92)), rot=(math.pi / 2, 0, 0), scale=(0.27, 0.205, 1), col=col)
    scr.data.materials.append(imgmat("tv_screen_m", TEX + "tv_news.png", box=False, emit=2.2, rough=0.08))
    bm = bmesh.new(); bm.from_mesh(scr.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=8); bm.to_mesh(scr.data); bm.free()
    for v in scr.data.vertices: v.co.z = -0.04 * (v.co.x ** 2 + v.co.y ** 2)   # slight CRT bulge
    for i in range(2):
        cyl(f"tv_knob{i}", t + Vector((0.3, 1.31, 1.05 - i * 0.1)), 0.022, 0.02, M["chrome"], col, rot=(math.pi / 2, 0, 0))
    cyl("tv_ant", t + Vector((0.1, 1.7, 1.38)), 0.004, 0.5, M["chrome"], col).rotation_euler = (0.3, 0.4, 0)
    cyl("tv_ant2", t + Vector((-0.1, 1.7, 1.38)), 0.004, 0.5, M["chrome"], col).rotation_euler = (0.3, -0.4, 0)
    box("tvr_couch_back", t + Vector((0, -1.9, 0.6)), (2.0, 0.3, 0.8), M["couch"], col)
    box("tvr_couch_seat", t + Vector((0, -1.55, 0.3)), (2.0, 0.8, 0.4), M["couch"], col)
    box("tvr_window", t + Vector((-1.6, 2.46, 1.5)), (0.9, 0.04, 1.0), mat("night_win2", (0.01, 0.015, 0.04), 0.2, emit=(0.08, 0.1, 0.25), estr=1.5), col)
    tvl = area("tv_glow", t + Vector((0, 1.0, 0.95)), 0.6, 60, (0.6, 0.75, 1.0), col, tgt=t + Vector((0, -1, 0.9)))
    point("tvr_lamp", t + Vector((1.9, -1.8, 1.2)), 25, (1.0, 0.6, 0.3), col, r=0.1)
    add_prim("sphere", "tvr_lampbulb", loc=t + Vector((1.9, -1.8, 1.2)), scale=(0.12, 0.12, 0.14), m=M["lamp_shade"], col=col)
    cyl("tvr_lampstem", t + Vector((1.9, -1.8, 0.55)), 0.015, 1.1, M["brass"], col)
    area("tvr_moon", t + Vector((-1.6, 2.3, 1.5)), 0.9, 40, (0.5, 0.6, 1.0), col, tgt=t + Vector((0, 0, 0.8)))
    return scr

def studio(col):
    s = STUDIO
    room("stu", s, 6, 5, 3.0, mat("stu_wall", (0.05, 0.1, 0.3), 0.4, emit=(0.05, 0.12, 0.4), estr=0.8), mat("stu_floor", (0.05, 0.05, 0.07), 0.3), col)
    box("stu_desk", s + Vector((0, -0.2, 0.42)), (2.4, 0.8, 0.84), mat("stu_desk", (0.6, 0.62, 0.68), 0.25, metal=0.5), col)
    box("stu_desk_front", s + Vector((0, -0.61, 0.42)), (2.4, 0.02, 0.5), mat("stu_red", (0.6, 0.04, 0.04), 0.3, emit=(0.6, 0.05, 0.05), estr=0.6), col)
    plane_img("stu_backdrop", s + Vector((0, 2.44, 1.7)), 4.5, 2.2, TEX + "bldg_b.png", col, emit=0.8)
    area("stu_key", s + Vector((1.0, -2.5, 2.4)), 2.0, 380, (1.0, 0.97, 0.92), col, tgt=s + Vector((0, 0.3, 1.4)))
    area("stu_fill", s + Vector((-1.5, -2.0, 2.0)), 2.0, 160, (0.8, 0.88, 1.0), col, tgt=s + Vector((0, 0.3, 1.4)))

# ======================= LAB =======================
LAB = Vector((700, 0, 0))
def lab(col):
    l = LAB
    room("lab", l, 7, 6, 3.0, M["wall_white"], M["linoleum"], col)
    box("wb_frame", l + Vector((0.3, 2.93, 1.55)), (2.6, 0.04, 1.3), M["metal"], col)
    box("whiteboard", l + Vector((0.3, 2.9, 1.55)), (2.5, 0.03, 1.2), M["whiteboard"], col)
    box("wb_tray", l + Vector((0.3, 2.85, 0.93)), (2.3, 0.08, 0.03), M["metal"], col)
    plane_img("lab_poster", l + Vector((-2.4, 2.94, 1.7)), 1.2, 0.8, TEX + "periodic.png", col)
    box("lab_bench", l + Vector((-1.6, 0.4, 0.45)), (1.8, 0.8, 0.9), mat("bench", (0.15, 0.17, 0.2), 0.4), col)
    box("lab_benchtop", l + Vector((-1.6, 0.4, 0.92)), (1.85, 0.85, 0.04), M["marble_dark"], col)
    rnd = random.Random(4)
    for i in range(6):
        h = rnd.uniform(0.12, 0.25)
        cyl(f"beaker{i}", l + Vector((-2.3 + i * 0.25, 0.5 + rnd.uniform(-0.15, 0.15), 0.94 + h / 2)), 0.04, h, M["beaker"], col)
    box("lab_shelf", l + Vector((3.2, 1.2, 1.2)), (0.4, 1.8, 2.4), M["wood"], col)
    for i in range(4):
        for j in range(5):
            box(f"lab_book{i}{j}", l + Vector((3.15, 0.5 + j * 0.3, 0.4 + i * 0.55)), (0.3, 0.2, 0.32), mat(f"book{(i + j) % 4}", [(0.5, 0.1, 0.1), (0.1, 0.2, 0.45), (0.15, 0.35, 0.15), (0.55, 0.45, 0.2)][(i + j) % 4], 0.7), col)
    ceiling_panels("lab", [-1.5, 1.5], [-1.0, 1.5], l.z + 3.0, col)
    area("lab_key", l + Vector((0.5, -1.5, 2.8)), 2.5, 380, (1.0, 0.98, 0.95), col, tgt=l + Vector((0, 1.5, 1.2)))
    area("lab_fill", l + Vector((-2.5, -1.0, 2.0)), 2.0, 140, (0.85, 0.9, 1.0), col, tgt=l + Vector((0, 1.5, 1.4)))

# ======================= COUCH ROOM (viewer) =======================
COUCH = Vector((800, 0, 0))
SEAT_Z = 0.46
def couch_room(col):
    c = COUCH
    room("cr", c, 5, 5, 2.6, mat("cr_wall", (0.62, 0.6, 0.66), 0.85, noise=(60, 0.05)), M["carpet"], col)
    box("cr_couch_base", c + Vector((0, 1.3, 0.22)), (2.2, 0.9, 0.44), mat("cr_couch", (0.25, 0.28, 0.35), 0.9, noise=(150, 0.12)), col, bevel=0.04)
    box("cr_couch_back", c + Vector((0, 1.68, 0.7)), (2.2, 0.25, 0.65), mat("cr_couch", (0.25, 0.28, 0.35), 0.9), col, bevel=0.06)
    for sx in (-1, 1):
        box(f"cr_arm{sx}", c + Vector((sx * 1.0, 1.3, 0.55)), (0.22, 0.9, 0.3), mat("cr_couch", (0.25, 0.28, 0.35), 0.9), col, bevel=0.06)
    for sx in (-0.52, 0.52):
        box(f"cr_cush{sx}", c + Vector((sx, 1.24, 0.47)), (1.0, 0.75, 0.1), mat("cr_couch", (0.25, 0.28, 0.35), 0.9), col, bevel=0.04)
    box("cr_table", c + Vector((0, 0.3, 0.42)), (1.1, 0.55, 0.04), M["wood"], col)
    for dx in (-0.5, 0.5):
        for dy in (-0.22, 0.22):
            box(f"cr_tleg{dx}{dy}", c + Vector((dx, 0.3 + dy, 0.2)), (0.04, 0.04, 0.4), M["wood_dark"], col)
    from chars import lemon_slice_mat
    sl = add_prim("cyl", "cr_lemon_slice", loc=c + Vector((0.25, 0.25, 0.445)), scale=(0.035, 0.035, 0.004), m=lemon_slice_mat(), col=col, vertices=32)
    cyl("cr_glass", c + Vector((-0.3, 0.32, 0.5)), 0.035, 0.12, M["glass"], col)
    box("cr_window", c + Vector((-1.6, -2.46, 1.5)), (1.2, 0.04, 1.0), mat("day_win", (0.6, 0.75, 0.9), 0.2, emit=(0.75, 0.85, 1.0), estr=3), col)
    box("cr_shelf", c + Vector((2.2, 1.5, 0.9)), (0.4, 1.0, 1.8), M["wood"], col)
    area("cr_key", c + Vector((1.2, -0.8, 2.4)), 2.0, 260, (1.0, 0.95, 0.88), col, tgt=c + Vector((0, 1.2, 0.9)))
    area("cr_fill", c + Vector((-1.6, -1.5, 1.6)), 1.5, 120, (0.85, 0.9, 1.0), col, tgt=c + Vector((0, 1.2, 1.0)))
    bulb = bpy.data.objects.new("idea_bulb", None); col.objects.link(bulb)
    g = add_prim("sphere", "idea_glass", loc=(0, 0, 0.05), scale=(0.07, 0.07, 0.08), m=mat("idea_glow", (1, 0.95, 0.6), 0.2, emit=(1.0, 0.9, 0.4), estr=12), col=col)
    bb = cyl("idea_base", (0, 0, -0.035), 0.03, 0.04, M["metal"], col)
    for o_ in (g, bb): o_.parent = bulb
    return bulb

# ======================= DREAM =======================
DREAM = Vector((900, 0, 0))
def dream(col):
    d = DREAM
    box("dream_floor", d + Vector((0, 0, -0.05)), (40, 40, 0.1), mat("dream_floor", (0.75, 0.8, 0.95), 0.6, emit=(0.6, 0.65, 0.85), estr=0.3), col)
    rnd = random.Random(9)
    for i in range(14):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(5, 9)
        add_prim("sphere", f"dream_cloud{i}", loc=d + Vector((math.cos(a) * r, math.sin(a) * r, rnd.uniform(0.3, 2.5))), scale=(rnd.uniform(0.8, 1.6),) * 3,
                 m=mat("cloud", (0.95, 0.95, 1.0), 0.9, emit=(0.9, 0.9, 1.0), estr=0.4), col=col, segments=16, ring_count=8)
    for i in range(20):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(2.5, 6)
        add_prim("sphere", f"dream_star{i}", loc=d + Vector((math.cos(a) * r, math.sin(a) * r, rnd.uniform(1.5, 3.5))), scale=(0.05, 0.05, 0.05),
                 m=mat("star", (1, 0.9, 0.4), 0.2, emit=(1, 0.85, 0.3), estr=20), col=col, segments=8, ring_count=4)
    area("dream_key", d + Vector((1, -2.5, 3)), 3.0, 400, (1.0, 0.95, 1.0), col, tgt=d + Vector((0, 0, 1)))

def build_all():
    base_mats()
    S = col_("SETS"); P = col_("PROPS")
    out = {}
    out["mug_flash"] = booking(S)
    out["door_hinge"] = apartment(S)
    out["city_sun"] = city(S)
    out["street_sun"] = street(S)
    out["bank1_cams"] = bank(S, BANK1, "b1", mat("b1_wall", (0.7, 0.65, 0.55), 0.7, noise=(50, 0.05)), M["marble"], mat("b1_acc", (0.25, 0.12, 0.06), 0.4), TEX + "bank1_sign.png")
    out["bank2_cams"] = bank(S, BANK2, "b2", mat("b2_wall", (0.55, 0.6, 0.62), 0.7, noise=(50, 0.05)), mat("b2_floor", (0.35, 0.3, 0.28), 0.25, noise=(10, 0.2)), mat("b2_acc", (0.15, 0.2, 0.3), 0.4), TEX + "bank2_sign.png")
    out["tv_screen"] = tv_room(S)
    studio(S); lab(S)
    out["idea_bulb"] = couch_room(S)
    dream(S)
    return out
