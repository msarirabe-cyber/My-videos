"""Liquidity short - set, prop and character builders (Blender / bpy 4.2).

Mansion set at the origin (front faces -Y), pet shop at x=+200.
"""
import bpy, bmesh, math, os, sys, glob
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'mocap')); sys.path.insert(0, os.path.join(REPO, 'mocap', 'examples'))
import scene_utils as su

FONT_PATH = (glob.glob('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf') +
             glob.glob('/usr/share/fonts/opentype/inter/Inter-Bold.otf') +
             glob.glob('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))[0]
SHOP = Vector((400, 0, 0))

_mats = {}


def M(name, color, rough=0.5, metal=0.0, emit=0.0, alpha=1.0, trans=0.0):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit
    if trans:
        b.inputs['Transmission Weight'].default_value = trans
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    _mats[name] = m
    return m


def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def box(name, c, s, mat=None, parent=None, bevel=0.0):
    o = su.box(name, c, s, mat, parent)
    if bevel:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 2
    return o


def cyl(name, c, r, h, mat=None, verts=24, rot=(0, 0, 0), r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=c, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h, location=c, rotation=rot)
    o = bpy.context.object; o.name = name
    if mat: o.data.materials.append(mat)
    return o


def sphere(name, c, r, mat=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=c, segments=24, ring_count=12)
    o = bpy.context.object; o.name = name; o.scale = scale
    if mat: o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def torus(name, c, R, r, mat=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=c, rotation=rot, major_segments=32, minor_segments=8)
    o = bpy.context.object; o.name = name
    if mat: o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


_font = None


def text(name, body, c, size, mat, rot=(math.radians(90), 0, 0), extrude=0.02, align='CENTER'):
    global _font
    if _font is None:
        _font = bpy.data.fonts.load(FONT_PATH)
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.font = _font; cu.size = size
    cu.extrude = extrude; cu.align_x = align; cu.align_y = 'CENTER'
    o = bpy.data.objects.new(name, cu); link(o); o.location = c; o.rotation_euler = rot
    o.data.materials.append(mat)
    return o


# ---------------------------------------------------------------- world
def world_day():
    scn = bpy.context.scene
    w = bpy.data.worlds.new('sky'); scn.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(48); sky.sun_rotation = math.radians(200)
    sky.altitude = 100; sky.air_density = 1.0; sky.dust_density = 0.6
    nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.08
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(42), math.radians(10), math.radians(20)))
    sun = bpy.context.object; sun.name = 'Sun'; sun.data.energy = 3.2; sun.data.angle = math.radians(1.5)
    sun.data.color = (1.0, 0.96, 0.9)
    return sun


# ---------------------------------------------------------------- mansion
def palm(name, at, h=8.0, lean=(0.0, 0.0)):
    trunk_m = M('palm_trunk', (0.42, 0.32, 0.22), 0.9); leaf_m = M('palm_leaf', (0.12, 0.42, 0.12), 0.6)
    segs = 10; parts = []
    for i in range(segs):
        t = i / segs
        p = Vector((at[0] + lean[0] * t * t * h, at[1] + lean[1] * t * t * h, at[2] + t * h + h / segs / 2))
        parts.append(cyl(f'{name}_tr{i}', p, 0.26 - 0.1 * t, h / segs * 1.02, trunk_m, 12, r2=0.24 - 0.1 * t))
    top = Vector((at[0] + lean[0] * h, at[1] + lean[1] * h, at[2] + h))
    for k in range(9):
        a = k / 9 * 2 * math.pi
        bpy.ops.mesh.primitive_plane_add(size=1)
        lf = bpy.context.object; lf.name = f'{name}_leaf{k}'
        bm = bmesh.new(); bm.from_mesh(lf.data); bm.clear()
        n = 8; L = 3.4; vs = []
        for j in range(n + 1):  # drooping frond as a strip
            u = j / n; wdt = 0.55 * math.sin(math.pi * min(1, u * 1.1)) + 0.05
            x = u * L; z = 0.6 * u - 2.2 * u * u
            vs.append((bm.verts.new((x, -wdt, z - 0.15 * wdt)), bm.verts.new((x, 0, z + 0.05)), bm.verts.new((x, wdt, z - 0.15 * wdt))))
        for j in range(n):
            for c in range(2):
                bm.faces.new((vs[j][c], vs[j + 1][c], vs[j + 1][c + 1], vs[j][c + 1]))
        bm.to_mesh(lf.data); bm.free()
        lf.location = top; lf.rotation_euler = (0, 0, a); lf.data.materials.append(leaf_m)
        sol = lf.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.03
        parts.append(lf)
    sphere(f'{name}_crown', top, 0.35, trunk_m)
    return parts


def build_mansion():
    import liq_assets as A
    white = A.tex_mat('white_stucco', 0.35)
    trim = A.tex_mat('marble_01', 0.6)
    glass = M('glass', (0.25, 0.42, 0.6), 0.05, 0.3)
    gold = M('gold', (1.0, 0.62, 0.12), 0.28, 1.0)
    roof = M('roof', (0.55, 0.57, 0.6), 0.6)
    lawn = A.tex_mat('sparse_grass', 0.3, hsv=(0.62, 1.15, 1.7))
    stone = A.tex_mat('patterned_concrete_pavers', 0.4)
    wood = M('door_wood', (0.22, 0.12, 0.07), 0.4)
    water = M('water', (0.45, 0.75, 0.9), 0.02, 0.0, 0, 1, 0.85)
    hedge = M('hedge', (0.1, 0.32, 0.1), 0.8)
    # ground + drive
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0)); g = bpy.context.object; g.name = 'Lawn'; g.data.materials.append(lawn)
    box('Driveway', (0, -40, 0.01), (5, 64, 0.02), stone)
    box('Forecourt', (0, -12, 0.012), (26, 12, 0.02), stone)
    # main house block (front face at y=0)
    W, D, H = 30, 16, 11
    box('House', (0, D / 2, H / 2), (W, D, H), white)
    box('Wing_L', (-W / 2 - 7, D / 2 + 2, 4), (14, 12, 8), white)
    box('Wing_R', (W / 2 + 7, D / 2 + 2, 4), (14, 12, 8), white)
    box('Cornice', (0, D / 2, H + 0.25), (W + 0.8, D + 0.8, 0.5), trim)
    box('Roof', (0, D / 2, H + 1.2), (W - 1, D - 1, 1.6), roof)
    for s in (-1, 1):
        box(f'WingCornice{s}', (s * (W / 2 + 7), D / 2 + 2, 8.2), (14.6, 12.6, 0.4), trim)
    # portico: steps, columns, pediment
    for i in range(4):
        box(f'Step{i}', (0, -1.0 - (3 - i) * 0.45 - 4.2, 0.15 + i * 0.3), (12 - i * 0.4, 2.0 + (3 - i) * 0.9 * 0 + 1.0, 0.3), trim)
    box('Porch', (0, -2.6, 0.6), (12, 5.2, 1.2), trim)
    for i in range(6):
        x = -5 + i * 2
        cyl(f'Col{i}', (x, -4.6, 1.2 + 4.4), 0.38, 8.8, trim, 24)
        box(f'ColBase{i}', (x, -4.6, 1.35), (0.95, 0.95, 0.3), trim)
        box(f'ColCap{i}', (x, -4.6, 10.1), (0.95, 0.95, 0.3), trim)
    box('Entablature', (0, -2.6, 10.6), (12.6, 5.6, 0.8), trim)
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=1, depth=1)
    ped = bpy.context.object; ped.name = 'Pediment'
    ped.rotation_euler = (math.radians(90), math.radians(90), 0); ped.scale = (1.8, 6.6, 5.4)
    ped.location = (0, -2.6, 11.0 + 0.9); ped.data.materials.append(trim)
    # door
    box('Door', (0, -0.05, 1.2 + 1.9), (2.4, 0.2, 3.8), wood)
    box('DoorFrame', (0, -0.02, 1.2 + 1.95), (2.9, 0.15, 4.1), gold)
    sphere('DoorKnob', (0.7, -0.2, 3.0), 0.08, gold)
    # windows
    for row, z in enumerate((3.6, 7.8)):
        for x in (-12, -8.5, 8.5, 12):
            box(f'Win{row}_{x}', (x, -0.06, z), (1.8, 0.12, 2.4), glass)
            box(f'WinF{row}_{x}', (x, -0.03, z), (2.1, 0.1, 2.7), trim)
        if row == 1:
            for x in (-3, 0, 3):
                box(f'WinP_{x}', (x, -0.06, z), (1.6, 0.12, 2.2), glass)
    for s in (-1, 1):
        for x in (3, 7, 11):
            box(f'WingWin{s}_{x}', (s * (W / 2 + x - 3), 1.95, 3.8), (1.8, 0.12, 2.4), glass)
    # fountain on the forecourt
    F = Vector((0, -16, 0))
    cyl('FountainBasin', F + Vector((0, 0, 0.35)), 4.0, 0.7, trim, 48)
    cyl('FountainWater', F + Vector((0, 0, 0.62)), 3.75, 0.1, water, 48)
    cyl('FountainColumn', F + Vector((0, 0, 1.2)), 0.45, 2.0, trim, 24)
    cyl('FountainBowl', F + Vector((0, 0, 2.3)), 1.4, 0.35, trim, 32, r2=0.6)
    cyl('FountainBowlWater', F + Vector((0, 0, 2.48)), 1.3, 0.05, water, 32)
    cyl('FountainTop', F + Vector((0, 0, 3.0)), 0.18, 1.0, trim, 16)
    sphere('FountainJet', F + Vector((0, 0, 3.6)), 0.25, water, (1, 1, 1.6))
    # hedges (code), real palms (Jungle Trees, CC BY), iron gate + potted plants (Poly Haven, CC0)
    for s in (-1, 1):
        box(f'Hedge{s}', (s * 15, -6.5, 0.6), (8, 1.2, 1.2), hedge, bevel=0.3)
        for i, y in enumerate((-22, -32, -42, -52)):
            A.palm(f'Palm{s}_{i}', Vector((s * 5.8, y, 0)), 8.5 + (i % 2) * 1.5, idx=(3, 5)[i % 2], rot_z=i * 1.3 + s)
        A.palm(f'PalmH{s}', Vector((s * 19.5, -3.5, 0)), 10.5, idx=4, rot_z=s * 0.7)
        A.ph('potted_plant_01', Vector((s * 1.9, -1.2, 1.2)), f'DoorPlant{s}', height=1.5)
        A.ph('potted_plant_02', Vector((s * 6.6, -5.4, 0.0)), f'StepPlant{s}', height=1.0)
    gate, gms = A.ph('large_iron_gate', Vector((0, -70, 0)), 'Gate', height=3.0, width=5.4)
    for s in (-1, 1):
        box(f'GatePier{s}', (s * 1.95, -70, 1.7), (0.8, 0.8, 3.4), trim)
    return F


def for_sale_sign(at=(9.0, -18.0, 0), rot_z=math.radians(-15)):
    post = M('sign_post', (0.95, 0.95, 0.95), 0.5)
    red = M('sign_red', (0.8, 0.06, 0.06), 0.4)
    wtxt = M('white_text', (1, 1, 1), 0.4)
    root = bpy.data.objects.new('ForSale', None); link(root); root.location = at; root.rotation_euler = (0, 0, rot_z)
    p = box('FS_post', (0, 0, 1.3), (0.12, 0.12, 2.6), post, root)
    arm_ = box('FS_arm', (0.65, 0, 2.5), (1.5, 0.1, 0.1), post, root)
    bd = box('FS_board', (0.75, 0, 1.75), (1.3, 0.06, 0.85), red, root)
    for o, t, z, s in (('FS_t1', 'FOR', 1.98, 0.32), ('FS_t2', 'SALE', 1.6, 0.36)):
        tx = text(o, t, (0.75, -0.05, z), s, wtxt); tx.parent = root
    return root


# ---------------------------------------------------------------- pet shop
def wire_cage(name, at, r=0.22, h=0.42, bars=20, mat=None, parent=None):
    mat = mat or M('cage_wire', (0.75, 0.72, 0.6), 0.3, 1.0)
    base_m = M('cage_base', (0.25, 0.18, 0.12), 0.5)
    root = bpy.data.objects.new(name, None); link(root); root.location = at
    if parent: root.parent = parent
    parts = [cyl(f'{name}_base', (0, 0, 0.025), r + 0.02, 0.05, base_m, 32)]
    for i in range(bars):
        a = i / bars * 2 * math.pi
        parts.append(cyl(f'{name}_bar{i}', (r * math.cos(a), r * math.sin(a), 0.05 + h / 2), 0.004, h, mat, 6))
    for z in (0.06, 0.05 + h * 0.5, 0.05 + h):
        parts.append(torus(f'{name}_ring{z:.2f}', (0, 0, z), r, 0.005, mat))
    # dome made of arcs
    for i in range(bars // 2):
        a = i / (bars // 2) * math.pi
        parts.append(torus(f'{name}_arc{i}', (0, 0, 0.05 + h), r, 0.004, mat, (math.radians(90), 0, a)))
    parts.append(torus(f'{name}_hook', (0, 0, 0.05 + h + r + 0.03), 0.03, 0.005, mat, (math.radians(90), 0, 0)))
    for p in parts:
        p.parent = root
    # floor of the cage = top of base: z = 0.05 (local)
    root['floor_z'] = 0.05; root['radius'] = r
    return root


def build_petshop():
    """interior (code room shell with Poly Haven textures + Poly Haven furniture) and the street outside."""
    import liq_assets as A
    o = SHOP
    floor_m = A.tex_mat('wood_floor', 0.6, hsv=(0.5, 1.0, 1.5))
    wall_m = A.tex_mat('painted_plaster_wall', 0.5, tint=(1.0, 0.93, 0.8))
    wall2 = A.tex_mat('painted_plaster_wall', 0.5, tint=(0.55, 0.78, 0.6))
    top_m = M('counter_top', (0.75, 0.72, 0.66), 0.3)
    gold = M('gold', (1.0, 0.62, 0.12), 0.28, 1.0)
    # room 10 x 8 x 3.6; front wall (y=-4) has a shop window and the door at x=+2.9
    box('ShopFloor', o + Vector((0, 0, -0.05)), (10, 8, 0.1), floor_m)
    box('ShopBack', o + Vector((0, 4, 1.8)), (10, 0.2, 3.6), wall2)
    box('ShopLeft', o + Vector((-5, 0, 1.8)), (0.2, 8, 3.6), wall_m)
    box('ShopRight', o + Vector((5, 0, 1.8)), (0.2, 8, 3.6), wall_m)
    box('ShopCeil', o + Vector((0, 0, 3.65)), (10, 8, 0.1), M('ceiling', (0.9, 0.88, 0.84), 0.8))
    box('ShopFrontL', o + Vector((-4.3, -4, 1.8)), (1.4, 0.2, 3.6), wall_m)
    box('ShopFrontM', o + Vector((1.25, -4, 1.8)), (1.5, 0.2, 3.6), wall_m)
    box('ShopFrontR', o + Vector((4.4, -4, 1.8)), (1.2, 0.2, 3.6), wall_m)
    box('ShopFrontTop', o + Vector((-1.9, -4, 3.2)), (4.8, 0.2, 0.8), wall_m)
    box('ShopFrontTop2', o + Vector((2.9, -4, 3.25)), (1.8, 0.2, 0.7), wall_m)
    box('ShopFrontLow', o + Vector((-1.9, -4, 0.3)), (4.8, 0.2, 0.6), wall_m)
    box('ShopWindow', o + Vector((-1.9, -4.0, 1.7)), (4.8, 0.04, 2.2), M('shop_glass', (0.8, 0.9, 0.95), 0.02, 0, 0, 1, 0.95))
    door = box('ShopDoor', o + Vector((2.9, -3.95, 1.3)), (1.7, 0.08, 2.6), M('door_green', (0.12, 0.32, 0.2), 0.4))
    # door hinges on its left edge: parent to a pivot so it can swing
    piv = bpy.data.objects.new('ShopDoorPivot', None); link(piv); piv.location = o + Vector((3.75, -3.95, 0))
    bpy.context.view_layer.update()
    door.parent = piv; door.matrix_parent_inverse = piv.matrix_world.inverted()
    dh = box('DoorHandle', o + Vector((2.25, -4.02, 1.1)), (0.04, 0.06, 0.25), gold); dh.parent = door; dh.matrix_parent_inverse = door.matrix_world.inverted()
    bell = cyl('DoorBell', o + Vector((2.9, -3.75, 2.75)), 0.07, 0.1, gold, 16, r2=0.02)
    # counter: Poly Haven modern_wooden_cabinet, raised to counter height, with a code top
    C = o + Vector((0, 0.6, 0))
    cab, cms = A.ph('modern_wooden_cabinet', C, 'Counter', length=4.0)
    s0 = cab.scale[0]   # uniform scale from length=4; now set real counter depth 0.75 m and height 0.98 m
    cab.scale = (s0, 0.75 / 0.52, 0.98 / 0.68)
    bpy.context.view_layer.update()
    ctop = A.top_z(cms)
    counter_top_z = ctop + 0.05
    box('CounterTop', C + Vector((0, -0.04, ctop + 0.025)), (4.2, 0.95, 0.05), top_m, bevel=0.01)
    # cash register (Poly Haven, CC0), drawer object kept separate for the drawer slide
    R = C + Vector((1.4, 0.05, counter_top_z))
    reg, rms = A.ph('CashRegister_01', R, 'Register', height=0.42, rot_z=math.radians(180))
    drawer = [m for m in rms if 'drawer' in m.name.lower()]
    # the pigeon cage on the counter (left), + price tag
    cage = wire_cage('PigeonCage', C + Vector((-0.6, -0.1, counter_top_z)), 0.30, 0.50, 26)
    tag_m = M('tag_paper', (0.99, 0.97, 0.9), 0.6)
    red = M('tag_red', (0.75, 0.05, 0.05), 0.5)
    tag = box('PriceTag', C + Vector((-0.1, -0.38, counter_top_z + 0.09)), (0.34, 0.01, 0.16), tag_m)
    tag.rotation_euler = (math.radians(-12), 0, 0)
    t = text('PriceTagText', 'PIGEON - $10', C + Vector((-0.1, -0.395, counter_top_z + 0.09)), 0.045, red, extrude=0.002)
    t.rotation_euler = (math.radians(78), 0, 0)
    box('TagStand', C + Vector((-0.1, -0.36, counter_top_z + 0.005)), (0.1, 0.06, 0.01), tag_m)
    # back wall: Poly Haven shelves with boxes and crates; more cages on stands
    for i, x in enumerate((-3.6, -2.4, -1.2)):
        A.ph('Shelf_01', o + Vector((x, 3.75, 0)), f'Shelf{i}', height=2.1)
    for i, (x, z) in enumerate(((-3.6, 0.95), (-2.4, 0.95), (-1.2, 1.35), (-3.6, 1.75))):
        A.ph('cardboard_box_01', o + Vector((x, 3.75, z)), f'Box{i}', height=0.28)
    A.ph('wooden_crate_01', o + Vector((0.6, 3.5, 0)), 'Crate0', length=0.8)
    A.ph('wooden_crate_01', o + Vector((0.6, 3.5, 0.36)), 'Crate1', length=0.8, rot_z=0.1)
    A.ph('potted_plant_02', o + Vector((-4.3, -3.3, 0)), 'ShopPlant', height=0.9)
    clock, _ = A.ph('wall_clock', o + Vector((2.3, 3.88, 2.5)), 'ShopClock', height=0.35)
    clock.rotation_euler = (math.radians(90), 0, 0) if False else clock.rotation_euler
    wood = A.tex_mat('wood_floor', 0.8, tint=(0.8, 0.6, 0.45))
    for i, (x, y) in enumerate(((3.2, 3.2), (4.1, 2.4), (3.6, 1.2))):
        box(f'CageStand{i}', o + Vector((x, y, 0.45)), (0.5, 0.5, 0.9), wood)
        wire_cage(f'Cage{i}', o + Vector((x, y, 0.9)), 0.2, 0.38)
    wire_cage('HangCage', o + Vector((-3.8, 1.5, 1.9)), 0.2, 0.36)
    cyl('HangChain', o + Vector((-3.8, 1.5, 3.05)), 0.006, 1.2, M('cage_wire', (0.75, 0.72, 0.6), 0.3, 1.0))
    # warm interior lights
    for x in (-2.5, 2.5):
        bpy.ops.object.light_add(type='AREA', location=o + Vector((x, 0, 3.5)))
        Lt = bpy.context.object; Lt.data.energy = 220; Lt.data.size = 2.5; Lt.data.color = (1.0, 0.88, 0.7)
    bpy.ops.object.light_add(type='POINT', location=o + Vector((0, -2, 2.6)))
    bpy.context.object.data.energy = 60; bpy.context.object.data.color = (1, 0.9, 0.75)
    build_street(o)
    return {'counter': C, 'top_z': counter_top_z, 'cage': cage, 'register': R, 'drawer': drawer,
            'door': door, 'door_pivot': piv, 'bell': bell}


def build_street(o):
    """outside the pet shop: sidewalk + road, the shop facade between two Old Apartment Buildings
    (CC BY, jimbogies), street furniture from Poly Haven, Manhattan (CC BY) far behind."""
    import liq_assets as A
    asphalt = A.tex_mat('clean_asphalt', 0.25)
    walk = A.tex_mat('concrete_pavers', 0.6)
    facade = A.tex_mat('painted_plaster_wall', 0.4, tint=(0.35, 0.6, 0.45))
    box('Sidewalk', o + Vector((0, -7, -0.075)), (60, 6, 0.15), walk)
    box('Road', o + Vector((0, -16, -0.17)), (80, 12, 0.04), asphalt)
    box('StreetGround', o + Vector((0, 11.0, -0.03)), (80, 30, 0.04), walk)
    # shop facade (front of the room) with sign
    box('FacadeL', o + Vector((-4.3, -4.12, 2.2)), (1.6, 0.06, 4.4), facade)
    box('FacadeR', o + Vector((4.45, -4.12, 2.2)), (1.3, 0.06, 4.4), facade)
    box('FacadeTop', o + Vector((0, -4.15, 4.05)), (10.4, 0.06, 0.9), facade)
    box('ShopRoof', o + Vector((0, 0.1, 4.45)), (10.4, 8.6, 0.12), M('roof_tar', (0.25, 0.25, 0.26), 0.9))
    box('ShopSideL', o + Vector((-5.15, 0, 2.25)), (0.1, 8.4, 4.5), facade)
    box('ShopSideR', o + Vector((5.15, 0, 2.25)), (0.1, 8.4, 4.5), facade)
    box('FacadeMid', o + Vector((1.25, -4.12, 1.8)), (1.5, 0.06, 3.58), facade)
    sign = box('ShopSign', o + Vector((-0.5, -4.2, 4.05)), (4.2, 0.08, 0.7), M('sign_cream', (0.97, 0.93, 0.8), 0.5))
    text('ShopSignText', 'PET SHOP', o + Vector((-0.5, -4.26, 4.05)), 0.45, M('sign_green', (0.08, 0.35, 0.18), 0.5), extrude=0.02)
    box('Awning', o + Vector((-1.5, -4.6, 3.45)), (5.8, 1.0, 0.06), M('awning', (0.12, 0.45, 0.25), 0.6)).rotation_euler = (math.radians(-15), 0, 0)
    # neighbours: Old Apartment Building either side (scaled to 5 floors ~ 15 m)
    apt, ams = A.repo('Old_Apartment_Building.usdz', o + Vector((0, 0, 0)), 'Apt', height=15.0)
    mn, mx = A._bounds(ams)
    apt.location.y += 4.35 - mn.y            # building starts behind the shop room; the shop is a one-storey front
    for s in (-1, 1):
        r2, m2 = A.repo('Old_Apartment_Building.usdz', o + Vector((s * (mx.x - mn.x + 1.0), 0, 0)), f'Apt{s}', height=15.0)
        r2.location.y = apt.location.y + 2.0
    # street furniture (Poly Haven CC0)
    for i, x in enumerate((-9, 9)):
        A.ph('street_lamp_01', o + Vector((x, -9.6, 0.0)), f'Lamp{i}', height=3.9)
    A.ph('fire_hydrant', o + Vector((6.5, -9.4, 0.0)), 'Hydrant', drop=['aged'], height=0.8)
    A.ph('metal_trash_can', o + Vector((-6.5, -9.3, 0.0)), 'Trash', drop=['rust', 'lid'], height=0.9)
    A.ph('modular_street_seating', o + Vector((-2.0, -9.4, 0.0)), 'StreetSeat', keep=['seat', 'legs_single', 'back_support', 'arm_rest_01', 'crossbar'], drop=['seat_bench'], height=0.92, rot_z=math.radians(180))
    # distant city: Manhattan (CC BY), far behind the street
    global CITY
    city, cms = A.repo('Manhattan.usdz', o + Vector((0, 420, -1.0)), 'City', length=900.0)
    cm = A.tex_mat('painted_plaster_wall', 0.05, tint=(0.62, 0.66, 0.72))
    for m in cms:
        m.data.materials.clear(); m.data.materials.append(cm)
    CITY = cms


# ---------------------------------------------------------------- props
def calendar(at, rot_z=0.0, month='JAN'):
    paper = M('cal_paper', (0.99, 0.99, 0.97), 0.6)
    red = M('cal_red', (0.82, 0.08, 0.08), 0.5)
    ink = M('cal_ink', (0.1, 0.1, 0.1), 0.6)
    root = bpy.data.objects.new('Calendar', None); link(root); root.location = at; root.rotation_euler = (0, 0, rot_z)
    box('Cal_back', (0, 0, 0), (0.9, 0.03, 1.1), paper, root)
    box('Cal_head', (0, -0.02, 0.42), (0.9, 0.02, 0.26), red, root)
    t = text('Cal_month', month, (0, -0.04, 0.42), 0.18, M('white_text', (1, 1, 1), 0.4), extrude=0.005); t.parent = root
    for r in range(4):
        for c in range(7):
            n = r * 7 + c + 1
            tt = text(f'Cal_d{n}', str(n), (-0.36 + c * 0.12, -0.03, 0.18 - r * 0.17), 0.06, ink, extrude=0.002); tt.parent = root
    return root


def price_tag_big(at):
    gold = M('gold', (1.0, 0.62, 0.12), 0.28, 1.0)
    dark = M('tag_dark', (0.08, 0.06, 0.03), 0.4)
    root = bpy.data.objects.new('BigPriceTag', None); link(root); root.location = at
    bpy.ops.mesh.primitive_cube_add(size=1); tg = bpy.context.object; tg.name = 'BigTag'
    tg.scale = (7.5, 0.3, 3.0); bpy.ops.object.transform_apply(scale=True)
    bm = bmesh.new(); bm.from_mesh(tg.data)
    for v in bm.verts:  # pointed left end like a tag
        if v.co.x < 0:
            v.co.x -= 1.4 * (1 - abs(v.co.z) / 1.5)
    bm.to_mesh(tg.data); bm.free(); tg.data.materials.append(gold); tg.parent = root
    torus('BigTagHole', (-3.7, 0, 0), 0.25, 0.07, dark, (math.radians(90), 0, 0)).parent = root
    t = text('BigTagText', '$5,000,000', (0.6, -0.2, 0), 1.25, dark, extrude=0.05); t.parent = root
    return root


def deed(at):
    paper = M('deed_paper', (0.96, 0.92, 0.8), 0.7)
    ink = M('deed_ink', (0.12, 0.25, 0.12), 0.6)
    gold = M('gold', (1.0, 0.62, 0.12), 0.28, 1.0)
    root = bpy.data.objects.new('Deed', None); link(root); root.location = at
    box('Deed_paper', (0, 0, 0), (0.30, 0.004, 0.40), paper, root)
    t = text('Deed_title', 'DEED', (0, -0.004, 0.15), 0.05, ink, extrude=0.001); t.parent = root
    for r in range(4):
        tt = text(f'Deed_s{r}', '$ $ $ $ $', (0, -0.004, 0.07 - r * 0.06), 0.045, gold if r % 2 == 0 else ink, extrude=0.001); tt.parent = root
    torus('Deed_seal', (0.09, -0.004, -0.15), 0.03, 0.008, gold, (math.radians(90), 0, 0)).parent = root
    return root


def gold_bill(name, at, rot=(0, 0, 0)):
    gold = M('bill_gold', (1.0, 0.8, 0.35), 0.35, 0.6)
    ink = M('bill_ink', (0.45, 0.3, 0.05), 0.5)
    root = bpy.data.objects.new(name, None); link(root); root.location = at; root.rotation_euler = rot
    box(f'{name}_b', (0, 0, 0), (0.156, 0.066, 0.002), gold, root)
    t = text(f'{name}_t', '$', (0, 0, 0.0015), 0.045, ink, rot=(0, 0, 0), extrude=0.0005); t.parent = root
    return root


def cash_stack(name, at, n=12):
    green = M('cash_green', (0.55, 0.75, 0.45), 0.5)
    band = M('cash_band', (0.95, 0.8, 0.3), 0.4)
    root = bpy.data.objects.new(name, None); link(root); root.location = at
    box(f'{name}_s', (0, 0, n * 0.0015), (0.156, 0.066, n * 0.003), green, root)
    box(f'{name}_band', (0, 0, n * 0.0015), (0.03, 0.068, n * 0.003 + 0.002), band, root)
    return root


def balance_scale(at):
    gold = M('gold', (1.0, 0.62, 0.12), 0.28, 1.0)
    root = bpy.data.objects.new('Scale', None); link(root); root.location = at
    cyl('Scale_base', (0, 0, 0.15), 1.6, 0.3, gold, 32).parent = root
    cyl('Scale_post', (0, 0, 4.0), 0.25, 7.6, gold, 24).parent = root
    beam = bpy.data.objects.new('Scale_beam', None); link(beam); beam.parent = root; beam.location = (0, 0, 7.8)
    box('Scale_bar', (0, 0, 0), (12, 0.35, 0.35), gold, beam)
    sphere('Scale_knob', (0, 0, 0.3), 0.45, gold).parent = beam
    pans = []
    for s in (-1, 1):
        hang = bpy.data.objects.new(f'Scale_hang{s}', None); link(hang); hang.parent = beam; hang.location = (s * 5.8, 0, 0)
        for k in range(3):
            a = k / 3 * 2 * math.pi
            c = cyl(f'Scale_ch{s}{k}', (1.4 * math.cos(a) / 2, 1.4 * math.sin(a) / 2, -1.6), 0.03, 3.3, gold, 6)
            c.rotation_euler = (math.sin(a) * 0.4, -math.cos(a) * 0.4, 0); c.parent = hang
        p = cyl(f'Scale_pan{s}', (0, 0, -3.25), 1.6, 0.15, gold, 32); p.parent = hang
        pans.append(hang)
    return root, beam, pans


# ---------------------------------------------------------------- characters
def parent_to_bone(obj, arm, bone):
    mw = obj.matrix_world.copy()
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = bone
    bpy.context.view_layer.update()
    obj.matrix_world = mw


def bone_name(arm, key):
    for b in arm.data.bones:
        if b.name.replace('mixamorig:', '').split('_')[0] == key:
            return b.name
    raise KeyError(key)


def bone_head(arm, key):
    b = arm.pose.bones[bone_name(arm, key)]
    return arm.matrix_world @ b.head, arm.matrix_world @ b.tail


def load_character(folder, height, at=(0, 0, 0), name=None):
    root, arm, meshes = su.import_character(os.path.join(folder, 'scene.gltf'), height, at, name)
    return root, arm, meshes


def dress_rich(arm, meshes):
    gold = M('gold', (1.0, 0.62, 0.12), 0.28, 1.0)
    lens = M('sunglass_lens', (0.02, 0.02, 0.03), 0.05, 0.5)
    for m in meshes:  # face glasses off: the sunglasses sit pushed up on his head instead
        if any(s.material and 'Glasses' in s.material.name for s in m.material_slots):
            m.hide_render = True; m.hide_viewport = True; m['keep_hidden'] = 1
    bpy.context.view_layer.update()
    # watch on the left wrist
    h, t = bone_head(arm, 'LeftHand'); fa, _ = bone_head(arm, 'LeftForeArm')
    d = (h - fa).normalized(); c = h - d * 0.03
    w = torus('GoldWatch', c, 0.032, 0.008, gold); w.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    face = cyl('GoldWatchFace', c, 0.016, 0.012, gold, 16)
    face.rotation_euler = d.to_track_quat('X', 'Z').to_euler()
    parent_to_bone(w, arm, bone_name(arm, 'LeftForeArm')); parent_to_bone(face, arm, bone_name(arm, 'LeftForeArm'))
    # sunglasses pushed up on top of the head
    hh, ht = bone_head(arm, 'Head')
    top = hh + (ht - hh) * 0.85
    sg = []
    for s in (-1, 1):
        l = sphere(f'SunLens{s}', top + Vector((s * 0.035, -0.07, 0.04)), 0.028, lens, (1.25, 0.35, 0.8)); sg.append(l)
    br = box('SunBridge', top + Vector((0, -0.075, 0.045)), (0.03, 0.006, 0.006), gold); sg.append(br)
    for o in sg:
        parent_to_bone(o, arm, bone_name(arm, 'Head'))
    return sg


def _panel(name, center, w, h, mat, nx=10, ny=10):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=nx, y_subdivisions=ny, size=1, location=center, rotation=(math.radians(90), 0, 0))
    o = bpy.context.object; o.name = name; o.scale = (w, h, 1); bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    return o


def _wrap(o, target, offset=0.008):
    sw = o.modifiers.new('wrap', 'SHRINKWRAP'); sw.target = target
    sw.wrap_method = 'PROJECT'; sw.use_project_y = True; sw.use_negative_direction = True; sw.use_positive_direction = True
    sw.offset = offset
    so = o.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.004; so.offset = 1
    bpy.context.view_layer.objects.active = o; bpy.ops.object.shade_smooth()


def _mesh_with(meshes, matkey):
    for m in meshes:
        if any(s.material and matkey in s.material.name for s in m.material_slots):
            return m
    return meshes[0]


def _front_y(meshes, x0, x1, z0, z1):
    import numpy as np
    dg = bpy.context.evaluated_depsgraph_get(); best = None
    for o in meshes:
        if o.hide_render: continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); p = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]; e.to_mesh_clear()
        sel = p[(p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 2] > z0) & (p[:, 2] < z1)]
        if len(sel):
            v = sel[:, 1].min(); best = v if best is None else min(best, v)
    return best


def _curved_panel(name, cx, y, z0, z1, w, mat, bulge=0.05, flare=0.0):
    """vertical panel facing -Y, curved around the body (edges pulled back)"""
    bm = bmesh.new(); nx, nz = 8, 6; vs = []
    for j in range(nz + 1):
        row = []; t = j / nz; z = z0 + (z1 - z0) * t
        ww = w * (1 + flare * (1 - t))
        for i in range(nx + 1):
            u = i / nx * 2 - 1
            row.append(bm.verts.new((cx + u * ww / 2, y + bulge * u * u, z)))
        vs.append(row)
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o); me.materials.append(mat)
    so = o.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.005
    return o


def dress_clerk(arm, meshes):
    green = M('apron_green', (0.1, 0.42, 0.18), 0.75)
    white = M('tag_white', (0.98, 0.98, 0.98), 0.4)
    sp, _ = bone_head(arm, 'Spine2'); hp, _ = bone_head(arm, 'Hips'); x0 = hp.x
    yb = _front_y(meshes, x0 - 0.12, x0 + 0.12, sp.z - 0.17, sp.z + 0.13)
    bib = _curved_panel('ApronBib', x0, yb - 0.012, sp.z - 0.17, sp.z + 0.12, 0.26, green, 0.06)
    parent_to_bone(bib, arm, bone_name(arm, 'Spine2'))
    ys = _front_y(meshes, x0 - 0.2, x0 + 0.2, hp.z - 0.45, hp.z + 0.05)
    skirt = _curved_panel('ApronSkirt', x0, ys - 0.02, hp.z - 0.45, hp.z + 0.05, 0.40, green, 0.09, 0.08)
    parent_to_bone(skirt, arm, bone_name(arm, 'Hips'))
    tag = box('NameTag', (x0 + 0.075, yb - 0.02, sp.z + 0.05), (0.075, 0.004, 0.032), white)
    parent_to_bone(tag, arm, bone_name(arm, 'Spine2'))
    return [bib, skirt, tag]


def dress_agent(arm, meshes):
    import liq_assets as A
    h, t = bone_head(arm, 'LeftHand')
    c = h + (t - h) * 1.3
    cb, cms = A.ph('clipboard', c + Vector((0, -0.05, -0.17)), 'Clipboard', length=0.33)
    cb.rotation_euler = (math.radians(90), 0, 0)
    bpy.context.view_layer.update()
    parent_to_bone(cb, arm, bone_name(arm, 'LeftHand'))
    return cb


def dress_customer(arm, meshes):
    red = M('hood_red', (0.5, 0.1, 0.12), 0.85)
    sp, _ = bone_head(arm, 'Neck')
    hood = sphere('Hood', sp + Vector((0, 0.07, -0.02)), 0.1, red, (1.3, 0.8, 0.55))
    parent_to_bone(hood, arm, bone_name(arm, 'Spine2'))


# ---------------------------------------------------------------- pigeon
def load_pigeon(folder, length=0.32, at=(0, 0, 0), heading_deg=0.0):
    """Import the OBJ, scale to `length` (beak to tail), stand on z=at.z, add a
    small rig (body / neck / head / tail) weighted by position."""
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=os.path.join(folder, 'pigeon3.obj'))
    obj = [o for o in bpy.data.objects if o not in before][0]; obj.name = 'Pigeon'
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    import numpy as np
    co = np.array([v.co[:] for v in obj.data.vertices])
    mn, mx = co.min(0), co.max(0); size = mx - mn
    horiz = 0 if size[0] > size[1] else 1
    s = length / size[horiz]
    co = (co - [(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]]) * s
    # find which end is the head: highest vertices
    top = co[co[:, 2] > np.percentile(co[:, 2], 97)].mean(0)
    sign = 1 if top[horiz] > 0 else -1
    # rotate so the head points to -Y (Blender front) when heading 0
    ang = math.atan2(top[1], top[0]) if False else None
    for v, c in zip(obj.data.vertices, co):
        v.co = c
    # align: head direction along horiz axis * sign -> -Y
    head_dir = Vector((sign, 0, 0)) if horiz == 0 else Vector((0, sign, 0))
    rot = head_dir.to_track_quat('-Y', 'Z')
    obj.data.transform(rot.to_matrix().to_4x4().inverted())
    obj.data.update()
    co = np.array([v.co[:] for v in obj.data.vertices])
    H = co[:, 2].max()
    head_c = co[co[:, 2] > H * 0.80].mean(0)
    # rig
    ad = bpy.data.armatures.new('PigeonRig'); rig = bpy.data.objects.new('PigeonRig', ad); link(rig)
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    eb = ad.edit_bones
    body = eb.new('body'); body.head = (0, 0.02, H * 0.25); body.tail = (0, -0.02, H * 0.55)
    neck = eb.new('neck'); neck.head = (0, head_c[1] + 0.03, H * 0.58); neck.tail = (0, head_c[1] + 0.005, H * 0.78); neck.parent = body
    head = eb.new('head'); head.head = neck.tail; head.tail = (0, head_c[1] - 0.04, H * 0.86); head.parent = neck
    tail = eb.new('tail'); tail.head = (0, 0.06, H * 0.35); tail.tail = (0, 0.16, H * 0.25); tail.parent = body
    bpy.ops.object.mode_set(mode='OBJECT')
    # weights by position
    def sm(x, a, b):
        t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
    vg = {n: obj.vertex_groups.new(name=n) for n in ('body', 'neck', 'head', 'tail')}
    for v in obj.data.vertices:
        z, y = v.co.z, v.co.y
        wh = sm(z, H * 0.70, H * 0.80) * sm(-y, -head_c[1] - 0.06, -head_c[1] - 0.02)
        wn = sm(z, H * 0.52, H * 0.66) * (1 - wh) * sm(-y, -0.02, 0.03)
        wt = sm(y, 0.05, 0.10) * (1 - sm(z, H * 0.45, H * 0.6))
        wb = max(0.0, 1 - wh - wn - wt)
        for n, w in (('head', wh), ('neck', wn), ('tail', wt), ('body', wb)):
            if w > 0.001:
                vg[n].add([v.index], w, 'REPLACE')
    md = obj.modifiers.new('rig', 'ARMATURE'); md.object = rig
    obj.parent = rig
    rig.location = at; rig.rotation_euler = (0, 0, math.radians(heading_deg))
    rig.show_in_front = True; rig.hide_render = True
    for pb in rig.pose.bones:
        pb.rotation_mode = 'XYZ'
    bpy.ops.object.shade_smooth() if False else None
    return rig, obj, H
