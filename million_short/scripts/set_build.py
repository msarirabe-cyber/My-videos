"""Builds MEGAMART superstore, parking lot, Georgia town, checkout lanes, aisles, cart, bill and props."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler
from common import *
import textures as TX

MAT = {}
def lin(c): return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)

def col_mat(name, rgb, rough=0.5, metal=0.0, srgb=True, **k):
    if name in MAT: return MAT[name]
    m = principled(name, lin(rgb) if srgb else rgb, rough, metal, **k); MAT[name] = m; return m

def img_mat(name, path, rough=0.5, box=True, emit=0.0, metal=0.0):
    if name in MAT: return MAT[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path)
    t.extension = 'EXTEND'
    if box:
        tc = nt.nodes.new("ShaderNodeTexCoord"); t.projection = 'BOX'; t.projection_blend = 0.0
        nt.links.new(tc.outputs["Generated"], t.inputs["Vector"])
    nt.links.new(t.outputs[0], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough; p.inputs["Metallic"].default_value = metal
    if emit:
        nt.links.new(t.outputs[0], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = emit
    MAT[name] = m; return m

def coll(name, parent=None, hide=False):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    if hide:
        HIDDEN.append(c)
    return c

HIDDEN = []
def exclude_hidden():
    def walk(lc):
        if lc.collection in HIDDEN: lc.exclude = True
        for ch in lc.children: walk(ch)
    walk(bpy.context.view_layer.layer_collection)

CUR = [None]
def put(o):
    (CUR[0] or bpy.context.scene.collection).objects.link(o); return o

def box(name, size, loc, mat=None, bevel=0.0, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect='EDGES', profile=0.5)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False
    o = put(bpy.data.objects.new(name, me)); o.location = loc; o.rotation_euler = rot
    if mat: me.materials.append(mat)
    return o

def cyl(name, r, depth, loc, mat=None, verts=24, rot=(0, 0, 0), r2=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = put(bpy.data.objects.new(name, me)); o.location = loc; o.rotation_euler = rot
    if mat: me.materials.append(mat)
    return o

def plane(name, w, h, loc, mat, rot=(math.pi / 2, 0, 0)):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=(w, h, 1), verts=bm.verts)
    uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = (l.vert.co.x / w + 0.5, l.vert.co.y / h + 0.5)
    bm.to_mesh(me); bm.free()
    o = put(bpy.data.objects.new(name, me)); o.location = loc; o.rotation_euler = rot
    me.materials.append(mat); return o

def uv_mat(name, path, rough=0.5, emit=0.0):
    return img_mat(name, path, rough, box=False, emit=emit)

def instance(coll_, loc, rot=0.0, name="inst"):
    e = bpy.data.objects.new(name, None); e.instance_type = 'COLLECTION'; e.instance_collection = coll_
    e.location = loc; e.rotation_euler = (0, 0, rot); put(e); return e

# ------------------------------------------------------------------ world
def world_sky():
    w = bpy.data.worlds.new("Sky"); bpy.context.scene.world = w
    nt = w.node_tree; bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
        try: sky.sky_type = t; break
        except Exception: pass
    try:
        sky.sun_elevation = math.radians(55); sky.sun_rotation = math.radians(200)
    except Exception: pass
    nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.25
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", 'SUN'))
    bpy.context.scene.collection.objects.link(sun)
    sun.data.energy = 3.5; sun.data.angle = math.radians(1.5)
    sun.rotation_euler = (math.radians(35), 0, math.radians(200))
    return sun

# ------------------------------------------------------------------ building
BW, BD, BH = 60.0, 70.0, 8.0     # width (x), depth (y), height
def build_store(T):
    CUR[0] = coll("Store")
    floor = col_mat("Floor", (0.86, 0.86, 0.84), 0.18)
    # tile pattern on floor
    nt = floor.node_tree; p = nt.nodes["Principled BSDF"]
    ch = nt.nodes.new("ShaderNodeTexChecker"); ch.inputs["Scale"].default_value = 1.0
    ch.inputs["Color1"].default_value = (*lin((0.88, 0.88, 0.86)), 1); ch.inputs["Color2"].default_value = (*lin((0.80, 0.81, 0.80)), 1)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / 0.6,) * 3
    nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], ch.inputs[0]); nt.links.new(ch.outputs[0], p.inputs["Base Color"])
    box("StoreFloor", (BW, BD, 0.02), (0, BD / 2, -0.01), floor)
    wall_in = col_mat("WallIn", (0.92, 0.92, 0.90), 0.8)
    box("Ceiling", (BW, BD, 0.1), (0, BD / 2, BH + 0.05), col_mat("Ceil", (0.95, 0.95, 0.95), 0.9))
    box("WallBack", (BW, 0.3, BH), (0, BD + 0.15, BH / 2), wall_in)
    box("WallL", (0.3, BD, BH), (-BW / 2 - 0.15, BD / 2, BH / 2), wall_in)
    box("WallR", (0.3, BD, BH), (BW / 2 + 0.15, BD / 2, BH / 2), wall_in)
    # front wall with a glass storefront opening x[-7,7], z[0,3.4]
    facade = col_mat("Facade", (0.78, 0.74, 0.66), 0.85)
    blue = col_mat("MegaBlue", (0.0, 0.33, 0.67), 0.5)
    box("FrontL", (BW / 2 - 7, 0.4, BH), (-(7 + (BW / 2 - 7) / 2), 0, BH / 2), facade)
    box("FrontR", (BW / 2 - 7, 0.4, BH), ((7 + (BW / 2 - 7) / 2), 0, BH / 2), facade)
    box("FrontTop", (14, 0.4, BH - 3.4), (0, 0, 3.4 + (BH - 3.4) / 2), facade)
    # entrance tower: blue block with MEGAMART sign
    box("Tower", (18, 1.2, 3.6), (0, -0.7, BH + 0.4), blue)
    box("Band", (BW, 0.6, 0.6), (0, -0.4, BH - 0.3), blue)
    box("Canopy", (16, 3.0, 0.35), (0, -1.6, 3.75), blue)
    for x in (-7.6, 7.6):
        cyl("CanopyPost", 0.15, 3.6, (x, -2.9, 1.8), col_mat("Steel", (0.7, 0.7, 0.72), 0.3, 1.0))
    plane("SignMEGAMART", 15.0, 3.25, (0, -1.32, BH + 0.4), uv_mat("SignMat", T["sign"], 0.4, emit=0.0))
    # interior side of tower sign not needed. glass storefront
    glass = bpy.data.materials.new("Glass"); glass.use_nodes = True
    gp = glass.node_tree.nodes["Principled BSDF"]
    gp.inputs["Base Color"].default_value = (0.85, 0.95, 0.95, 1); gp.inputs["Roughness"].default_value = 0.02
    gp.inputs["Transmission Weight"].default_value = 1.0; gp.inputs["IOR"].default_value = 1.05
    MAT["Glass"] = glass
    frame = col_mat("DoorFrame", (0.55, 0.57, 0.6), 0.3, 1.0)
    for x0, x1 in ((-7, -1.7), (1.7, 7)):
        box("GlassFixed", (x1 - x0, 0.03, 3.3), ((x0 + x1) / 2, 0, 1.65), glass)
        for xm in (x0, x1):
            box("Mullion", (0.08, 0.12, 3.4), (xm, 0, 1.7), frame)
    box("DoorHeader", (14, 0.2, 0.15), (0, 0, 3.32), frame)
    box("DoorSensor", (0.5, 0.15, 0.1), (0, -0.15, 3.15), col_mat("Black", (0.05, 0.05, 0.05), 0.4))
    doors = []
    for i, x in enumerate((-0.85, 0.85)):
        d = box("SlideDoor%d" % i, (1.7, 0.04, 3.2), (x, -0.08, 1.6), glass)
        fr = box("SlideFrame%d" % i, (1.7, 0.06, 0.08), (0, 0, -1.56), frame); fr.parent = d
        fr2 = box("SlideFrameT%d" % i, (1.7, 0.06, 0.08), (0, 0, 1.56), frame); fr2.parent = d
        fr3 = box("SlideFrameS%d" % i, (0.06, 0.06, 3.2), (0.82 if x < 0 else -0.82, 0, 0), frame); fr3.parent = d
        doors.append(d)
    # door mat
    box("DoorMat", (3.4, 2.4, 0.012), (0, 1.4, 0.006), col_mat("Mat", (0.15, 0.15, 0.17), 0.95))
    # fluorescent ceiling strips + area lights
    strip = col_mat("Fluoro", (1, 1, 1), 0.5, emit=(1, 1, 1), emit_strength=3.0, srgb=False)
    for x in range(-24, 25, 6):
        for y0 in range(4, 68, 8):
            box("Tube", (0.25, 6.0, 0.06), (x, y0 + 3, BH - 0.05), strip)
    for x in range(-24, 25, 12):
        for y in range(6, 66, 12):
            L = bpy.data.objects.new("AreaL", bpy.data.lights.new("AreaL", 'AREA')); put(L)
            L.data.shape = 'RECTANGLE'; L.data.size = 8; L.data.size_y = 10; L.data.energy = 1100
            L.data.color = (1.0, 0.98, 0.95)
            L.location = (x, y, BH - 0.3)
    # roof details for aerial
    roof = col_mat("Roof", (0.6, 0.6, 0.6), 0.9)
    box("RoofTop", (BW, BD, 0.2), (0, BD / 2, BH + 0.2), roof)
    for i in range(10):
        box("HVAC", (2.5, 2.5, 1.2), (-22 + i * 5, 30 + (i % 3) * 10, BH + 0.9), col_mat("HVACm", (0.75, 0.75, 0.77), 0.6))
    CUR[0] = None
    return doors

LANE_X = 8.0            # hero lane counter centre x
REG_Y = 0.9             # register / payment point y
def build_lane(T):
    """Single checkout lane with conveyor belt inside the store (customer side -X, cashier +X)."""
    CUR[0] = coll("Checkout")
    counter = col_mat("Counter", (0.20, 0.22, 0.26), 0.5)
    top = col_mat("CounterTop", (0.80, 0.80, 0.82), 0.3, 0.6)
    belt = col_mat("Belt", (0.04, 0.04, 0.045), 0.7)
    x = LANE_X; g = {}
    g["body"] = box("LaneBody", (0.8, 3.4, 0.86), (x, 1.9, 0.43), counter)
    g["top"] = box("LaneTop", (0.84, 1.3, 0.04), (x, 0.85, 0.88), top)
    g["belt"] = box("LaneBelt", (0.6, 2.05, 0.04), (x, 2.55, 0.88), belt)
    for dx in (-0.36, 0.36):
        box("BeltRail", (0.08, 2.05, 0.05), (x + dx, 2.55, 0.885), top)
    box("Scanner", (0.4, 0.4, 0.004), (x, 1.05, 0.902), col_mat("ScanGlass", (0.1, 0.12, 0.1), 0.05))
    cyl("RegPole", 0.025, 0.35, (x + 0.3, 0.5, 1.075), top)
    g["screen"] = box("RegScreen", (0.04, 0.38, 0.28), (x + 0.3, 0.5, 1.36), col_mat("Black", (0.05, 0.05, 0.05), 0.4))
    box("Drawer", (0.42, 0.42, 0.12), (x + 0.15, 0.45, 0.96), col_mat("Drawer", (0.15, 0.15, 0.16), 0.4))
    # register phone base on the cashier side
    g["phonebase"] = box("PhoneBase", (0.16, 0.22, 0.05), (x + 0.28, 1.35, 0.925), col_mat("PhoneBlack", (0.06, 0.06, 0.07), 0.35), bevel=0.01)
    cyl("LanePole", 0.035, 1.6, (x + 0.35, 3.4, 1.66), top)
    lp = TX.text_tex("lane1", "1", 256, 256, (0, 83, 170), (255, 255, 255), 180)
    box("LaneLight", (0.3, 0.3, 0.3), (x + 0.35, 3.4, 2.6), img_mat("LaneNum1", lp, 0.4, emit=0.8))
    sm = uv_mat("CheckoutSign", T["checkout"], 0.4, emit=0.6)
    plane("CHECKOUT", 2.2, 0.5, (x - 0.2, 2.2, 3.15), sm, rot=(math.pi / 2, 0, math.pi / 2 * 0))
    plane("CHECKOUTb", 2.2, 0.5, (x - 0.2, 2.21, 3.15), sm, rot=(math.pi / 2, 0, math.pi))
    for dx in (-0.9, 0.5):
        cyl("SignWire", 0.004, 0.55, (x - 0.2 + dx, 2.205, 3.67), col_mat("Steel", (0.7, 0.7, 0.72), 0.3, 1.0))
    CUR[0] = None
    return g

def build_interior_lights():
    CUR[0] = coll("InteriorLights")
    for x in (-1.5, 2.5, 6.5):
        for y in (0.5, 4.5):
            L = bpy.data.objects.new("AreaL", bpy.data.lights.new("AreaL", 'AREA')); put(L)
            L.data.shape = 'RECTANGLE'; L.data.size = 3.5; L.data.size_y = 3.5; L.data.energy = 650
            L.data.color = (1.0, 0.98, 0.95); L.location = (x, y, 3.85)
    CUR[0] = None

def build_displays(T, S):
    """Hero product displays along the back wall: TV boxes, microwaves on a rack, TP pallet."""
    CUR[0] = coll("Displays")
    wood = col_mat("Pallet", (0.62, 0.48, 0.30), 0.85)
    shelfm = col_mat("Shelf", (0.85, 0.86, 0.88), 0.4, 0.3)
    D = {}
    # TV boxes standing in a row on a pallet at x=-0.6
    box("PalletTV", (1.2, 1.0, 0.12), (-0.6, 6.2, 0.06), wood)
    D["tv_spot"] = Vector((-0.6, 5.86, 0.12))
    for i, dy in enumerate((0.17, 0.34)):
        o = tv_box(T, "TVdisp%d" % i); o.location = (-0.6, 5.86 + dy, 0.12)
    # microwave rack at x=2.2
    box("MWRack", (1.2, 0.5, 0.02), (2.2, 6.35, 0.80), shelfm)
    box("MWRackB", (1.2, 0.5, 0.02), (2.2, 6.35, 0.30), shelfm)
    for dx in (-0.58, 0.58):
        for dy in (-0.23, 0.23):
            box("MWLeg", (0.03, 0.03, 1.2), (2.2 + dx, 6.35 + dy, 0.6), shelfm)
    D["mw_spot"] = Vector((1.9, 6.35, 0.81))
    o = microwave("MWdisp0"); o.location = (2.5, 6.35, 0.81)
    o = microwave("MWdisp1"); o.location = (1.95, 6.35, 0.31)
    o = microwave("MWdisp2"); o.location = (2.5, 6.35, 0.31)
    # TP pallet at x=4.8
    box("PalletTP", (1.2, 1.0, 0.12), (4.8, 6.2, 0.06), wood)
    D["tp_spot"] = Vector((4.55, 6.0, 0.12))
    for i, (dx, dy, lvl) in enumerate(((0.25, 0.0, 0), (-0.25, 0.37, 0), (0.25, 0.37, 0), (0.25, 0.0, 1), (-0.25, 0.37, 1))):
        o = tp_pack(T, "TPdisp%d" % i); o.location = (4.8 + dx, 6.0 + dy, 0.12 + lvl * 0.24)
    CUR[0] = None
    return D

def build_checkout(T):
    CUR[0] = coll("Checkout")
    counter = col_mat("Counter", (0.20, 0.22, 0.26), 0.5)
    top = col_mat("CounterTop", (0.80, 0.80, 0.82), 0.3, 0.6)
    belt = col_mat("Belt", (0.04, 0.04, 0.045), 0.7)
    lanes = []
    for k, x in enumerate((-9.7, -6.2, -2.7, 0.8, 4.3, 7.8)):
        num = k + 1
        g = {}
        g["body"] = box("Lane%d" % num, (0.8, 4.2, 0.86), (x, 9.1, 0.43), counter)
        g["top"] = box("LaneTop%d" % num, (0.84, 1.4, 0.04), (x, 7.7, 0.88), top)
        g["belt"] = box("LaneBelt%d" % num, (0.6, 2.8, 0.04), (x, 9.8, 0.88), belt)
        box("BeltRail%d" % num, (0.08, 2.8, 0.05), (x - 0.36, 9.8, 0.885), top)
        box("BeltRail%d" % num, (0.08, 2.8, 0.05), (x + 0.36, 9.8, 0.885), top)
        box("Scanner%d" % num, (0.4, 0.4, 0.004), (x, 7.95, 0.902), col_mat("ScanGlass", (0.1, 0.12, 0.1), 0.05))
        # register pole & screen facing customer (-x) and tilted
        cyl("RegPole%d" % num, 0.025, 0.35, (x + 0.3, 7.35, 1.075), top)
        scr = box("RegScreen%d" % num, (0.04, 0.38, 0.28), (x + 0.3, 7.35, 1.36), col_mat("Black", (0.05, 0.05, 0.05), 0.4))
        g["screen"] = scr
        box("Drawer%d" % num, (0.42, 0.42, 0.12), (x + 0.15, 7.3, 0.96), col_mat("Drawer", (0.15, 0.15, 0.16), 0.4))
        # lane light pole with number
        cyl("LanePole%d" % num, 0.035, 1.6, (x + 0.35, 10.9, 1.66), top)
        lp = TX.text_tex("lane%d" % num, str(num), 256, 256, (0, 83, 170), (255, 255, 255), 180)
        box("LaneLight%d" % num, (0.3, 0.3, 0.3), (x + 0.35, 10.9, 2.6), img_mat("LaneNum%d" % num, lp, 0.4, emit=0.8))
        # bagging shelf
        box("Bagging%d" % num, (0.8, 1.4, 0.8), (x, 6.3, 0.4), counter)
        box("BagTop%d" % num, (0.84, 1.4, 0.04), (x, 6.3, 0.82), top)
        # impulse rack on customer side
        box("Impulse%d" % num, (0.35, 1.5, 1.3), (x - 1.55, 9.6, 0.65), col_mat("Rack", (0.7, 0.72, 0.75), 0.4, 0.8))
        lanes.append((x, g))
    # big CHECKOUT sign hanging
    sm = uv_mat("CheckoutSign", T["checkout"], 0.4, emit=0.6)
    plane("CHECKOUT", 6.0, 1.35, (0.8, 12.2, 4.6), sm)
    plane("CHECKOUTb", 6.0, 1.35, (0.8, 12.22, 4.6), sm, rot=(math.pi / 2, 0, math.pi))
    for x in (-2.0, 3.6):
        cyl("SignWire", 0.006, 2.7, (x, 12.21, 6.65), col_mat("Steel", (0.7, 0.7, 0.72), 0.3, 1.0))
    CUR[0] = None
    return lanes

def make_products_proto(T):
    """Product prototypes in a hidden collection; returns list of (obj, size)."""
    pc = coll("ProductProto", hide=True); CUR[0] = pc
    protos = []
    rnd = random.Random(3)
    for i, lp in enumerate(T["labels"]):
        m = img_mat("Prod%d" % i, lp, 0.45)
        kind = i % 4
        if kind == 0: size = (0.22, 0.07, 0.30)      # cereal
        elif kind == 1: size = (0.12, 0.12, 0.22)    # bottle-ish box
        elif kind == 2: size = (0.18, 0.12, 0.12)
        else: size = (0.25, 0.18, 0.32)              # detergent
        if kind == 1:
            o = cyl("ProtoBottle%d" % i, 0.055, 0.24, (0, 0, 0.12), m, 16)
            size = (0.11, 0.11, 0.24)
            o.data.transform(Matrix.Translation((0, 0, 0)))
        else:
            o = box("ProtoBox%d" % i, size, (0, 0, size[2] / 2), m)
        # move origin to base
        o.data.transform(Matrix.Translation((0, 0, -size[2] / 2))); o.location = (0, 0, 0)
        protos.append((o, size))
    CUR[0] = None
    return protos

def build_gondola_segment(name, protos, rnd, special=None):
    """4 m double-sided gondola, local origin at floor centre, long axis Y."""
    c = coll(name, hide=True); CUR[0] = c
    shelfm = col_mat("Shelf", (0.85, 0.86, 0.88), 0.4, 0.3)
    base = col_mat("ShelfBase", (0.25, 0.27, 0.3), 0.5)
    box("Back", (0.06, 4.0, 2.0), (0, 0, 1.0), shelfm)
    box("Kick", (1.1, 4.0, 0.12), (0, 0, 0.06), base)
    levels = [0.12, 0.55, 0.95, 1.35, 1.75]
    for side in (-1, 1):
        for z in levels[1:]:
            box("Shelf", (0.5, 4.0, 0.025), (side * 0.29, 0, z - 0.0125), shelfm)
        box("Price", (0.01, 4.0, 0.04), (side * 0.545, 0, 0.53), col_mat("PriceStrip", (0.95, 0.85, 0.2), 0.5))
        for li, z in enumerate(levels):
            ztop = z
            if special and special[0] == side and li in special[1]:
                continue
            y = -1.95
            while y < 1.95:
                o, s = protos[rnd.randrange(len(protos))]
                w = s[0]
                if y + w > 1.95: break
                n = bpy.data.objects.new("P", o.data); put(n)
                # rows going back
                depth = s[1]; xs = side * 0.52 - side * depth / 2
                n.location = (xs, y + w / 2, ztop); n.rotation_euler = (0, 0, math.pi / 2 if side > 0 else -math.pi / 2)
                n.rotation_euler = (0, 0, 0)
                # face product front toward aisle: box x-size is width along shelf (y) -> rotate 90deg
                n.rotation_euler = (0, 0, math.pi / 2)
                n2 = bpy.data.objects.new("P", o.data); put(n2)
                n2.location = (xs - side * (depth + 0.01), y + w / 2, ztop); n2.rotation_euler = (0, 0, math.pi / 2)
                y += w + 0.012
    CUR[0] = None
    return c

def build_aisles(T):
    protos = make_products_proto(T)
    rnd = random.Random(7)
    segs = [build_gondola_segment("Seg%d" % i, protos, rnd) for i in range(3)]
    CUR[0] = coll("Aisles")
    xs = [-22 + 4.4 * i for i in range(11)]
    for xi, x in enumerate(xs):
        for yi in range(10):
            y = 19 + yi * 4.0
            if abs(x - 2.2) < 0.1 and 22 <= y <= 36:   # hero gondola sections built separately
                continue
            instance(segs[(xi + yi) % 3], (x, y, 0), 0, "Gondola")
    # aisle signs
    names = ["SNACKS", "CEREAL", "CLEANING", "DRINKS", "ELECTRONICS", "PAPER", "BAKING", "PETS", "TOYS", "HOME"]
    for i in range(10):
        x = -19.8 + 4.4 * i
        p = TX.aisle_sign(i + 1, names[i])
        box("AisleSign", (0.9, 0.04, 0.9), (x, 18.6, 3.6), img_mat("AisleSign%d" % i, p, 0.5, emit=0.3))
    CUR[0] = None
    return protos

# ------------------------------------------------------------------ hero products
def tv_box(T, name="TVBox"):
    o = box(name, (0.85, 0.14, 0.55), (0, 0, 0.275), img_mat("TVBoxMat", T["tvbox"], 0.4))
    o.data.transform(Matrix.Translation((0, 0, -0.275))); return o   # origin at bottom centre

def microwave(name="Microwave"):
    body = box(name, (0.50, 0.38, 0.29), (0, 0, 0.145), col_mat("MWWhite", (0.92, 0.92, 0.92), 0.35), bevel=0.01)
    body.data.transform(Matrix.Translation((0, 0, -0.145)))
    door = box(name + "_door", (0.33, 0.012, 0.22), (-0.07, -0.19, 0.145), col_mat("MWGlass", (0.05, 0.05, 0.06), 0.1))
    pad = box(name + "_pad", (0.1, 0.012, 0.22), (0.18, -0.19, 0.145), col_mat("MWPad", (0.2, 0.2, 0.22), 0.4))
    for p in (door, pad): p.parent = body
    return body

def tp_pack(T, name="TPPack"):
    """24-roll pack: 4x3x2 rolls in plastic wrap. origin bottom centre."""
    root = box(name, (0.46, 0.35, 0.24), (0, 0, 0.12), MAT.get("TPWrap") or _tpwrap(T))
    root.data.transform(Matrix.Translation((0, 0, -0.12)))
    roll = col_mat("Roll", (0.97, 0.97, 0.97), 0.8)
    for ix in range(4):
        for iy in range(3):
            for iz in range(2):
                r = cyl(name + "_r", 0.055, 0.115, (-0.17 + ix * 0.113, -0.113 + iy * 0.113, 0.0585 + iz * 0.118 - 0.0), roll, 16)
                r.scale = (0.98, 0.98, 1); r.parent = root
    return root

def _tpwrap(T):
    m = bpy.data.materials.new("TPWrap"); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(T["tp"]); t.projection = 'BOX'
    tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Generated"], t.inputs["Vector"])
    # band label in the middle, clear plastic elsewhere
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = 'COMPARE'; m1.inputs[1].default_value = 0.5; m1.inputs[2].default_value = 0.22
    nt.links.new(sep.outputs[2], m1.inputs[0])
    nt.links.new(t.outputs[0], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.2
    mix = nt.nodes.new("ShaderNodeMath"); mix.operation = 'SUBTRACT'; mix.inputs[0].default_value = 1.0
    nt.links.new(m1.outputs[0], mix.inputs[1])
    nt.links.new(mix.outputs[0], p.inputs["Transmission Weight"])
    p.inputs["IOR"].default_value = 1.01
    MAT["TPWrap"] = m; return m

def lamp(name="Lamp"):
    base = cyl(name, 0.13, 0.03, (0, 0, 0.015), col_mat("LampMetal", (0.15, 0.15, 0.16), 0.3, 1.0), 24)
    base.data.transform(Matrix.Translation((0, 0, -0.015)))
    pole = cyl(name + "_pole", 0.012, 1.25, (0, 0, 0.655), col_mat("LampMetal", (0.15, 0.15, 0.16), 0.3, 1.0), 12)
    shade = cyl(name + "_shade", 0.2, 0.28, (0, 0, 1.36), col_mat("Shade", (0.95, 0.9, 0.78), 0.8), 24, r2=0.13)
    for p in (pole, shade): p.parent = base
    return base

def grocery_bag(name, loc, rnd, protos):
    bag = cyl(name, 0.13, 0.32, (0, 0, 0.16), col_mat("PaperBag", (0.72, 0.58, 0.40), 0.9), 6, r2=0.13)
    bag.data.transform(Matrix.Translation((0, 0, -0.16))); bag.scale = (1.0, 0.7, 1.0); bag.location = loc
    return bag

# ------------------------------------------------------------------ cart
CART_RIM_Z = 0.98
CART_FLOOR_Z = 0.46
def make_cart(name="Cart"):
    """Cart with forward = -Y local, handle at +Y. origin on floor at centre of wheelbase."""
    root = bpy.data.objects.new(name, None); put(root); root.rotation_mode = 'XYZ'
    wire = col_mat("CartWire", (0.78, 0.80, 0.82), 0.25, 1.0)
    red = col_mat("CartRed", (0.75, 0.08, 0.08), 0.4)
    blk = col_mat("Black", (0.05, 0.05, 0.05), 0.4)
    # basket: open-top box, wireframe
    me = bpy.data.meshes.new(name + "_basket"); bm = bmesh.new()
    L, W, H = 0.9, 0.56, CART_RIM_Z - CART_FLOOR_Z
    v = {}
    nx, ny, nz = 8, 12, 6
    def vert(x, y, z):
        k = (round(x, 4), round(y, 4), round(z, 4))
        if k not in v: v[k] = bm.verts.new(k)
        return v[k]
    xs = [-W / 2 + W * i / nx for i in range(nx + 1)]
    ys = [-L / 2 + L * j / ny for j in range(ny + 1)]
    zs = [CART_FLOOR_Z + H * k / nz for k in range(nz + 1)]
    for i in range(nx):
        for j in range(ny):
            bm.faces.new([vert(xs[i], ys[j], zs[0]), vert(xs[i + 1], ys[j], zs[0]), vert(xs[i + 1], ys[j + 1], zs[0]), vert(xs[i], ys[j + 1], zs[0])])
    for k in range(nz):
        for i in range(nx):
            for y in (ys[0], ys[-1]):
                bm.faces.new([vert(xs[i], y, zs[k]), vert(xs[i + 1], y, zs[k]), vert(xs[i + 1], y, zs[k + 1]), vert(xs[i], y, zs[k + 1])])
        for j in range(ny):
            for x in (xs[0], xs[-1]):
                bm.faces.new([vert(x, ys[j], zs[k]), vert(x, ys[j + 1], zs[k]), vert(x, ys[j + 1], zs[k + 1]), vert(x, ys[j], zs[k + 1])])
    bm.to_mesh(me); bm.free()
    bas = put(bpy.data.objects.new(name + "_basket", me)); me.materials.append(wire)
    wf = bas.modifiers.new("wf", 'WIREFRAME'); wf.thickness = 0.007; wf.use_even_offset = False
    bas.parent = root
    # rim tube
    for y in (-L / 2, L / 2):
        t = cyl(name + "_rim", 0.008, W, (0, y, CART_RIM_Z), wire, 8, rot=(0, math.pi / 2, 0)); t.parent = root
    for x in (-W / 2, W / 2):
        t = cyl(name + "_rim", 0.008, L, (x, 0, CART_RIM_Z), wire, 8, rot=(math.pi / 2, 0, 0)); t.parent = root
    # handle: two uprights from basket back + bar with red grip
    hy = L / 2 + 0.14; hz = 1.03
    for x in (-W / 2 + 0.02, W / 2 - 0.02):
        a = Vector((x, L / 2, CART_RIM_Z - 0.1)); b = Vector((x, hy, hz))
        mid = (a + b) / 2; d = b - a
        t = cyl(name + "_hup", 0.011, d.length, mid, wire, 10); t.rotation_mode = 'QUATERNION'
        t.rotation_quaternion = d.to_track_quat('Z', 'Y'); t.parent = root
    g = cyl(name + "_grip", 0.017, W + 0.02, (0, hy, hz), red, 16, rot=(0, math.pi / 2, 0)); g.parent = root
    # chassis: lower tray and frame legs
    tray = box(name + "_tray", (0.5, 0.75, 0.01), (0, 0.02, 0.16), wire); tray.parent = root
    for x in (-0.22, 0.22):
        for (y0, z0, y1, z1) in ((-0.42, 0.10, -0.40, CART_FLOOR_Z), (0.40, 0.10, 0.42, CART_FLOOR_Z)):
            a = Vector((x, y0, z0)); b = Vector((x, y1, z1)); mid = (a + b) / 2; d = b - a
            t = cyl(name + "_leg", 0.012, d.length, mid, wire, 10); t.rotation_mode = 'QUATERNION'
            t.rotation_quaternion = d.to_track_quat('Z', 'Y'); t.parent = root
        t = cyl(name + "_rail", 0.012, 0.84, (x, 0, 0.10), wire, 10, rot=(math.pi / 2, 0, 0)); t.parent = root
    wheels = []
    for x in (-0.22, 0.22):
        for y in (-0.40, 0.40):
            fork = box(name + "_fork", (0.03, 0.05, 0.06), (x, y, 0.085), blk); fork.parent = root
            w = cyl(name + "_wheel", 0.055, 0.035, (x, y, 0.055), blk, 20, rot=(0, math.pi / 2, 0)); w.parent = root
            wheels.append(w)
    root["handle_local"] = (0, hy, hz)
    root["half_w"] = W / 2
    return root

# ------------------------------------------------------------------ bill & props
BILL_W, BILL_H = 0.156, 0.066
def make_bill(T, name="Bill"):
    m = uv_mat("BillMat", T["bill"], 0.6)
    # readable from both sides: mirror U on back faces
    nt = m.node_tree; tex = [n for n in nt.nodes if n.type == 'TEX_IMAGE'][0]
    uv = nt.nodes.new("ShaderNodeUVMap"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); com = nt.nodes.new("ShaderNodeCombineXYZ")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'FLOAT'
    nt.links.new(uv.outputs["UV"], sep.inputs[0]); nt.links.new(sep.outputs[0], inv.inputs[1])
    nt.links.new(geo.outputs["Backfacing"], mix.inputs["Factor"])
    nt.links.new(sep.outputs[0], mix.inputs[2]); nt.links.new(inv.outputs[0], mix.inputs[3])
    nt.links.new(mix.outputs[0], com.inputs[0]); nt.links.new(sep.outputs[1], com.inputs[1])
    nt.links.new(com.outputs[0], tex.inputs["Vector"])
    o = plane(name, BILL_W, BILL_H, (0, 0, 0), m, rot=(0, 0, 0))
    s = o.modifiers.new("sol", 'SOLIDIFY'); s.thickness = 0.0004; s.offset = 0
    o.rotation_mode = 'QUATERNION'
    return o

def make_phone_handset(name="Handset"):
    blk = col_mat("PhoneBlack", (0.06, 0.06, 0.07), 0.35)
    h = box(name, (0.05, 0.21, 0.035), (0, 0, 0), blk, bevel=0.01)
    e1 = box(name + "_ear", (0.06, 0.06, 0.045), (0, 0.085, -0.02), blk, bevel=0.01); e1.parent = h
    e2 = box(name + "_mic", (0.06, 0.06, 0.045), (0, -0.085, -0.02), blk, bevel=0.01); e2.parent = h
    h.rotation_mode = 'QUATERNION'
    return h

def make_smartphone(name="Phone"):
    p = box(name, (0.072, 0.15, 0.008), (0, 0, 0), col_mat("PhoneBody", (0.08, 0.08, 0.09), 0.3), bevel=0.003)
    s = box(name + "_scr", (0.066, 0.142, 0.001), (0, 0, 0.0042), col_mat("PhoneScreen", (0.2, 0.5, 0.9), 0.1, emit=(0.2, 0.5, 0.9), emit_strength=2.0)); s.parent = p
    p.rotation_mode = 'QUATERNION'
    return p

def make_clipboard(name="Clipboard"):
    c = box(name, (0.23, 0.32, 0.006), (0, 0, 0), col_mat("Masonite", (0.45, 0.30, 0.15), 0.6))
    pa = box(name + "_paper", (0.21, 0.28, 0.002), (0, -0.015, 0.004), col_mat("Paper", (0.97, 0.97, 0.95), 0.8)); pa.parent = c
    cl = box(name + "_clip", (0.09, 0.03, 0.014), (0, 0.14, 0.008), col_mat("Steel", (0.7, 0.7, 0.72), 0.3, 1.0)); cl.parent = c
    c.rotation_mode = 'QUATERNION'
    return c

def make_trash(loc):
    t = cyl("Trash", 0.2, 0.62, (loc[0], loc[1], 0.31), col_mat("TrashGrey", (0.3, 0.32, 0.33), 0.5), 24, r2=0.22)
    # open top: inner dark disk
    cyl("TrashInner", 0.205, 0.004, (loc[0], loc[1], 0.55), col_mat("Black", (0.05, 0.05, 0.05), 0.4), 24)
    return t

def make_cuffs(name="Cuffs"):
    steel = col_mat("Steel", (0.7, 0.7, 0.72), 0.25, 1.0)
    root = bpy.data.objects.new(name, None); put(root)
    for i, x in enumerate((-0.05, 0.05)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.04, minor_radius=0.006, location=(x, 0, 0))
        t = bpy.context.active_object; t.name = name + "_ring%d" % i; t.data.materials.append(steel)
        t.users_collection[0].objects.unlink(t); put(t); t.parent = root
    ch = box(name + "_chain", (0.03, 0.008, 0.008), (0, 0, 0), steel); ch.parent = root
    root.rotation_mode = 'QUATERNION'
    return root

# ------------------------------------------------------------------ outside
def build_outside():
    CUR[0] = coll("Outside")
    asphalt = col_mat("Asphalt", (0.22, 0.22, 0.23), 0.85)
    box("Lot", (120, 70, 0.02), (0, -35, -0.012), asphalt)
    box("Sidewalk", (BW + 4, 5.0, 0.02), (0, -2.5, -0.005), col_mat("Concrete", (0.70, 0.69, 0.66), 0.8))
    line = col_mat("Paint", (0.95, 0.95, 0.92), 0.6)
    for row in (-14, -26, -42, -54):
        for i in range(-20, 21):
            box("Line", (0.12, 5.0, 0.004), (i * 2.8, row, 0.0), line)
    # crosswalk stripes in front of door
    for i in range(6):
        box("Cross", (4.0, 0.45, 0.004), (0, -6 - i * 0.9, 0.0), col_mat("PaintY", (0.95, 0.8, 0.15), 0.6))
    # parked cars
    rnd = random.Random(11)
    colors = [(0.7, 0.1, 0.1), (0.1, 0.2, 0.5), (0.85, 0.85, 0.85), (0.1, 0.1, 0.1), (0.5, 0.5, 0.55), (0.2, 0.4, 0.25), (0.8, 0.6, 0.2)]
    carc = coll("CarProtos", hide=True)
    protos = []
    for ci, cc in enumerate(colors):
        CUR[0] = coll("Car%d" % ci, carc)
        body = col_mat("CarPaint%d" % ci, cc, 0.25, 0.4)
        box("Body", (1.8, 4.4, 0.7), (0, 0, 0.6), body, bevel=0.12)
        box("Cabin", (1.6, 2.3, 0.6), (0, 0.2, 1.2), MAT["Glass"] if False else col_mat("CarGlass", (0.08, 0.1, 0.12), 0.05), bevel=0.12)
        for x in (-0.82, 0.82):
            for y in (-1.4, 1.4):
                cyl("Wheel", 0.33, 0.24, (x, y, 0.33), col_mat("Tire", (0.03, 0.03, 0.03), 0.8), 20, rot=(0, math.pi / 2, 0))
        protos.append(CUR[0])
    CUR[0] = coll("Cars")
    for row in (-14, -26, -42, -54):
        for i in range(-20, 20):
            if rnd.random() < 0.55 and abs(i * 2.8 + 1.4) > 3.5:
                instance(protos[rnd.randrange(len(protos))], (i * 2.8 + 1.4, row + rnd.choice((-1.5, 1.5)) * 0 + (2.6 if rnd.random() < 0.5 else -2.6), 0), rnd.choice((0, math.pi)), "Car")
    # light poles
    for x in range(-50, 51, 20):
        for y in (-20, -48):
            cyl("LotPole", 0.12, 9, (x, y, 4.5), col_mat("Steel", (0.7, 0.7, 0.72), 0.3, 1.0), 12)
            box("LotLamp", (1.2, 0.5, 0.25), (x, y, 9.0), col_mat("Steel", (0.7, 0.7, 0.72), 0.3, 1.0))
    CUR[0] = None
    return protos

def build_town(wm_bbox=None):
    CUR[0] = coll("Town")
    grass = col_mat("Grass", (0.32, 0.45, 0.20), 0.9)
    nt = grass.node_tree; p = nt.nodes["Principled BSDF"]
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 0.05
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (*lin((0.20, 0.27, 0.13)), 1); cr.color_ramp.elements[1].color = (*lin((0.25, 0.31, 0.16)), 1)
    tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], n.inputs[0])
    nt.links.new(n.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], p.inputs["Base Color"])
    box("Ground", (5000, 5000, 0.02), (0, 0, -0.03), grass)
    road = col_mat("Road", (0.17, 0.17, 0.18), 0.85)
    box("Highway", (1400, 14, 0.02), (0, -105, -0.015), road)
    for x in range(-700, 700, 12):
        box("Dash", (5, 0.2, 0.004), (x, -105, -0.004), col_mat("PaintY", (0.95, 0.8, 0.15), 0.6))
    for x in (-160, -75, 110, 200):
        box("Street", (10, 1400, 0.02), (x, 0, -0.018), road)
    box("Street2", (1400, 10, 0.02), (0, 140, -0.018), road)
    box("Street3", (1400, 10, 0.02), (0, -220, -0.018), road)
    rnd = random.Random(5)
    # houses
    hc = coll("HouseProtos", hide=True); hp = []
    for i, (wc, rc) in enumerate((((0.93, 0.90, 0.82), (0.35, 0.2, 0.15)), ((0.75, 0.82, 0.88), (0.25, 0.25, 0.28)),
                                  ((0.95, 0.95, 0.95), (0.4, 0.15, 0.12)), ((0.85, 0.75, 0.55), (0.2, 0.2, 0.22)))):
        CUR[0] = coll("House%d" % i, hc)
        box("Walls", (10, 8, 3.2), (0, 0, 1.6), col_mat("HouseW%d" % i, wc, 0.8))
        me = bpy.data.meshes.new("roof"); bm = bmesh.new()
        vs = [bm.verts.new(v) for v in ((-5.5, -4.5, 3.2), (5.5, -4.5, 3.2), (5.5, 4.5, 3.2), (-5.5, 4.5, 3.2), (-5.5, 0, 5.4), (5.5, 0, 5.4))]
        for f in ((0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)): bm.faces.new([vs[i] for i in f])
        bm.to_mesh(me); bm.free(); r = put(bpy.data.objects.new("Roof", me)); me.materials.append(col_mat("HouseR%d" % i, rc, 0.7))
        hp.append(CUR[0])
    tc_ = coll("TreeProtos", hide=True); tp = []
    for i in range(3):
        CUR[0] = coll("Tree%d" % i, tc_)
        cyl("Trunk", 0.25, 4, (0, 0, 2), col_mat("Bark", (0.3, 0.2, 0.12), 0.9), 8)
        h = 7 + i * 2
        cyl("Crown", 2.2 + i * 0.3, h, (0, 0, 3 + h / 2), col_mat("Pine%d" % i, (0.12 + 0.03 * i, 0.28, 0.12), 0.9), 10, r2=0.1)
        tp.append(CUR[0])
    CUR[0] = coll("TownInst")
    mn, mx = wm_bbox if wm_bbox else (Vector((-90, -100, 0)), Vector((90, 80, 0)))
    def free(x, y, m=0):
        if mn.x - 8 - m < x < mx.x + 8 + m and mn.y - 8 - m < y < mx.y + 8 + m: return False
        if abs(y + 105) < 12 or abs(y - 140) < 9 or abs(y + 220) < 9: return False
        for sx in (-160, -75, 110, 200):
            if abs(x - sx) < 10: return False
        return True
    for k in range(260):
        x = rnd.uniform(-450, 450); y = rnd.uniform(-450, 450)
        if free(x, y, 5): instance(hp[rnd.randrange(4)], (x, y, 0), rnd.choice((0, math.pi / 2)) + rnd.uniform(-0.1, 0.1), "House")
    for k in range(1300):
        x = rnd.uniform(-500, 500); y = rnd.uniform(-500, 500)
        if free(x, y): instance(tp[rnd.randrange(3)], (x, y, 0), rnd.uniform(0, 6), "Tree")
    # water tower with GEORGIA
    p = TX.text_tex("georgia", "GEORGIA", 1024, 256, (235, 235, 230), (0, 70, 150), 170)
    cyl("WTLegs", 0.6, 22, (-120, 100, 11), col_mat("Steel", (0.7, 0.7, 0.72), 0.3, 1.0), 12)
    tank = cyl("WTTank", 7, 7, (-120, 100, 25.5), img_mat("WTMat", p, 0.6), 32)
    CUR[0] = None

# ------------------------------------------------------------------ build everything
def build_entrance(T):
    """MEGAMART sign over the Walmart-model entrance + automatic sliding glass doors in the cut doorway."""
    CUR[0] = coll("Entrance")
    plane("SignMEGAMART", 13.5, 2.9, (0.27, -3.9, 6.9), uv_mat("SignMat", T["sign"], 0.4, emit=0.0))
    box("SignBack", (13.7, 0.12, 3.1), (0.27, -3.8, 6.9), col_mat("MegaBlue", (0.0, 0.33, 0.67), 0.5))
    glass = bpy.data.materials.new("Glass"); glass.use_nodes = True
    gp = glass.node_tree.nodes["Principled BSDF"]
    gp.inputs["Base Color"].default_value = (0.85, 0.95, 0.95, 1); gp.inputs["Roughness"].default_value = 0.02
    gp.inputs["Transmission Weight"].default_value = 1.0; gp.inputs["IOR"].default_value = 1.05
    MAT["Glass"] = glass
    frame = col_mat("DoorFrame", (0.55, 0.57, 0.6), 0.3, 1.0)
    W, H, Y = 2.2, 2.45, -2.42
    box("DoorHeader", (W + 0.2, 0.16, 0.14), (0, Y, H + 0.07), frame)
    for x in (-W / 2 - 0.05, W / 2 + 0.05):
        box("DoorJamb", (0.1, 0.16, H + 0.14), (x, Y, (H + 0.14) / 2), frame)
    box("DoorSensor", (0.4, 0.12, 0.08), (0, Y - 0.12, H + 0.0), col_mat("Black", (0.05, 0.05, 0.05), 0.4))
    doors = []
    for i, x in enumerate((-W / 4, W / 4)):
        d = box("SlideDoor%d" % i, (W / 2, 0.03, H - 0.02), (x, Y - 0.03 * (i * 2 - 1), (H - 0.02) / 2), glass)
        for nm, sz, lc in (("B", (W / 2, 0.05, 0.07), (0, 0, -(H - 0.02) / 2 + 0.035)), ("T", (W / 2, 0.05, 0.07), (0, 0, (H - 0.02) / 2 - 0.035)),
                           ("S", (0.06, 0.05, H - 0.02), ((W / 4 - 0.03) * (1 if i == 0 else -1), 0, 0))):
            fr = box("SlideFrame%s%d" % (nm, i), sz, lc, frame); fr.parent = d
        d["closed_x"] = x
        doors.append(d)
    box("DoorMat", (2.4, 1.6, 0.012), (0, -1.1, 0.04), col_mat("Mat", (0.15, 0.15, 0.17), 0.95))
    L = bpy.data.objects.new("DoorwayLight", bpy.data.lights.new("DoorwayLight", 'AREA')); put(L)
    L.data.size = 2.0; L.data.size_y = 2.4; L.data.shape = 'RECTANGLE'; L.data.energy = 250; L.location = (0, -2.3, 2.4)
    CUR[0] = None
    return doors

def build_all():
    import models as MD
    T = TX.all_textures()
    sun = world_sky()
    W = MD.import_walmart()
    I = MD.import_interior()
    doors = build_entrance(T)
    build_interior_lights()
    lane = build_lane(T)
    protos = make_products_proto(T)
    D = build_displays(T, None)
    build_town(W["bbox"])
    exclude_hidden()
    return dict(T=T, doors=doors, lane=lane, protos=protos, sun=sun, W=W, I=I, D=D)

# ------------------------------------------------------------------ late props
def register_screens(T, lane):
    """Two screen materials for the register: normal total and the absurd change."""
    import textures as TX2
    p1 = TX2.register_screen([("TOTAL", 40, (200, 220, 255)), ("$1,600.00", 90, (255, 255, 255)), ("CASH:  $1,000,000.00", 40, (120, 255, 140))], "screen_total")
    p2 = TX2.register_screen([("CASH  $1,000,000.00", 38, (200, 220, 255)), ("CHANGE:", 60, (255, 220, 60)), ("$998,400", 110, (80, 255, 120))], "screen_change")
    scr = lane["screen"]
    faces = []
    for nm, p in (("ScreenTotal", p1), ("ScreenChange", p2)):
        f = plane(nm, 0.33, 0.235, (scr.location.x - 0.0215, scr.location.y, scr.location.z), uv_mat(nm + "Mat", p, 0.3, emit=1.2),
                  rot=(math.pi / 2, 0, -math.pi / 2))
        faces.append(f)
    return faces

def make_phone_book(T, name="PhoneBook"):
    """Open phone book: two page blocks + cover, origin at spine bottom. One page can flip (child 'Flip')."""
    pagem = uv_mat("PhoneBookPages", T["phonebook"], 0.8)
    cover = col_mat("BookCover", (0.95, 0.80, 0.15), 0.6)
    root = bpy.data.objects.new(name, None); put(root); root.rotation_mode = 'QUATERNION'
    W, D, th = 0.21, 0.27, 0.025
    for sx in (-1, 1):
        blk = box(name + "_blk%d" % sx, (W, D, th), (sx * W / 2, 0, th / 2), cover); blk.parent = root
    # page images on top (left/right halves of the texture)
    top = plane(name + "_pages", 2 * W, D, (0, 0, th + 0.0008), pagem, rot=(0, 0, 0)); top.parent = root
    flip_pivot = bpy.data.objects.new(name + "_flip", None); put(flip_pivot); flip_pivot.parent = root
    flip_pivot.location = (0, 0, th + 0.0016); flip_pivot.rotation_mode = 'XYZ'
    pg = box(name + "_page", (W * 0.98, D * 0.98, 0.0008), (W / 2, 0, 0), col_mat("PaperY", (0.98, 0.92, 0.55), 0.8))
    pg.parent = flip_pivot
    root["flip"] = flip_pivot.name
    return root, flip_pivot

def make_police_car(origin):
    """Police cruiser (exterior shell + back-seat interior). Faces +X. origin = floor centre of the rear seat area."""
    CUR[0] = coll("PoliceCar")
    ox, oy, oz = origin
    black = col_mat("CruiserBlack", (0.03, 0.03, 0.035), 0.3, 0.3)
    white = col_mat("CruiserWhite", (0.92, 0.92, 0.92), 0.3, 0.2)
    seat = col_mat("SeatVinyl", (0.10, 0.10, 0.11), 0.55)
    trim = col_mat("Trim", (0.18, 0.18, 0.2), 0.6)
    glass = MAT["Glass"]
    parts = []
    def P(o): parts.append(o); return o
    # floor & body (open-ish shell: floor, sides below windows, roof)
    P(box("CarFloor", (4.6, 1.75, 0.08), (ox + 0.4, oy, oz + 0.12), trim))
    # +Y side: rear door opening (x from ox-0.85 to ox+0.5) with the door swung open
    P(box("RockerLf", (1.85, 0.08, 0.55), (ox + 1.775, oy + 0.88, oz + 0.43), white))
    P(box("RockerLr", (0.8, 0.08, 0.55), (ox - 1.25, oy + 0.88, oz + 0.43), white))
    P(box("SillL", (1.35, 0.08, 0.14), (ox - 0.175, oy + 0.88, oz + 0.23), white))
    door = P(box("RearDoor", (1.3, 0.07, 0.95), (0, 0, 0), white))
    door.data.transform(Matrix.Translation((-0.65, 0, 0)))
    door.location = (ox + 0.5, oy + 0.9, oz + 0.70); door.rotation_euler = (0, 0, math.radians(-68))
    dwin = P(box("RearDoorWin", (1.1, 0.01, 0.42), (-0.62, 0.0, 0.62), glass)); dwin.parent = door
    dtr = P(box("RearDoorTrim", (1.25, 0.02, 0.5), (-0.65, -0.045, 0.0), trim)); dtr.parent = door
    P(box("RockerR", (4.6, 0.08, 0.55), (ox + 0.4, oy - 0.88, oz + 0.43), white))
    P(box("DoorTrimLf", (1.8, 0.03, 0.42), (ox + 1.4, oy + 0.835, oz + 0.62), trim))
    P(box("DoorTrimR", (4.4, 0.03, 0.42), (ox + 0.4, oy - 0.835, oz + 0.62), trim))
    P(box("Roof", (2.4, 1.6, 0.06), (ox + 0.25, oy, oz + 1.38), black))
    P(box("Headliner", (2.3, 1.5, 0.01), (ox + 0.25, oy, oz + 1.345), col_mat("Headliner", (0.55, 0.55, 0.52), 0.9)))
    P(box("Window", (2.2, 0.01, 0.45), (ox + 0.25, oy - 0.86, oz + 1.08), glass))
    P(box("WindowLf", (0.85, 0.01, 0.45), (ox + 0.95, oy + 0.86, oz + 1.08), glass))
    for s in (1, -1):
        P(box("Pillar", (0.08, 0.06, 0.5), (ox - 0.9, oy + s * 0.85, oz + 1.1), black))
        P(box("PillarB", (0.08, 0.06, 0.5), (ox + 0.5, oy + s * 0.85, oz + 1.1), black))
    P(box("RearGlass", (0.01, 1.5, 0.42), (ox - 0.98, oy, oz + 1.1), glass))
    P(box("Hood", (1.5, 1.75, 0.5), (ox + 2.1, oy, oz + 0.45), black))
    P(box("Trunk", (1.0, 1.75, 0.55), (ox - 1.45, oy, oz + 0.47), black))
    P(box("Windshield", (0.01, 1.5, 0.5), (ox + 1.4, oy, oz + 1.08), glass))
    # rear bench seat: cushion top at oz+0.48, backrest leaning back
    P(box("SeatCushion", (0.55, 1.5, 0.16), (ox - 0.38, oy, oz + 0.40), seat, bevel=0.03))
    bk = P(box("SeatBack", (0.14, 1.5, 0.62), (ox - 0.78, oy, oz + 0.78), seat, bevel=0.03)); bk.rotation_euler = (0, math.radians(-12), 0)
    # cage partition + front seat backs
    me = bpy.data.meshes.new("Cage"); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=14, y_segments=8, size=0.5)
    bmesh.ops.scale(bm, vec=(1.5, 0.75, 1), verts=bm.verts); bm.to_mesh(me); bm.free()
    cage = P(put(bpy.data.objects.new("Cage", me))); me.materials.append(col_mat("Steel", (0.7, 0.7, 0.72), 0.3, 1.0))
    cage.location = (ox + 0.55, oy, oz + 1.0); cage.rotation_euler = (0, math.radians(90), 0)
    wf = cage.modifiers.new("wf", 'WIREFRAME'); wf.thickness = 0.008
    P(box("CageFrame", (0.06, 1.55, 0.06), (ox + 0.55, oy, oz + 0.62), trim))
    for s in (1, -1):
        P(box("FrontSeat", (0.15, 0.55, 0.62), (ox + 0.75, oy + s * 0.4, oz + 0.75), seat, bevel=0.03))
    # light bar on the roof
    P(box("LightBarR", (0.25, 0.6, 0.08), (ox + 0.25, oy + 0.32, oz + 1.45), col_mat("LBRed", (0.8, 0.05, 0.05), 0.2)))
    P(box("LightBarB", (0.25, 0.6, 0.08), (ox + 0.25, oy - 0.32, oz + 1.45), col_mat("LBBlue", (0.05, 0.15, 0.8), 0.2)))
    for x in (-1.35, 1.95):
        for s in (1, -1):
            P(cyl("CarWheel", 0.33, 0.25, (ox + x, oy + s * 0.82, oz + 0.33), col_mat("Tire", (0.03, 0.03, 0.03), 0.8), 20, rot=(math.pi / 2, 0, 0)))
    L = bpy.data.objects.new("CarFill", bpy.data.lights.new("CarFill", 'AREA')); put(L)
    L.data.size = 1.2; L.data.energy = 60; L.location = (ox + 0.2, oy, oz + 1.30)
    CUR[0] = None
    return dict(seat_top=oz + 0.48, seat_front_x=ox - 0.105, floor_z=oz + 0.16, parts=parts)
