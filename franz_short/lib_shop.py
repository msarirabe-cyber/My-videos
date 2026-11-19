"""Franz Reichelt's tailor shop, Paris 1912 (built in code). Floor z=0. Franz sews facing -X (toward the window).
Machine table centred at the origin, long axis along Y; handwheel on the operator's right (+Y), needle on the left (-Y)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
import lib_paris as LP

TABLE_TOP = 0.74
BED_Z = TABLE_TOP + 0.04          # top of the machine bed plate
NEEDLE = Vector((-0.02, -0.13, BED_Z))
SEAT_X = 0.62


def mat(name, col, rough=0.5, metal=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1); b.inputs["Emission Strength"].default_value = emit[1]
    return m


def box(coll, name, c, s, m, bevel=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = c; coll.objects.link(o); o.data.materials.append(m)
    if bevel: bv = o.modifiers.new("b", 'BEVEL'); bv.width = bevel; bv.segments = 2
    return o


def cyl(coll, name, c, r, d, m, rot=(0, 0, 0), seg=24):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=d)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = c; o.rotation_euler = rot; coll.objects.link(o); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def mat_wallpaper():
    m = bpy.data.materials.new("Wallpaper"); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links; b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord"); wv = n.new("ShaderNodeTexWave"); wv.bands_direction = 'X'
    wv.inputs["Scale"].default_value = 9; wv.inputs["Distortion"].default_value = 0
    mp = n.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(90))
    l.new(tc.outputs["Object"], mp.inputs["Vector"]); l.new(mp.outputs["Vector"], wv.inputs["Vector"])
    r = n.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (0.10, 0.13, 0.09, 1); r.color_ramp.elements[1].color = (0.17, 0.20, 0.14, 1)
    l.new(wv.outputs["Fac"], r.inputs["Fac"]); l.new(r.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.8
    return m


def mat_boards():
    m = bpy.data.materials.new("ShopFloor"); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links; b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord"); br = n.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = 1.8; br.inputs["Row Height"].default_value = 0.14
    br.inputs["Mortar Size"].default_value = 0.004
    br.inputs["Color1"].default_value = (0.16, 0.085, 0.04, 1); br.inputs["Color2"].default_value = (0.12, 0.065, 0.03, 1)
    br.inputs["Mortar"].default_value = (0.03, 0.02, 0.01, 1)
    l.new(tc.outputs["Object"], br.inputs["Vector"]); l.new(br.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.55
    return m


def build_shop(sc):
    coll = bpy.data.collections.new("Shop"); sc.collection.children.link(coll)
    rnd = random.Random(5)
    wall = mat_wallpaper(); floor = mat_boards()
    wood = mat("DarkWood", (0.07, 0.035, 0.015), 0.45); oak = mat("Oak", (0.22, 0.12, 0.05), 0.5)
    black = mat("Japan", (0.006, 0.006, 0.007), 0.18); gold = mat("GoldDecal", (0.8, 0.6, 0.25), 0.3, 1.0)
    steel = mat("Steel", (0.6, 0.6, 0.62), 0.25, 1.0); iron = mat("CastIron", (0.02, 0.02, 0.02), 0.6, 0.6)
    W, D, H = 6.0, 5.0, 3.2
    objs = {}
    objs["floor"] = box(coll, "ShopFloor", (0, 0, -0.02), (W, D, 0.04), floor)
    box(coll, "Ceiling", (0, 0, H + 0.02), (W, D, 0.04), mat("Plaster", (0.55, 0.52, 0.46), 0.9))
    box(coll, "WallBack", (0, D / 2 + 0.05, H / 2), (W, 0.1, H), wall)
    box(coll, "WallRight", (W / 2 + 0.05, 0, H / 2), (0.1, D, H), wall)
    box(coll, "WallFront", (0, -D / 2 - 0.05, H / 2), (W, 0.1, H), wall)
    # left wall (x = -3) with a big shop window (1.2 .. 3.0 high, -1.6 .. 1.6 wide)
    box(coll, "WallLeftLow", (-W / 2 - 0.05, 0, 0.45), (0.1, D, 0.9), wood)
    box(coll, "WallLeftTop", (-W / 2 - 0.05, 0, 3.1), (0.1, D, 0.2), wall)
    for sy in (-1, 1):
        box(coll, f"WallLeftSide{sy}", (-W / 2 - 0.05, sy * 2.05, 2.0), (0.1, 0.9, 2.2), wall)
    for k in range(5):     # window mullions
        box(coll, f"Mullion{k}", (-W / 2 - 0.02, -1.6 + k * 0.8, 2.0), (0.06, 0.05, 2.2), wood)
    box(coll, "Transom", (-W / 2 - 0.02, 0, 2.35), (0.06, 3.2, 0.05), wood)
    glass = bpy.data.materials.new("Glass"); glass.use_nodes = True
    gb = glass.node_tree.nodes["Principled BSDF"]; gb.inputs["Transmission Weight"].default_value = 1.0; gb.inputs["Roughness"].default_value = 0.02
    box(coll, "WindowGlass", (-W / 2 - 0.03, 0, 2.0), (0.01, 3.2, 2.2), glass)
    # the street outside: a Haussmann facade across the road
    import lib_paris
    walls = lib_paris.MeshBuilder(); roofs = lib_paris.MeshBuilder()
    for k in range(4):
        y0 = -9 + k * 6
        pts = [Vector((-14, y0)), Vector((-14, y0 + 6)), Vector((-24, y0 + 6)), Vector((-24, y0))]
        lib_paris.building(walls, roofs, pts, rnd.choice((17.5, 18.5, 19.5)), rnd=rnd)
    walls.obj("StreetFacade", lib_paris.mat_facade(), coll); roofs.obj("StreetRoofs", lib_paris.mat_zinc(), coll)
    box(coll, "Street", (-10, 0, -0.03), (16, 30, 0.02), mat("Cobble", (0.05, 0.05, 0.05), 0.8))
    # daylight through the window
    sun = bpy.data.lights.new("WindowLight", 'AREA'); sun.energy = 1600; sun.size = 3.2; sun.color = (0.85, 0.9, 1.0)
    so = bpy.data.objects.new("WindowLight", sun); so.location = (-4.5, 0, 2.4); so.rotation_euler = (0, math.radians(-75), 0); coll.objects.link(so)
    lamp = bpy.data.lights.new("HangingLamp", 'POINT'); lamp.energy = 110; lamp.color = (1.0, 0.78, 0.5); lamp.shadow_soft_size = 0.08
    lo = bpy.data.objects.new("HangingLamp", lamp); lo.location = (0.3, 0.2, 2.25); coll.objects.link(lo)
    cyl(coll, "LampCord", (0.3, 0.2, 2.75), 0.006, 0.9, black)
    shade = cyl(coll, "LampShade", (0.3, 0.2, 2.33), 0.17, 0.12, mat("Shade", (0.25, 0.32, 0.18), 0.4))
    # shelves of fabric rolls on the back wall
    for row in range(4):
        z = 0.5 + row * 0.6
        box(coll, f"Shelf{row}", (0.4, D / 2 - 0.25, z), (4.0, 0.45, 0.04), wood)
        x = -1.5
        while x < 2.3:
            r = rnd.uniform(0.07, 0.11); col = rnd.choice([(0.08, 0.06, 0.05), (0.15, 0.10, 0.06), (0.05, 0.06, 0.10), (0.20, 0.18, 0.14),
                                                          (0.12, 0.03, 0.03), (0.04, 0.07, 0.05), (0.45, 0.42, 0.36)])
            cyl(coll, f"Roll{row}_{x:.2f}", (x, D / 2 - 0.25, z + 0.02 + r), r, 0.42, mat("Cloth", col, 0.85), rot=(math.radians(90), 0, 0))
            x += 2 * r + 0.02
    for sx in (-1.6, 2.4):
        box(coll, f"ShelfPost{sx}", (sx, D / 2 - 0.25, 1.3), (0.05, 0.45, 2.6), wood)
    # cutting table with cloth and shears (right side)
    box(coll, "CuttingTable", (2.0, -0.9, 0.86), (1.6, 0.9, 0.05), oak)
    for dx in (-0.75, 0.75):
        for dy in (-0.4, 0.4):
            box(coll, f"CTLeg{dx}{dy}", (2.0 + dx, -0.9 + dy, 0.42), (0.06, 0.06, 0.84), oak)
    box(coll, "CutCloth", (1.9, -0.95, 0.89), (1.1, 0.7, 0.008), mat("BrownCloth", (0.11, 0.06, 0.03), 0.85))
    box(coll, "ShearBlade1", (2.3, -1.05, 0.9), (0.24, 0.025, 0.006), steel)
    # dress form (tailor's mannequin) on a stand
    df = bmesh.new(); prof = [(0.0, 0.0), (0.13, 0.02), (0.16, 0.18), (0.14, 0.32), (0.12, 0.45), (0.17, 0.62), (0.17, 0.72), (0.08, 0.8), (0.05, 0.86), (0.0, 0.87)]
    rings = []
    for rr, z in prof:
        rings.append([df.verts.new((rr * math.cos(2 * math.pi * i / 24), rr * 0.75 * math.sin(2 * math.pi * i / 24), z)) for i in range(24)])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(24): df.faces.new((a[i], a[(i + 1) % 24], b[(i + 1) % 24], b[i]))
    me = bpy.data.meshes.new("DressForm"); df.to_mesh(me); df.free()
    dfo = bpy.data.objects.new("DressForm", me); dfo.location = (-1.9, 1.5, 0.9); coll.objects.link(dfo)
    dfo.data.materials.append(mat("Linen", (0.45, 0.38, 0.28), 0.8))
    for p in dfo.data.polygons: p.use_smooth = True
    cyl(coll, "DFPole", (-1.9, 1.5, 0.45), 0.015, 0.9, wood)
    cyl(coll, "DFBase", (-1.9, 1.5, 0.02), 0.2, 0.04, wood)
    # coat hooks with hats and coats on the front wall
    for k, x in enumerate((-1.0, -0.4)):
        cyl(coll, f"Hook{k}", (x, -D / 2 + 0.04, 1.8), 0.012, 0.08, iron, rot=(math.radians(90), 0, 0))
    # ---------------------------------------------------------------- treadle sewing machine (Singer-style, 1910)
    m = {}
    m["top"] = box(coll, "MachTable", (0, 0, TABLE_TOP - 0.02), (0.46, 0.92, 0.04), oak, 0.004)
    box(coll, "MachDrawer", (-0.06, 0.36, TABLE_TOP - 0.1), (0.30, 0.18, 0.12), oak, 0.003)
    for sy in (-1, 1):   # cast-iron treadle frame
        box(coll, f"TreadleSide{sy}", (0, sy * 0.40, 0.36), (0.40, 0.04, 0.70), iron)
    box(coll, "TreadleBar", (0, 0, 0.085), (0.05, 0.84, 0.03), iron)
    tp = box(coll, "TreadlePlate", (0.06, 0, 0.12), (0.26, 0.40, 0.02), iron)
    m["treadle"] = tp
    wheel = cyl(coll, "BeltWheel", (0, 0.36, 0.42), 0.2, 0.025, iron, rot=(0, math.radians(90), 0), seg=32)
    m["beltwheel"] = wheel
    # machine head
    box(coll, "MachBed", (-0.02, 0.0, TABLE_TOP + 0.02), (0.18, 0.38, 0.04), black, 0.006)
    box(coll, "MachPillar", (-0.02, 0.13, TABLE_TOP + 0.13), (0.09, 0.08, 0.20), black, 0.02)
    box(coll, "MachArm", (-0.02, 0.0, TABLE_TOP + 0.24), (0.08, 0.30, 0.07), black, 0.025)
    box(coll, "MachHead", (-0.02, -0.14, TABLE_TOP + 0.17), (0.08, 0.06, 0.20), black, 0.015)
    box(coll, "Decal1", (0.021, 0.0, TABLE_TOP + 0.24), (0.002, 0.20, 0.03), gold)
    hw = cyl(coll, "HandWheel", (-0.02, 0.2, TABLE_TOP + 0.20), 0.07, 0.03, steel, rot=(0, math.radians(90), 0) if False else (math.radians(90), 0, 0), seg=32)
    m["handwheel"] = hw
    cyl(coll, "SpoolPin", (-0.02, 0.05, TABLE_TOP + 0.29), 0.004, 0.06, steel)
    cyl(coll, "Spool", (-0.02, 0.05, TABLE_TOP + 0.31), 0.015, 0.035, mat("Thread", (0.5, 0.45, 0.35), 0.7))
    nb = cyl(coll, "NeedleBar", (NEEDLE.x, NEEDLE.y, BED_Z + 0.07), 0.004, 0.10, steel, seg=12)
    m["needlebar"] = nb
    cyl(coll, "PresserFoot", (NEEDLE.x + 0.01, NEEDLE.y, BED_Z + 0.008), 0.008, 0.016, steel, seg=12)
    # fabric being sewn (brown suit cloth) on the bed, draping over the table toward the operator
    fb = bmesh.new(); nx, ny = 24, 16; g = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x = -0.20 + 0.62 * i / nx; y = -0.42 + 0.50 * j / ny
            z = BED_Z + 0.004 if x < 0.07 else (TABLE_TOP + 0.003 if x < 0.23 else TABLE_TOP + 0.003 - (x - 0.23) * 1.6)
            if 0.07 <= x < 0.09: z = BED_Z + 0.004 - (x - 0.07) / 0.02 * 0.036
            row.append(fb.verts.new((x, y, z + 0.004 * math.sin(i * 1.3 + j))))
        g.append(row)
    for j in range(ny):
        for i in range(nx): fb.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
    me = bpy.data.meshes.new("SewFabric"); fb.to_mesh(me); fb.free()
    fo = bpy.data.objects.new("SewFabric", me); coll.objects.link(fo)
    fm = mat("SuitCloth", (0.11, 0.055, 0.025), 0.85)
    nt = fm.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.name = "FabricMap"
    nz = nt.nodes.new("ShaderNodeTexWave"); nz.inputs["Scale"].default_value = 60
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.2
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    fo.data.materials.append(fm); fo.modifiers.new("t", 'SOLIDIFY').thickness = 0.002
    for p in fo.data.polygons: p.use_smooth = True
    m["fabric"] = fo; m["fabric_mat"] = fm
    # chair (seat height set later from Franz's pose)
    m["chair_mat"] = wood
    objs["machine"] = m; objs["coll"] = coll
    w = bpy.data.worlds.new("ShopWorld"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.6, 0.68, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    return objs


def build_chair(coll, x, y, seat_top, mat_):
    """Round tailor's stool (no back, so the coat tails never pass through it)."""
    parts = [cyl(coll, "StoolSeat", (x, y, seat_top - 0.02), 0.16, 0.04, mat_, seg=32)]
    for k in range(3):
        a = 2 * math.pi * k / 3; px, py = x + 0.11 * math.cos(a), y + 0.11 * math.sin(a)
        parts.append(cyl(coll, f"StoolLeg{k}", (px, py, (seat_top - 0.04) / 2), 0.018, seat_top - 0.04, mat_, seg=12))
    return parts
