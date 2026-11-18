import bpy, math, random
from mathutils import Vector
from lib import *

def bev(o, w=0.02, seg=2):
    m = o.modifiers.new("bev", "BEVEL"); m.width = w; m.segments = seg; m.limit_method = "ANGLE"; return o

def box(name, x0, x1, y0, y1, z0, z1, m, col, bevel=0.0):
    o = add_prim("cube", name, loc=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2), scale=((x1-x0)/2, (y1-y0)/2, (z1-z0)/2), m=m, col=col)
    if bevel: bev(o, bevel)
    return o

def emis(name, color, s): return mat(name, (0.8, 0.8, 0.8), 0.5, emit=color, estr=s)

def area(name, loc, size, energy, color=(1,1,1), col=None, rot=(0,0,0), shape="RECTANGLE", sy=None):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.color = color; l.shape = shape; l.size = size
    if sy: l.size_y = sy
    o = bpy.data.objects.new(name, l); (col or bpy.context.scene.collection).objects.link(o); o.location = loc; o.rotation_euler = rot
    return o

def point(name, loc, energy, color, col=None, r=0.1):
    l = bpy.data.lights.new(name, "POINT"); l.energy = energy; l.color = color; l.shadow_soft_size = r
    o = bpy.data.objects.new(name, l); (col or bpy.context.scene.collection).objects.link(o); o.location = loc; return o

def newcol(name, parent=None):
    c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c); return c

M = {}
def materials():
    M["asphalt"] = mat("asphalt", (0.035, 0.035, 0.038), 0.85, noise=(60, 0.35))
    M["concrete"] = mat("concrete", (0.25, 0.25, 0.24), 0.8, noise=(25, 0.25))
    M["grass"] = mat("dirt", (0.03, 0.035, 0.02), 0.95, noise=(8, 0.4))
    M["line_y"] = mat("line_y", (0.6, 0.45, 0.05), 0.6)
    M["line_w"] = mat("line_w", (0.7, 0.7, 0.7), 0.6)
    M["wall"] = mat("wall", (0.55, 0.53, 0.5), 0.8, noise=(40, 0.1))
    M["wall_in"] = mat("wall_in", (0.42, 0.44, 0.42), 0.7, noise=(40, 0.05))
    M["trim_red"] = mat("trim_red", (0.6, 0.03, 0.02), 0.4)
    M["metal"] = mat("metal", (0.6, 0.6, 0.62), 0.35, metal=0.8)
    M["dark_metal"] = mat("dark_metal", (0.05, 0.05, 0.055), 0.4, metal=0.6)
    M["white_plastic"] = mat("white_plastic", (0.8, 0.8, 0.78), 0.35)
    M["black_plastic"] = mat("black_plastic", (0.02, 0.02, 0.02), 0.35)
    g = mat("glass", (0.8, 0.9, 0.95), 0.03); b = g.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.45
    M["glass"] = g
    fl = bpy.data.materials.new("floor_tiles"); fl.use_nodes = True; nt = fl.node_tree; bs = nt.nodes["Principled BSDF"]
    ch = nt.nodes.new("ShaderNodeTexChecker"); ch.inputs["Scale"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.66, 1.66, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ch.inputs["Vector"])
    ch.inputs["Color1"].default_value = (0.62, 0.62, 0.6, 1); ch.inputs["Color2"].default_value = (0.5, 0.52, 0.5, 1)
    nt.links.new(ch.outputs["Color"], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.25
    M["floor"] = fl
    M["counter"] = mat("counter_wood", (0.32, 0.18, 0.09), 0.5, noise=(30, 0.2))
    M["counter_top"] = mat("counter_top", (0.12, 0.12, 0.13), 0.25, noise=(80, 0.15))
    M["shelf"] = mat("shelf", (0.3, 0.31, 0.33), 0.45, metal=0.3)
    M["tube"] = emis("tube", (0.85, 0.95, 1.0), 6)
    M["canopy_light"] = emis("canopy_light", (1, 0.98, 0.92), 6)
    M["sign_red"] = emis("sign_red", (1.0, 0.08, 0.03), 6)
    M["sign_white"] = emis("sign_white", (1, 1, 1), 8)
    M["sign_green"] = emis("sign_green", (0.1, 1.0, 0.25), 6)
    M["screen"] = emis("screen", (0.2, 0.6, 1.0), 3)
    M["fridge_glow"] = emis("fridge_glow", (0.85, 0.95, 1.0), 1.5)
    M["cash"] = mat("cash", (0.36, 0.5, 0.3), 0.7, noise=(300, 0.2))
    M["duffel"] = mat("duffel", (0.02, 0.02, 0.025), 0.65, noise=(200, 0.2))
    M["cardboard"] = mat("cardboard", (0.55, 0.4, 0.22), 0.85, noise=(100, 0.15))
    M["ink"] = mat("ink", (0.02, 0.02, 0.02), 0.5)
    M["tape"] = mat("tape", (0.95, 0.75, 0.0), 0.4)
    M["cup"] = mat("cup", (0.85, 0.85, 0.82), 0.4)
    M["coffee"] = mat("coffee", (0.05, 0.02, 0.01), 0.1)
    M["police_blue"] = mat("police_body", (0.02, 0.03, 0.08), 0.25, metal=0.5)
    M["police_white"] = mat("police_white", (0.85, 0.85, 0.85), 0.25, metal=0.4)
    M["tyre"] = mat("tyre", (0.015, 0.015, 0.015), 0.8)
    M["red_light"] = emis("red_light", (1, 0.02, 0.02), 40)
    M["blue_light"] = emis("blue_light", (0.05, 0.15, 1), 40)
    M["streetlamp"] = emis("streetlamp", (1, 0.6, 0.25), 25)
    M["snack"] = [mat(f"snack{i}", c, 0.25, noise=(90, 0.35)) for i, c in enumerate([(0.55,0.03,0.02),(0.02,0.08,0.4),(0.7,0.42,0.01),(0.03,0.3,0.06),(0.35,0.12,0.02),(0.3,0.01,0.2),(0.03,0.03,0.03),(0.6,0.6,0.55)])]

def road(col):
    o = add_prim("plane", "ground", loc=(0, 100, -0.01), scale=(400, 400, 1), m=M["grass"], col=col)
    box("road", -4, 4, -300, 400, -0.02, 0.0, M["asphalt"], col)
    for y in range(-300, 400, 6):
        box(f"dash{y}", -0.07, 0.07, y, y + 3, 0.0, 0.004, M["line_y"], col)
    box("edgeL", -3.9, -3.75, -300, 400, 0.0, 0.004, M["line_w"], col)
    box("edgeR", 3.75, 3.9, -300, 400, 0.0, 0.004, M["line_w"], col)
    for i, y in enumerate(range(-120, 400, 45)):  # street lamps, west side
        p = add_prim("cyl", f"lamp_pole{i}", loc=(-5.2, y, 3.5), scale=(0.08, 0.08, 3.5), m=M["dark_metal"], col=col, vertices=12)
        a = box(f"lamp_arm{i}", -5.2, -3.6, y - 0.05, y + 0.05, 6.9, 7.0, M["dark_metal"], col)
        h = box(f"lamp_head{i}", -3.9, -3.3, y - 0.18, y + 0.18, 6.8, 6.92, M["streetlamp"], col)
        l = bpy.data.lights.new(f"lamp_l{i}", "SPOT"); l.energy = 2500; l.color = (1, 0.6, 0.3); l.spot_size = math.radians(110); l.spot_blend = 0.6
        lo = bpy.data.objects.new(f"lamp_l{i}", l); col.objects.link(lo); lo.location = (-3.6, y, 6.7)

def pump(name, x, y, col):
    box(name + "_island", x - 0.7, x + 0.7, y - 1.6, y + 1.6, 0, 0.18, M["concrete"], col, bevel=0.03)
    b = box(name + "_body", x - 0.35, x + 0.35, y - 0.5, y + 0.5, 0.18, 1.9, M["white_plastic"], col, bevel=0.03)
    box(name + "_top", x - 0.38, x + 0.38, y - 0.53, y + 0.53, 1.9, 2.15, M["trim_red"], col, bevel=0.02)
    for s in (-1, 1):
        box(name + f"_scr{s}", x + s * 0.351, x + s * 0.352 + s * 0.005, y - 0.25, y + 0.25, 1.3, 1.6, M["screen"], col)
        box(name + f"_noz{s}", x + s * 0.36, x + s * 0.43, y + 0.25, y + 0.33, 0.9, 1.2, M["black_plastic"], col, bevel=0.01)
    for s in (-1, 1):  # bollards
        add_prim("cyl", name + f"_bol{s}", loc=(x, y + s * 1.4, 0.6), scale=(0.08, 0.08, 0.45), m=M["sign_red"] if False else M["trim_red"], col=col, vertices=16)

def station(prefix, col, sign_text, sign_mat):
    """station centred so store front wall is at x=16; road at x=0"""
    box(prefix + "apron", 4, 26, -13, 13, -0.01, 0.02, M["concrete"], col)
    # canopy
    for px in (6, 12):
        for py in (-5, 5):
            add_prim("cube", prefix + f"pillar{px}{py}", loc=(px, py, 2.6), scale=(0.2, 0.2, 2.6), m=M["white_plastic"], col=col)
    box(prefix + "canopy", 4.5, 13.5, -7.5, 7.5, 5.2, 5.9, M["white_plastic"], col, bevel=0.05)
    box(prefix + "canopy_band", 4.45, 13.55, -7.55, 7.55, 5.45, 5.85, M["trim_red"], col)
    for lx in (6.5, 9, 11.5):
        for ly in (-5.5, -2, 2, 5.5):
            box(prefix + f"cl{lx}{ly}", lx - 0.5, lx + 0.5, ly - 0.5, ly + 0.5, 5.18, 5.2, M["canopy_light"], col)
    area(prefix + "canopy_area", (9, 0, 5.1), 8, 1300, (1, 0.97, 0.9), col, sy=14)
    pump(prefix + "pumpA", 9, -3, col); pump(prefix + "pumpB", 9, 3, col)
    # store shell: front x=16, back x=25, y -6..6, h 3.6
    W, H, T = 0.15, 3.6, 0.15
    box(prefix + "floor", 16, 25, -6, 6, 0.0, 0.02, M["floor"], col)
    box(prefix + "roof", 15.8, 25.2, -6.2, 6.2, H, H + 0.4, M["wall"], col)
    box(prefix + "back", 25, 25 + T, -6, 6, 0, H, M["wall_in"], col)
    box(prefix + "sideL", 16, 25, -6 - T, -6, 0, H, M["wall_in"], col)
    box(prefix + "sideR", 16, 25, 6, 6 + T, 0, H, M["wall_in"], col)
    box(prefix + "ceil", 16, 25, -6, 6, H - 0.02, H, M["white_plastic"], col)
    # front wall with windows (y -5..-1, 1..5 from z .6 to 2.8) and door (y -0.7..0.7 up to 2.4)
    fx0, fx1 = 16 - T, 16
    box(prefix + "f_low_l", fx0, fx1, -6, -0.7, 0, 0.6, M["wall"], col)
    box(prefix + "f_low_r", fx0, fx1, 0.7, 6, 0, 0.6, M["wall"], col)
    box(prefix + "f_top", fx0, fx1, -6, 6, 2.8, H, M["wall"], col)
    box(prefix + "f_door_top", fx0, fx1, -0.7, 0.7, 2.4, 2.8, M["wall"], col)
    for y0, y1 in ((-6, -5.0), (-1.0, -0.7), (0.7, 1.0), (5.0, 6)):
        box(prefix + f"f_col{y0}", fx0, fx1, y0, y1, 0.6, 2.8, M["wall"], col)
    box(prefix + "winL", fx0 + 0.06, fx1 - 0.06, -5, -1, 0.6, 2.8, M["glass"], col)
    box(prefix + "winR", fx0 + 0.06, fx1 - 0.06, 1, 5, 0.6, 2.8, M["glass"], col)
    box(prefix + "f_sign_band", fx0 - 0.1, fx0, -6, 6, 2.85, 3.55, M["trim_red"], col)
    # interior lights
    for lx in (18, 21, 23.5):
        for ly in (-3.5, 0, 3.5):
            box(prefix + f"tube{lx}{ly}", lx - 0.6, lx + 0.6, ly - 0.15, ly + 0.15, H - 0.06, H - 0.02, M["tube"], col)
    area(prefix + "store_area", (20.5, 0, H - 0.1), 8, 260, (0.9, 0.97, 1.0), col, sy=11)
    # counter along y at x 20.15..20.85, y -4.6..-1.2
    box(prefix + "counter", 20.2, 20.7, -4.6, -1.2, 0, 0.96, M["counter"], col, bevel=0.01)
    box(prefix + "countertop", 20.1, 20.95, -4.7, -1.1, 0.96, 1.0, M["counter_top"], col, bevel=0.005)
    # shelves (aisles along x)
    random.seed(len(prefix))
    for sy_ in (1.6, 3.8):
        box(prefix + f"shelf{sy_}", 17.4, 22.4, sy_ - 0.35, sy_ + 0.35, 0, 1.5, M["shelf"], col)
        for lvl in (0.35, 0.75, 1.15, 1.52):
            for side in (-1, 1):
                x = 17.5
                while x < 22.2:
                    w = random.uniform(0.06, 0.12); hgt = random.uniform(0.1, 0.24) if lvl < 1.5 else random.uniform(0.08, 0.16)
                    d_ = random.uniform(0.12, 0.2); ya, yb = (sy_ + 0.35 - d_, sy_ + 0.33) if side > 0 else (sy_ - 0.33, sy_ - 0.35 + d_)
                    box(prefix + "sn", x, x + w - 0.02, ya, yb, lvl, lvl + hgt, random.choice(M["snack"]), col)
                    x += w
    # fridges along back wall at y 0.5..5.5
    box(prefix + "fridge", 24.3, 25, 0.5, 5.5, 0, 2.3, M["dark_metal"], col)
    box(prefix + "fridge_glow", 24.28, 24.3, 0.6, 5.4, 0.15, 2.2, M["fridge_glow"], col)
    for i in range(6):
        box(prefix + f"fd{i}", 24.25, 24.28, 0.5 + i * 0.833, 0.53 + i * 0.833, 0.1, 2.25, M["metal"], col)
    # back shelf behind counter (cigarettes) at x 24.6..25, y -5.5..-1
    box(prefix + "backshelf", 24.55, 25, -5.5, -1.0, 0.9, 2.3, M["counter"], col)
    for r in range(4):
        for i in range(14):
            yy = -5.4 + i * 0.31
            box(prefix + f"cig{r}{i}", 24.5, 24.6, yy, yy + 0.25, 1.0 + r * 0.32, 1.0 + r * 0.32 + 0.22, random.choice(M["snack"]), col)
    return col

def coffee_machine(prefix, col):
    box(prefix + "coffee_table", 17.0, 17.6, -5.9, -4.4, 0, 0.9, M["counter"], col)
    box(prefix + "coffee_mach", 17.05, 17.5, -5.6, -5.0, 0.9, 1.65, M["black_plastic"], col, bevel=0.02)
    box(prefix + "coffee_disp", 17.1, 17.45, -5.55, -5.05, 1.5, 1.62, M["metal"], col)
    box(prefix + "coffee_scr", 17.501, 17.505, -5.45, -5.15, 1.4, 1.55, M["screen"], col)

def clock(col):
    c = add_prim("cyl", "clock_face", loc=(24.97, -2.9, 2.75), rot=(0, math.radians(90), 0), scale=(0.28, 0.28, 0.02), m=M["white_plastic"], col=col, vertices=48)
    r = add_prim("torus", "clock_rim", loc=(24.95, -2.9, 2.75), rot=(0, math.radians(90), 0), m=M["black_plastic"], col=col, major_radius=0.28, minor_radius=0.025)
    for i in range(12):
        a = i * math.pi / 6
        box(f"tick{i}", 24.945, 24.95, -2.9 + math.sin(a) * 0.23 - 0.01, -2.9 + math.sin(a) * 0.23 + 0.01, 2.75 + math.cos(a) * 0.23 - 0.025, 2.75 + math.cos(a) * 0.23 + 0.025, M["ink"], col)
    hands = {}
    for nm, L, wd in (("hour", 0.15, 0.022), ("minute", 0.22, 0.014)):
        piv = bpy.data.objects.new("clock_" + nm, None); col.objects.link(piv); piv.location = (24.93 - (0.006 if nm == "minute" else 0), -2.9, 2.75)
        hnd = box("clockhand_" + nm, -0.003, 0.003, -wd / 2, wd / 2, -0.02, L, M["ink"], col); hnd.parent = piv
        hands[nm] = piv
    return hands

def register(col):
    """register on counter at x 20.5, y -2.3, operator side +x. drawer slides +x"""
    reg = bpy.data.objects.new("register", None); col.objects.link(reg); reg.location = (20.5, -2.3, 1.0)
    body = box("reg_body", -0.22, 0.22, -0.2, 0.2, 0.08, 0.2, M["dark_metal"], col, bevel=0.01); body.parent = reg
    base = box("reg_base", -0.24, 0.24, -0.22, 0.22, 0.0, 0.08, M["dark_metal"], col, bevel=0.005); base.parent = reg
    scr = box("reg_screen", 0.02, 0.05, -0.15, 0.15, 0.22, 0.42, M["black_plastic"], col, bevel=0.005); scr.parent = reg
    scr2 = box("reg_screen_glow", 0.051, 0.053, -0.13, 0.13, 0.24, 0.4, M["screen"], col); scr2.parent = reg
    nk = box("reg_neck", -0.02, 0.02, -0.03, 0.03, 0.2, 0.25, M["dark_metal"], col); nk.parent = reg
    kp = box("reg_keys", 0.08, 0.2, -0.15, 0.15, 0.2, 0.215, M["black_plastic"], col); kp.parent = reg
    # drawer (opens toward +x); tray with cash; handle on +x face
    dr = bpy.data.objects.new("drawer", None); col.objects.link(dr); dr.parent = reg; dr.location = (0, 0, 0)
    tray = box("drawer_box", -0.2, 0.245, -0.19, 0.19, 0.01, 0.075, M["dark_metal"], col); tray.parent = dr
    hdl = box("drawer_handle", 0.245, 0.255, -0.08, 0.08, 0.035, 0.05, M["metal"], col); hdl.parent = dr
    inside = box("drawer_inside", -0.18, 0.23, -0.17, 0.17, 0.073, 0.0755, M["black_plastic"], col); inside.parent = dr
    cash = []
    for i in range(4):
        b = box(f"drawer_cash{i}", -0.1, 0.08, -0.16 + i * 0.08, -0.16 + i * 0.08 + 0.065, 0.0755, 0.088, M["cash"], col); b.parent = dr; cash.append(b)
    return reg, dr, cash

def bill_stack(name, col, n=1):
    o = box(name, -0.078, 0.078, -0.033, 0.033, 0, 0.012 * n, M["cash"], col, bevel=0.002)
    band = box(name + "_band", -0.012, 0.012, -0.034, 0.034, -0.0005, 0.012 * n + 0.0005, M["white_plastic"], col); band.parent = o
    return o

def duffel(col):
    d = add_prim("cyl", "duffel", rot=(0, math.radians(90), 0), scale=(0.13, 0.13, 0.26), m=M["duffel"], col=col, vertices=24)
    bpy.ops.object.select_all(action="DESELECT"); d.select_set(True); bpy.context.view_layer.objects.active = d
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for v in d.data.vertices: v.co.z += 0.13   # origin at the bottom centre: bag rests on its origin
    bev(d, 0.045, 4)
    zip_ = box("duffel_zip", -0.23, 0.23, -0.008, 0.008, 0.255, 0.265, M["metal"], col); zip_.parent = d; zip_.matrix_parent_inverse = d.matrix_world.inverted()
    hd = add_prim("torus", "duffel_handle", loc=(0, 0, 0.28), rot=(math.radians(90), 0, 0), m=M["duffel"], col=col, major_radius=0.07, minor_radius=0.013)
    hd.scale = (1, 1.3, 1); hd.parent = d; hd.matrix_parent_inverse = d.matrix_world.inverted()
    return d

def cup(col):
    c = bpy.data.objects.new("cup", None); col.objects.link(c)
    b = add_prim("cyl", "cup_body", loc=(0, 0, 0.06), scale=(0.04, 0.04, 0.06), m=M["cup"], col=col, vertices=24); b.parent = c
    sl = add_prim("cyl", "cup_sleeve", loc=(0, 0, 0.06), scale=(0.0415, 0.0415, 0.03), m=M["cardboard"], col=col, vertices=24); sl.parent = c
    lid = add_prim("cyl", "cup_lid", loc=(0, 0, 0.123), scale=(0.043, 0.043, 0.006), m=M["black_plastic"], col=col, vertices=24); lid.parent = c
    return c

def sign(col):
    s = bpy.data.objects.new("sign", None); col.objects.link(s)
    b = box("sign_board", -0.3, 0.3, -0.006, 0.006, -0.18, 0.18, M["cardboard"], col, bevel=0.003); b.parent = s
    t1 = text_obj("sign_t1", "SAFETY", 0.11, (0, -0.008, 0.06), (math.pi / 2, 0, 0), M["ink"], col); t1.parent = s
    t2 = text_obj("sign_t2", "REASONS", 0.11, (0, -0.008, -0.07), (math.pi / 2, 0, 0), M["ink"], col); t2.parent = s
    return s

def police_car(name, loc, rot_z, col):
    root = bpy.data.objects.new(name, None); col.objects.link(root); root.location = loc; root.rotation_euler = (0, 0, rot_z)
    parts = [box(name + "_low", -2.3, 2.3, -0.9, 0.9, 0.3, 0.95, M["police_blue"], col, bevel=0.12),
             box(name + "_doors", -1.0, 1.0, -0.905, 0.905, 0.45, 0.85, M["police_white"], col, bevel=0.05),
             box(name + "_cab", -1.2, 0.9, -0.8, 0.8, 0.95, 1.45, M["police_blue"], col, bevel=0.15),
             box(name + "_win", -1.15, 0.85, -0.81, 0.81, 1.0, 1.4, M["glass"], col, bevel=0.1),
             box(name + "_bar", -0.4, 0.4, -0.55, 0.55, 1.45, 1.5, M["black_plastic"], col)]
    r = box(name + "_red", -0.35, 0.35, -0.52, -0.05, 1.5, 1.6, M["red_light"], col, bevel=0.03)
    b = box(name + "_blue", -0.35, 0.35, 0.05, 0.52, 1.5, 1.6, M["blue_light"], col, bevel=0.03)
    parts += [r, b]
    for wx in (-1.45, 1.45):
        for wy in (-0.85, 0.85):
            parts.append(add_prim("cyl", name + f"_w{wx}{wy}", loc=(wx, wy, 0.35), rot=(math.pi / 2, 0, 0), scale=(0.35, 0.35, 0.12), m=M["tyre"], col=col, vertices=24))
    for s in (-1, 1):
        parts.append(box(name + f"_hl{s}", 2.28, 2.31, s * 0.6 - 0.15, s * 0.6 + 0.15, 0.7, 0.82, M["sign_white"], col))
    for p in parts: p.parent = root
    lr = point(name + "_lr", (0, -0.3, 1.9), 0, (1, 0.05, 0.05), col, 0.2); lr.parent = root
    lb = point(name + "_lb", (0, 0.3, 1.9), 0, (0.1, 0.25, 1), col, 0.2); lb.parent = root
    return root, r, b, lr, lb

def subscribe_button(name, loc, rot_z, size, col, tilt=0.0):
    """red rounded button with white SUBSCRIBE text; faces local -Y before rot_z"""
    root = bpy.data.objects.new(name, None); col.objects.link(root); root.location = loc; root.rotation_euler = (tilt, 0, rot_z)
    red = M.setdefault("sub_red", mat("sub_red", (0.8, 0.0, 0.0), 0.35, emit=(1, 0.02, 0.02), estr=1.2))
    wht = M.setdefault("sub_white", mat("sub_white", (1, 1, 1), 0.3, emit=(1, 1, 1), estr=2.5))
    b = box(name + "_btn", -size * 2.1, size * 2.1, 0, size * 0.12, -size * 0.55, size * 0.55, red, col)
    bev(b, size * 0.3, 6); b.parent = root
    t = text_obj(name + "_txt", "SUBSCRIBE", size * 0.62, (0, -0.002 - size * 0.01, 0), (math.pi / 2, 0, 0), wht, col); t.parent = root
    return root

def subscribe_buttons(s1, s2c, world):
    out = []
    # facing -x means rot_z = -pi/2 ; facing +x = pi/2 ; facing +y = pi ; facing -y = 0
    out.append(subscribe_button("sub_window", (15.98, -3.3, 2.1), -math.pi / 2, 0.22, s1))          # in store window, visible from forecourt
    out.append(subscribe_button("sub_pump", (8.64, -3.0, 0.75), -math.pi / 2, 0.07, s1))            # sticker on pump A
    out.append(subscribe_button("sub_backwall", (24.93, -4.6, 2.62), -math.pi / 2, 0.15, s1))       # behind the clerk, near the clock
    out.append(subscribe_button("sub_fridge", (24.95, 3.0, 2.9), -math.pi / 2, 0.2, s1))          # neon above the fridges
    out.append(subscribe_button("sub_sidewall", (18.6, -5.97, 2.2), 0.0 + math.pi, 0.18, s1))      # side wall by the coffee machine
    out.append(subscribe_button("sub_pillar", (5.79, 5.0, 2.6), -math.pi / 2, 0.08, s1))           # canopy pillar
    # roadside billboard on the approach road
    for px in (-0.9, 0.9):
        add_prim("cyl", f"bb_pole{px}", loc=(-9 + px, -40, 2.5), scale=(0.1, 0.1, 2.5), m=M["dark_metal"], col=world, vertices=12)
    box("bb_board", -11.2, -6.8, -40.1, -39.9, 4.2, 6.6, M["black_plastic"], world)
    out.append(subscribe_button("sub_billboard", (-9.0, -40.12, 5.4), 0.0, 0.5, world))
    out.append(subscribe_button("sub_s2_billboard", (-9.0, 150, 5.4), 0.0, 0.5, s2c))
    for px in (-0.9, 0.9):
        add_prim("cyl", f"bb2_pole{px}", loc=(-9 + px, 150.12, 2.5), scale=(0.1, 0.1, 2.5), m=M["dark_metal"], col=s2c, vertices=12)
    box("bb2_board", -11.2, -6.8, 150.02, 150.22, 4.2, 6.6, M["black_plastic"], s2c)
    return out

def build_all():
    materials()
    world = newcol("WORLD"); s1 = newcol("STATION1"); props = newcol("PROPS"); s2c = newcol("STATION2_EXTRA")
    road(world)
    station("s1_", s1, "GAS & GO", M["sign_red"])
    coffee_machine("s1_", s1)
    # station 2 = instance of station 1, 190 m down the road (+y)
    inst = bpy.data.objects.new("station2", None); inst.instance_type = "COLLECTION"; inst.instance_collection = s1
    world.objects.link(inst); inst.location = (0, 190, 0)
    # signs (unique per station)
    text_obj("s1_signtxt", "GAS & GO  24/7", 0.5, (15.6, 0, 3.2), (math.pi / 2, 0, -math.pi / 2), M["sign_white"], world, extrude=0.02)
    text_obj("s2_signtxt", "FUEL STOP", 0.5, (15.6, 190, 3.2), (math.pi / 2, 0, -math.pi / 2), M["sign_green"], s2c, extrude=0.02)
    text_obj("s1_canopytxt", "GAS & GO", 0.45, (4.4, 0, 5.55), (math.pi / 2, 0, -math.pi / 2), M["sign_white"], world, extrude=0.02)
    text_obj("s2_canopytxt", "FUEL STOP", 0.45, (4.4, 190, 5.55), (math.pi / 2, 0, -math.pi / 2), M["sign_green"], s2c, extrude=0.02)
    for name, y, m in (("s1", 0, M["sign_red"]), ("s2", 190, M["sign_green"])):
        add_prim("cyl", name + "_pole", loc=(5, y - 11, 3.5), scale=(0.15, 0.15, 3.5), m=M["dark_metal"], col=world, vertices=12)
        box(name + "_pricebox", 4.85, 5.15, y - 12.3, y - 9.7, 6.2, 8.2, M["black_plastic"], world, bevel=0.03)
        text_obj(name + "_price", "24 HR\nGAS\n3.49", 0.42, (4.83, y - 11, 7.2), (math.pi / 2, 0, -math.pi / 2), m, world, extrude=0.01)
    subscribe_buttons(s1, s2c, world)
    # other props
    hands = clock(props)
    reg, drawer, cash = register(props)
    cp = cup(props); cp.location = (20.75, -3.3, 1.0)
    sg = sign(props)
    df = duffel(props)
    stool = add_prim("cyl", "stool_seat", loc=(21.35, -2.9, 0.7), scale=(0.2, 0.2, 0.03), m=M["black_plastic"], col=props, vertices=24)
    stool_leg = add_prim("cyl", "stool_leg", loc=(21.35, -2.9, 0.35), scale=(0.025, 0.025, 0.34), m=M["metal"], col=props, vertices=12)
    stool_base = add_prim("cyl", "stool_base", loc=(21.35, -2.9, 0.015), scale=(0.22, 0.22, 0.015), m=M["metal"], col=props, vertices=24)
    sc = bpy.context.scene
    # security camera in corner
    box("seccam_mount", 24.9, 25.0, -5.95, -5.85, 3.3, 3.55, M["white_plastic"], props)
    cam = box("seccam", 24.55, 24.95, -5.85, -5.7, 3.25, 3.37, M["white_plastic"], props, bevel=0.02); cam.rotation_euler = (0, math.radians(20), math.radians(-35))
    point("seccam_led", (24.55, -5.75, 3.31), 0.3, (1, 0, 0), props, 0.01)
    # tape + police
    tape = []
    for i, (z, ang) in enumerate(((1.1, 6), (1.45, -7))):
        t = box(f"tape{i}", -0.004, 0.004, -1.6, 1.6, -0.04, 0.04, M["tape"], s2c); t.location = (15.75, 190, z); t.rotation_euler = (math.radians(ang), 0, 0)
        for k in range(3):
            tt = text_obj(f"tapetxt{i}{k}", "POLICE LINE", 0.055, (-0.006, -1.0 + k * 1.0, 0), (math.pi / 2, 0, -math.pi / 2), M["ink"], s2c); tt.parent = t
        tape.append(t)
    cars = [police_car("pcar1", (8.5, 182.5, 0), math.radians(25), s2c), police_car("pcar2", (12.5, 196.5, 0), math.radians(-160), s2c)]
    return dict(hands=hands, reg=reg, drawer=drawer, cash=cash, cup=cp, sign=sg, duffel=df, cars=cars, tape=tape, s2=inst)

def night_world():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("night"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexGradient"); tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, math.radians(-90), 0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], sky.inputs["Vector"])
    nt.links.new(sky.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    ramp.color_ramp.elements[0].color = (0.006, 0.012, 0.035, 1); ramp.color_ramp.elements[1].color = (0.02, 0.035, 0.08, 1)
    bg.inputs["Strength"].default_value = 1.0
    moon = bpy.data.objects.new("moon", bpy.data.lights.new("moon", "SUN")); sc.collection.objects.link(moon)
    moon.data.energy = 0.6; moon.data.color = (0.55, 0.65, 1.0); moon.rotation_euler = (math.radians(50), 0, math.radians(-60)); moon.data.angle = math.radians(1)
    return dict(world=w, bg=bg, ramp=ramp, moon=moon)
