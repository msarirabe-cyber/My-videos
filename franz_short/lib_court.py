"""The courtyard of Franz Reichelt's apartment building (5 floors), Paris 1912. Ground z=0.
Back wall at y=+6 holds the 5th-floor French window (floor 13.0 m) with a low iron balcony rail; a room behind it."""
import bpy, bmesh, math, random
from mathutils import Vector
import lib_paris as LP
from lib_shop import mat, box, cyl

FLOOR5 = 13.0                 # floor of the 5th-floor room
WALL_Y = 6.0                  # inner face of the back wall
WIN_X = (-0.75, 0.75)
WIN_Z = (FLOOR5, FLOOR5 + 2.6)
RAIL_TOP = FLOOR5 + 0.85
RAIL_Y = WALL_Y - 0.06
X0, X1, Y0 = -8.0, 8.0, -6.0
H = 19.0


def wall_quad(mb, a, b, z0, z1):
    """Facade quad from a to b (2D), UV in metres along / up, for the window-pattern facade material."""
    L = (Vector(b) - Vector(a)).length
    mb.quad([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], [(0, z0), (L, z0), (L, z1), (0, z1)])


def build_court(sc):
    coll = bpy.data.collections.new("Court"); sc.collection.children.link(coll)
    rnd = random.Random(9)
    fac = LP.mat_facade(); zinc = LP.mat_zinc()
    stucco = mat("Stucco", (0.42, 0.37, 0.29), 0.85)
    dark = mat("RoomDark", (0.05, 0.04, 0.03), 0.8)
    iron = mat("WroughtIron", (0.015, 0.015, 0.015), 0.5, 0.6)
    shut = mat("Shutter", (0.06, 0.09, 0.06), 0.6)
    # cobbles
    m = bpy.data.materials.new("Cobbles"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 6.0; br.inputs["Mortar Size"].default_value = 0.03; br.inputs["Brick Width"].default_value = 0.6; br.inputs["Row Height"].default_value = 0.4
    br.inputs["Color1"].default_value = (0.11, 0.105, 0.10, 1); br.inputs["Color2"].default_value = (0.08, 0.075, 0.07, 1); br.inputs["Mortar"].default_value = (0.03, 0.03, 0.03, 1)
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"]); nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5
    nt.links.new(br.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"]); b.inputs["Roughness"].default_value = 0.8
    ground = box(coll, "Courtyard", (0, 0, -0.05), (X1 - X0 + 2, WALL_Y - Y0 + 2, 0.1), m)
    # three plain facades (with the window pattern) + the back wall built around the real window
    mb = LP.MeshBuilder()
    wall_quad(mb, (X1, Y0), (X1, WALL_Y), 0, H)
    wall_quad(mb, (X0, WALL_Y), (X0, Y0), 0, H)
    wall_quad(mb, (X0, Y0), (X1, Y0), 0, H)
    # back wall (y = WALL_Y) with a hole for the 5th-floor window
    for (xa, xb, za, zb) in ((X0, WIN_X[0], 0, H), (WIN_X[1], X1, 0, H), (WIN_X[0], WIN_X[1], 0, WIN_Z[0]), (WIN_X[0], WIN_X[1], WIN_Z[1], H)):
        mb.quad([(xb, WALL_Y, za), (xa, WALL_Y, za), (xa, WALL_Y, zb), (xb, WALL_Y, zb)], [(0, za), (xb - xa, za), (xb - xa, zb), (0, zb)])
    fo = mb.obj("CourtFacades", fac, coll)
    sol = fo.modifiers.new("t", 'SOLIDIFY'); sol.thickness = 0.35; sol.offset = -1 if False else 1
    # window reveal (jambs) through the wall thickness
    box(coll, "JambL", (WIN_X[0] - 0.05, WALL_Y + 0.18, (WIN_Z[0] + WIN_Z[1]) / 2), (0.1, 0.36, WIN_Z[1] - WIN_Z[0]), stucco)
    box(coll, "JambR", (WIN_X[1] + 0.05, WALL_Y + 0.18, (WIN_Z[0] + WIN_Z[1]) / 2), (0.1, 0.36, WIN_Z[1] - WIN_Z[0]), stucco)
    box(coll, "Lintel", (0, WALL_Y + 0.18, WIN_Z[1] + 0.05), (1.7, 0.36, 0.1), stucco)
    sill = box(coll, "Sill", (0, WALL_Y + 0.05, FLOOR5 - 0.04), (1.7, 0.5, 0.08), stucco)
    # the open casements folded back + shutters
    for sgn in (-1, 1):
        box(coll, f"Casement{sgn}", (sgn * 0.98, WALL_Y + 0.25, (WIN_Z[0] + WIN_Z[1]) / 2), (0.04, 0.42, 2.5), mat("Frame", (0.35, 0.33, 0.28), 0.5))
        box(coll, f"ShutterW{sgn}", (sgn * 1.15, WALL_Y - 0.04, (WIN_Z[0] + WIN_Z[1]) / 2), (0.75, 0.04, 2.5), shut)
    # low wrought-iron balcony rail (garde-corps) across the opening
    rail = []
    rail.append(box(coll, "BalconyTop", (0, RAIL_Y, RAIL_TOP - 0.02), (1.5, 0.05, 0.04), iron))
    rail.append(box(coll, "BalconyBottom", (0, RAIL_Y, FLOOR5 + 0.08), (1.5, 0.04, 0.03), iron))
    for k in range(13):
        x = -0.7 + k * (1.4 / 12)
        rail.append(box(coll, f"BalconyBar{k}", (x, RAIL_Y, FLOOR5 + 0.46), (0.014, 0.014, 0.76), iron))
    # room behind the window
    box(coll, "RoomFloor", (0, WALL_Y + 2.4, FLOOR5 - 0.05), (4.0, 4.4, 0.1), mat("RoomBoards", (0.12, 0.07, 0.035), 0.6))
    box(coll, "RoomBack", (0, WALL_Y + 4.5, FLOOR5 + 1.5), (4.0, 0.1, 3.0), dark)
    box(coll, "RoomCeil", (0, WALL_Y + 2.4, FLOOR5 + 2.95), (4.0, 4.4, 0.1), dark)
    for sx in (-1, 1): box(coll, f"RoomSide{sx}", (sx * 2.0, WALL_Y + 2.4, FLOOR5 + 1.5), (0.1, 4.4, 3.0), dark)
    rl = bpy.data.lights.new("RoomLight", 'POINT'); rl.energy = 40; rl.color = (1, 0.85, 0.65)
    ro = bpy.data.objects.new("RoomLight", rl); ro.location = (0.5, WALL_Y + 2.5, FLOOR5 + 2.3); coll.objects.link(ro)
    # painted shutters on the other windows (relief) and a laundry line
    for k in range(40):
        side = rnd.choice(("L", "R", "F"))
        z = rnd.choice((4.6, 7.6, 10.6, 13.6, 16.6)); a = rnd.uniform(-5, 5)
        if side == "L": box(coll, f"Sh{k}", (X0 + 0.04, a, z), (0.04, 0.5, 1.8), shut)
        elif side == "R": box(coll, f"Sh{k}", (X1 - 0.04, a, z), (0.04, 0.5, 1.8), shut)
        else: box(coll, f"Sh{k}", (rnd.uniform(-7, 7), Y0 + 0.04, z), (0.5, 0.04, 1.8), shut)
    line = bpy.data.curves.new("Laundry", 'CURVE'); line.dimensions = '3D'; line.bevel_depth = 0.004
    sp = line.splines.new('POLY'); sp.points.add(10)
    for i, p in enumerate(sp.points):
        t = i / 10; p.co = (X0 + 0.2 + (X1 - X0 - 0.4) * t, -1.5, 8.8 - 0.6 * math.sin(math.pi * t), 1)
    lo = bpy.data.objects.new("Laundry", line); coll.objects.link(lo); lo.data.materials.append(iron)
    for i, (t, col) in enumerate(((0.25, (0.6, 0.58, 0.52)), (0.4, (0.25, 0.3, 0.4)), (0.55, (0.6, 0.58, 0.52)), (0.72, (0.4, 0.15, 0.12)))):
        x = X0 + 0.2 + (X1 - X0 - 0.4) * t; z = 8.8 - 0.6 * math.sin(math.pi * t)
        box(coll, f"Cloth{i}", (x, -1.5, z - 0.4), (0.55, 0.01, 0.8), mat(f"Wash{i}", col, 0.9))
    # props on the ground: barrels, hand cart, door
    for k, (x, y) in enumerate(((-6.8, 4.8), (-6.1, 5.1), (6.5, -4.6))):
        cyl(coll, f"Barrel{k}", (x, y, 0.45), 0.32, 0.9, mat("BarrelWood", (0.12, 0.07, 0.03), 0.7))
    box(coll, "Cart", (5.6, 3.8, 0.55), (1.6, 0.9, 0.12), mat("CartWood", (0.15, 0.09, 0.05), 0.7))
    for sx in (-1, 1): cyl(coll, f"CartWheel{sx}", (5.6, 3.8 + sx * 0.5, 0.42), 0.42, 0.06, mat("CartWheelM", (0.1, 0.06, 0.03), 0.7), rot=(math.radians(90), 0, 0))
    box(coll, "Door", (3.0, WALL_Y - 0.02, 1.4), (1.3, 0.06, 2.8), mat("DoorGreen", (0.04, 0.07, 0.05), 0.5))
    # roofs: mansard edges seen from below
    rb = LP.MeshBuilder()
    for (a, b_) in (((X0, Y0), (X1, Y0)), ((X1, Y0), (X1, WALL_Y)), ((X1, WALL_Y), (X0, WALL_Y)), ((X0, WALL_Y), (X0, Y0))):
        a = Vector(a); b_ = Vector(b_); c = Vector((0, 0)); n = (c - (a + b_) / 2); n = n.normalized() * -3.0
        rb.quad([(a.x, a.y, H), (b_.x, b_.y, H), (b_.x + n.x, b_.y + n.y, H + 4), (a.x + n.x, a.y + n.y, H + 4)])
    rb.obj("CourtRoofs", zinc, coll)
    w = bpy.data.worlds.new("CourtSky"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.6, 0.67, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.6
    sun = bpy.data.lights.new("CourtSun", 'SUN'); sun.energy = 1.2; sun.angle = math.radians(15); sun.color = (0.95, 0.97, 1.0)
    so = bpy.data.objects.new("CourtSun", sun); so.rotation_euler = (math.radians(35), math.radians(10), math.radians(30)); coll.objects.link(so)
    return dict(coll=coll, ground=ground, rail=rail, sill=sill)
