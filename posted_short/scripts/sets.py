"""posted_short sets. Every set lives at its own world offset so all can share one file if needed."""
from lib import *
import props as P

GEN = WORK + "/gen"

def plane(name, loc, size, rot=(0, 0, 0), mat=None, uv_scale=1.0):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(scale=True)
    for l in o.data.uv_layers[0].data:
        l.uv = (l.uv[0] * size[0] * uv_scale, l.uv[1] * size[1] * uv_scale)
    if mat: o.data.materials.append(mat)
    return o

def wall_box(name, c, size, mat, uv_scale=0.5):
    """thin wall slab with world-scaled UVs (cube projection)"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(scale=True)
    me = o.data; uv = me.uv_layers[0].data
    for p in me.polygons:
        n = p.normal; ax = np.argmax(np.abs(n))
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co + Vector(c)
            a, b = [(v.y, v.z), (v.x, v.z), (v.x, v.y)][ax]
            uv[li].uv = (a * uv_scale, b * uv_scale)
    o.data.materials.append(mat)
    return o

def shelf_levels(objs, zmin=0.1):
    zs = []
    for o in objs:
        if o.type != 'MESH': continue
        mw = o.matrix_world
        for p in o.data.polygons:
            n = (mw.to_3x3() @ p.normal).normalized()
            if n.z > 0.95: zs.append(round((mw @ p.center).z, 2))
    u, c = np.unique(zs, return_counts=True)
    lv = sorted([z for z, k in zip(u, c) if k >= 2 and z > zmin])
    out = []
    for z in lv:                       # board top/bottom pairs -> keep the top surface
        if out and z - out[-1] < 0.05: out[-1] = z
        else: out.append(z)
    return out

def stock_shelf(x0, y0, rot_z, width, depth, levels, seed=0, face=-1, skip=()):
    """fill shelf levels with snack bags and cans (linked copies, real sizes)"""
    rng = np.random.default_rng(seed)
    protos = {}
    for k in range(5):
        protos[('s', k)] = P.snack_bag(f'proto_snack{k}', k)
    for k in range(4):
        protos[('c', k)] = P.can(f'proto_can{k}', k)
    for pr in protos.values(): pr.hide_render = True; pr.hide_viewport = True; pr.location = (0, 0, -50)
    R = Matrix.Rotation(math.radians(rot_z), 4, 'Z')
    out = []
    for li, z in enumerate(levels):
        kind = 'c' if (li + seed) % 2 else 's'
        k = int(rng.integers(0, 5 if kind == 's' else 4))
        x = -width / 2 + 0.06
        step = 0.175 if kind == 's' else 0.066
        while x < width / 2 - 0.06:
            for row in range(2 if kind == 's' else 3):
                pr = protos[(kind, k)]
                o = pr.copy(); bpy.context.scene.collection.objects.link(o); o.hide_render = False; o.hide_viewport = False
                yy = face * (depth / 2 - 0.06 - row * (0.08 if kind == 's' else 0.07))
                lean = math.radians(rng.uniform(-4, 4)) if kind == 's' else 0
                o.matrix_world = Matrix.Translation((x0, y0, 0)) @ R @ Matrix.Translation((x, yy, z + 0.001)) @ Matrix.Rotation(lean, 4, 'Y') @ Matrix.Rotation(math.radians(rng.uniform(-6, 6)), 4, 'Z')
                wp = o.matrix_world.translation
                if any(abs(z - sz) < 0.05 and sx0 <= wp.x <= sx1 and sy0 <= wp.y <= sy1 for sz, sx0, sx1, sy0, sy1 in skip):
                    bpy.data.objects.remove(o); continue
                out.append(o)
            x += step
            if rng.random() < 0.12: k = int(rng.integers(0, 5 if kind == 's' else 4))
    return merge(out, f'stock_{seed}')

def merge(objs, name):
    """apply modifiers and join many small props into one mesh (much faster to render)"""
    if not objs: return None
    dg = bpy.context.evaluated_depsgraph_get()
    import bmesh
    bm = bmesh.new(); mats = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        idx = []
        for m in me.materials:
            if m not in mats: mats.append(m)
            idx.append(mats.index(m))
        for p in me.polygons: p.material_index = idx[p.material_index] if idx else 0
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for o in objs: bpy.data.objects.remove(o)
    return ob

# ====================================================================== STORE + OFFICE (Building + Interior Effect)
def building(at=(0, 0, 0)):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=A + "buildings/building_interior_effect/source/maya2sketchfab.fbx")
    new = [o for o in bpy.data.objects if o not in before]
    e = bpy.data.objects.new('building', None); bpy.context.scene.collection.objects.link(e)
    for o in new:
        if o.parent is None: o.parent = e
    e.scale = (40, 40, 40); e.location = (at[0], at[1] - 5.6, at[2] + 6.05)
    bpy.context.view_layer.update()
    hide = ['pCube10', 'pCube11', 'pCube12', 'pCube13', 'pCube8', 'pCube9', 'pPlane4',
            'pCube1', 'pCube2', 'pCube4', 'pCube5', 'pCube6', 'pCube7', 'pCube14', 'pCube15']
    for o in new:
        if any(o.name == h or o.name.startswith(h + '.') for h in hide):
            o.hide_render = True; o.hide_viewport = True
    return e, new

def store(at=(0, 0, 0), skip=(), shift_left=0.0):
    """ground floor shop. Floor z=0, ceiling 3.82. Inside x -5.4..5.4, y -5.35..5.35 (front wall at y=-5.6)."""
    ox, oy, oz = at
    e, new = building(at)
    tiles = tex_mat('store_floor', 'large_grey_tiles', 0.5)
    plaster = tex_mat('store_wall', 'white_plaster_02', 0.5, tint=(0.93, 0.95, 0.9))
    ceil = pbr('ceiling', (0.85, 0.85, 0.83), 0.9)
    plane('store_floor', (ox, oy, oz + 0.003), (10.8, 10.8), mat=tiles, uv_scale=0.5)
    plane('store_ceiling', (ox, oy, oz + 3.8), (10.8, 10.8), rot=(math.pi, 0, 0), mat=ceil)
    wall_box('wall_back', (ox, oy + 5.3, oz + 1.9), (10.8, 0.1, 3.8), plaster)
    wall_box('wall_left', (ox - 5.3, oy, oz + 1.9), (0.1, 10.8, 3.8), plaster)
    wall_box('wall_right', (ox + 5.3, oy, oz + 1.9), (0.1, 10.8, 3.8), plaster)
    wall_box('wall_front', (ox, oy - 5.3, oz + 1.9), (10.8, 0.1, 3.8), plaster)
    # shelves: aisles along Y; the idiot robs the -X face of shelf 1 (x=-1.0, y=-0.15)
    shelves = []
    for i, (sx, sy, rz) in enumerate([(-1.0, 1.0, 90), (-1.0, -0.15, 90), (-2.6, 1.0, 90), (-2.6, -0.15, 90),
                                       (-4.9, 1.5, 90), (-4.9, 0.35, 90), (-4.9, -0.8, 90), (0.0, 4.95, 0), (-1.15, 4.95, 0),
                                       (-2.3, -5.0, 0), (-1.15, -5.0, 0), (0.6, 1.0, 90), (0.6, -0.15, 90)]):
        if abs(sx + 2.6) < 0.01: sx -= shift_left          # widen the robbery aisle
        se, sn = ph('steel_frame_shelves_01', scale=0.1, loc=(ox + sx, oy + sy, oz), rot_z=rz)
        bpy.context.view_layer.update()
        lv = shelf_levels(sn, 0.05)
        shelves.append((se, sn, lv))
        stock_shelf(ox + sx, oy + sy, rz, 1.0, 0.46, lv[:4], seed=i, face=-1, skip=skip)
        if i in (0, 1, 2, 3, 11, 12): stock_shelf(ox + sx, oy + sy, rz, 1.0, 0.46, lv[:4], seed=i + 20, face=1, skip=skip)
    # counter at the end of the aisle; the clerk stands behind it (-Y side) facing +Y
    lam = tex_mat('counter_top', 'laminate_floor_02', 1.0)
    side = pbr('counter_side', (0.55, 0.12, 0.08), 0.5)
    cx, cy = ox - 1.75, oy - 3.7
    c1 = P.rounded_box('counter', (2.2, 0.6, 0.98), 0.012, side); c1.location = (cx, cy, oz + 0.49)
    top = P.rounded_box('counter_top', (2.3, 0.72, 0.04), 0.008, lam); top.location = (cx, cy, oz + 1.0)
    reg, _ = ph('CashRegister_01', scale=1.0, loc=(cx + 0.6, cy - 0.05, oz + 1.02), rot_z=180)
    # ceiling lights
    for lx in (-3.5, -1.8, 0.0):
        for ly in (-3.0, 0.0, 2.8):
            ph('mounted_fluorescent_lights', loc=(ox + lx, oy + ly, oz + 3.79), rot_z=90)
            area(f'store_l{lx}{ly}', (ox + lx, oy + ly, oz + 3.7), (ox + lx, oy + ly, 0), 220, 0.9, (1, 0.98, 0.94))
    return dict(counter=(cx, cy, oz + 1.02), shelf=shelves[1], clerk_spot=(cx, cy - 0.62), shelves=shelves)

def office(at=(0, 0, 0)):
    """police office on the building's 2nd floor: floor z=4.26"""
    ox, oy, oz = at
    fz = oz + 4.26
    carpet = tex_mat('office_floor', 'dirty_carpet', 0.6, tint=(0.55, 0.6, 0.7))
    wallm = tex_mat('office_wall', 'beige_wall_001', 0.5, tint=(0.85, 0.88, 0.9))
    plane('office_floor', (ox, oy, fz + 0.003), (10.8, 10.8), mat=carpet, uv_scale=0.6)
    plane('office_ceiling', (ox, oy, fz + 2.75), (10.8, 10.8), rot=(math.pi, 0, 0), mat=pbr('oceil', (0.9, 0.9, 0.88), 0.9))
    wall_box('owall_back', (ox, oy + 2.0, fz + 1.4), (10.8, 0.1, 2.8), wallm)
    wall_box('owall_left', (ox - 2.6, oy, fz + 1.4), (0.1, 6.0, 2.8), wallm)
    desk, dn = ph('metal_office_desk', loc=(ox, oy + 0.9, fz), rot_z=0)
    pc, scr = P.computer('pc', GEN + '/screen_feed.png')
    pc.location = (ox, oy + 1.1, fz + 0.79); pc.rotation_euler[2] = math.pi
    pc.rotation_euler[2] = 0
    chair, cn = ph('SchoolChair_01', loc=(ox, oy + 0.15, fz), rot_z=180)
    cab, _ = ph('drawer_cabinet', loc=(ox - 1.9, oy + 1.65, fz), rot_z=180)
    pf, _ = ph('hanging_picture_frame_01', loc=(ox + 1.3, oy + 1.93, fz + 1.75), rot_z=180)
    for lx in (-1.2, 1.2):
        ph('mounted_fluorescent_lights', loc=(ox + lx, oy + 0.5, fz + 2.74), rot_z=0)
        area(f'office_l{lx}', (ox + lx, oy + 0.5, fz + 2.65), (ox + lx, oy + 0.5, fz), 140, 0.9, (1, 0.98, 0.95))
    return dict(desk=desk, pc=pc, screen=scr, chair=chair, floor=fz, seat=(ox, oy + 0.15))

# ====================================================================== HOUSE + STREET
HOUSE_SCALE = 0.0315
def house(at=(0, 0, 0), open_door=True):
    """front door faces +Y. returns door object (hinged) and door positions"""
    hp = WORK + "/house/scene.usdc"
    e, new = import_usd(hp, HOUSE_SCALE, loc=at)
    fix_house_materials(new)
    door = None
    if open_door:
        o1 = [o for o in new if o.type == 'MESH' and o.name.startswith('Object_1')][0]
        me = o1.data; uv = me.uv_layers[0].data
        bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o1; o1.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
        for p in me.polygons:
            us = [uv[l].uv for l in p.loop_indices]
            c = o1.matrix_world @ p.center - Vector(at)
            p.select = (all(u.x > 0.84 and u.y > 0.64 for u in us) and c.y > 3.0 * HOUSE_SCALE / 0.027 * 0.9) or \
                       (-1.03 < c.x < -0.85 and 3.835 < c.y < 3.93 and 1.3 < c.z < 1.57)     # door handle
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
        door = [o for o in bpy.context.selected_objects if o != o1][0]; door.name = 'front_door'
        bpy.ops.object.select_all(action='DESELECT'); door.select_set(True); bpy.context.view_layer.objects.active = door
        if door.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
        bpy.context.view_layer.update()
        mwd = door.matrix_world.copy()
        door.parent = None; door.data.transform(mwd); door.matrix_world = Matrix.Identity(4)
        bpy.context.view_layer.update()
        mn, mx = bounds([door])
        # give the door leaf thickness (inward), then pivot at the hinge (min x edge)
        sol = door.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.04; sol.offset = -1
        hinge = bpy.data.objects.new('door_hinge', None); bpy.context.scene.collection.objects.link(hinge)
        hinge.location = (mx[0], mn[1], mn[2]); bpy.context.view_layer.update()   # hinges on the side away from the handle
        door.parent = hinge; door.matrix_parent_inverse = hinge.matrix_world.inverted()
        door['hinge'] = hinge.name
        return e, new, door, hinge, (mn, mx)
    return e, new, None, None, None

def street(at=(0, 0, 0), length=80):
    """road along X in front of the house (house front at +Y). Road center y = at.y."""
    ox, oy, oz = at
    asphalt = tex_mat('asphalt', 'asphalt_02', 0.25)
    walk = tex_mat('sidewalk', 'concrete_pavement', 0.5)
    grass = tex_mat('grass', 'grass_ground', 0.3)
    plane('road', (ox, oy, oz), (length, 8.0), mat=asphalt, uv_scale=0.25)
    for s in (-1, 1):
        wall_box(f'curb{s}', (ox, oy + s * 4.1, oz + 0.07), (length, 0.25, 0.15), pbr('curb', (0.6, 0.6, 0.58), 0.8))
        wall_box(f'walk{s}', (ox, oy + s * 5.2, oz + 0.07), (length, 2.0, 0.14), walk)
        plane(f'lawn{s}', (ox, oy + s * 21.2, oz + 0.13), (length, 30), mat=grass, uv_scale=0.3)
    # road markings: dashed center line (paint, no text)
    paint = pbr('paint', (0.85, 0.75, 0.2), 0.6)
    for k in range(int(length / 6)):
        plane(f'dash{k}', (ox - length / 2 + 3 + k * 6, oy, oz + 0.004), (2.5, 0.12), mat=paint)
    for k, lx in enumerate(range(-30, 31, 20)):
        ph('street_lamp_01', loc=(ox + lx, oy + 4.6, oz + 0.14), rot_z=180)
    return dict(road_y=oy, walk_y=oy + 5.2)

def police_car(loc=(0, 0, 0), rot_z=0):
    e, new = import_usd(WORK + "/car/scene.usdc", 0.0081, loc=loc, rot_z=rot_z)
    # USD units: car length ~6.7 m at 0.01 -> 5.4 m real (Crown Victoria)
    mn, mx = bounds(new)
    e.location.z += loc[2] - mn[2]
    for o in new:
        if o.type == 'MESH':
            for m in o.data.materials:
                if m and m.name.startswith('glass'):
                    b = m.node_tree.nodes.get('Principled BSDF')
                    if b: b.inputs['Alpha'].default_value = 0.35; b.inputs['Base Color'].default_value = (0.05, 0.06, 0.07, 1)
    return e, new

# ====================================================================== LIVING ROOM
def living_room(at=(0, 0, 0), rot_z=0):
    e, new = import_usd(A + "buildings/living_room/Living_Room.usdz", 0.01, loc=at, rot_z=rot_z)
    art = {'lambert28SG': 'art0', 'lambert29SG': 'art1', 'lambert30SG': 'art2', 'lambert31SG': 'art3', 'lambert18SG': 'art4', 'lambert12SG': 'tv_off'}
    for o in new:
        if o.type != 'MESH': continue
        for m in o.data.materials:
            if m and m.name in art:
                for n in m.node_tree.nodes:
                    if n.type == 'TEX_IMAGE':
                        ext = '.jpg'
                        n.image = bpy.data.images.load(f"{GEN}/{art[m.name]}{ext}", check_existing=True)
    return e, new
