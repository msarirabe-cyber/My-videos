"""selfie_thieves_short - the four sets"""
import bpy, math
from mathutils import Vector
import lib


def night_world(strength=0.12):
    lib.world_hdri(lib.TEX + 'moonless_golf_1k.hdr', strength, tint=(0.55, 0.7, 1.0))
    lib.sun('Moon', (52, 0, 35), 0.18, (0.55, 0.68, 1.0), 1.0)


def build_street():
    """night street. Road along X (y<0), curb at y=0, sidewalk y 0..1.8, lawn beyond,
    suburban house set back at y~14. Sedan parked at the curb, front toward +X,
    passenger (curb) side facing +Y. Street light on the sidewalk at x=-2.2."""
    c = lib.coll('street')
    road = lib.ground_plane('Road', -60, 60, -12, 0, 0, lib.pbr_mat('asphalt', 'asphalt_02', 0.25, (0.55, 0.55, 0.55)), c)
    curb = lib.box_obj('Curb', (0, 0.08, 0.075), (120, 0.16, 0.15), lib.pbr_mat('curbm', 'concrete_pavement', 0.6, (0.6, 0.6, 0.6)), c, 0.01)
    walk = lib.ground_plane('Sidewalk', -60, 60, 0.16, 1.9, 0.15, lib.pbr_mat('walk', 'concrete_pavement', 0.45, (0.7, 0.7, 0.7)), c)
    lawn = lib.ground_plane('Lawn', -60, 60, 1.9, 40, 0.14, lib.pbr_mat('lawn', 'aerial_grass_rock', 0.18, (0.45, 0.55, 0.4)), c)
    house, hm = lib.load_asset(lib.A + 'buildings/suburban_house/Suburban_House.usdz', 'House', 0, 13.0, c=c)
    lib.move_group(house, (1.0, 15.0, 0.14), rot_z_deg=180)
    car, cm = lib.load_asset(lib.A + 'vehicles/police_cruiser_70s/Generic_70s_Police_Cruiser.usdz', 'Sedan', 0, 2.0, c=c)
    D = civilian_sedan(car, cm)
    lib.move_group(car, (0, -1.15, 0), rot_z_deg=-90)
    # inner trim along the rear-door window sill (hides the shell's raw inner edge)
    trim = lib.box_obj('SillTrim', (0.57, -0.26, 0.885), (0.84, 0.05, 0.11), lib.mat('trim', (0.16, 0.11, 0.07), 0.6), c, 0.01)
    trim.parent = car
    trim.matrix_parent_inverse = car.matrix_world.inverted()
    L = lib.street_light('SL', (-2.6, 1.2), 6.0, (0, -1), c, power=1400)
    night_world()
    S = {'car': car, 'car_meshes': cm, 'house': house, 'light': L, 'seat': (-0.22, -0.60, 0.535)}
    S.update(D)
    return S


# ------------------------------------------------------------------ civilian sedan
SEAMS = (-0.91, 0.14, 0.945)     # door gaps along the car (asset y, front = -y)
BELT = 0.93                      # top of the door skin (z)


def _bisect(o, y):
    import bmesh
    from mathutils import Vector
    mw = o.matrix_world
    mwi = mw.inverted()
    # plane normal +Y in group space -> object local
    bm = bmesh.new()
    bm.from_mesh(o.data)
    co = mwi @ Vector((0, y, 0))
    no = (mwi.to_3x3().transposed().inverted() @ Vector((0, 1, 0))).normalized()
    co = mwi @ (o.parent.matrix_world @ Vector((0, y, 0))) if False else co
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no)
    bm.to_mesh(o.data)
    bm.free()


def civilian_sedan(car, meshes, paint=(0.20, 0.27, 0.36)):
    """turn the police-livery sedan into a plain civilian car: plain paint (no badge),
    no light bar / sirens / spotlight, real panel gaps, and a separate front
    passenger door (car must still be un-rotated at the origin when called)"""
    import bmesh
    from mathutils import Vector
    body, chrome, chrome2, glass, interior, plastic, wheels = meshes
    bpy.context.view_layer.update()
    # 1. light bar etc: delete every detail face that sits above the body's roof skin
    from mathutils.bvhtree import BVHTree
    dgp = bpy.context.evaluated_depsgraph_get()
    btree = BVHTree.FromObject(body, dgp)
    bmi = body.matrix_world.inverted()
    for o in (chrome, glass, plastic, chrome2):
        mw = o.matrix_world
        bm = bmesh.new()
        bm.from_mesh(o.data)
        kill = []
        for f in bm.faces:
            w = mw @ f.calc_center_median()
            if w.z < 1.25:
                # A-pillar spotlight (driver side, by the windshield)
                if o in (chrome, plastic) and w.x > 0.75 and -1.2 < w.y < -0.55 and w.z > 1.05:
                    kill.append(f)
                continue
            hit = btree.ray_cast(bmi @ (w + Vector((0, 0, -0.005))), bmi.to_3x3() @ Vector((0, 0, -1)))
            if hit[0] is not None:
                hz = (body.matrix_world @ hit[0]).z
                if w.z - hz > 0.025 and abs(w.x) < 0.80:
                    kill.append(f)
        bmesh.ops.delete(bm, geom=list(set(kill)), context='FACES')
        bm.to_mesh(o.data)
        bm.free()
    # 1b. trim parts of the interior/details that sit in the front passenger door opening
    for o in (chrome, plastic, interior, chrome2, glass):
        mw = o.matrix_world
        bm = bmesh.new()
        bm.from_mesh(o.data)
        kill = [f for f in bm.faces if (lambda w: w.x < -0.62 and SEAMS[0] + 0.02 < w.y < SEAMS[1] - 0.02 and (0.70 < w.z < 1.12 if o is not glass else w.z < BELT))(mw @ f.calc_center_median())]
        bmesh.ops.delete(bm, geom=kill, context='FACES')
        bm.to_mesh(o.data)
        bm.free()
    # 2. plain paint on the body
    pm = lib.mat('sedan_paint', paint, 0.32, 0.55)
    b = lib.bsdf_of(pm)
    b.inputs['Coat Weight'].default_value = 0.6
    b.inputs['Coat Roughness'].default_value = 0.08
    gap = lib.mat('sedan_gap', (0.005, 0.005, 0.005), 0.8)
    body.data.materials.clear()
    body.data.materials.append(pm)
    body.data.materials.append(gap)
    # 3. panel gaps: thin dark bands at the seams on both sides
    mwb = body.matrix_world
    mwi = mwb.inverted()
    for y in SEAMS:
        for d in (-0.003, 0.003):
            bm = bmesh.new()
            bm.from_mesh(body.data)
            co = mwi @ Vector((0, y + d, 0))
            no = (mwb.to_3x3().transposed() @ Vector((0, 1, 0))).normalized()
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no)
            bm.to_mesh(body.data)
            bm.free()
    # straight top edge of the door: horizontal cut at the belt line
    bm = bmesh.new()
    bm.from_mesh(body.data)
    co = mwi @ Vector((0, 0, BELT + 0.02))
    no = (mwb.to_3x3().transposed() @ Vector((0, 0, 1))).normalized()
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no)
    bm.to_mesh(body.data)
    bm.free()
    for p in body.data.polygons:
        w = mwb @ p.center
        if abs(w.x) > 0.80 and w.z < BELT and any(abs(w.y - s) < 0.003 for s in SEAMS):
            p.material_index = 1
    # 4. the front passenger door = side faces (x<0) between seams 0 and 1, below the belt
    bm = bmesh.new()
    bm.from_mesh(body.data)
    door_f = []
    for f in bm.faces:
        w = mwb @ f.calc_center_median()
        if w.x < -0.66 and SEAMS[0] + 0.003 < w.y < SEAMS[1] - 0.003 and w.z < BELT + 0.02 and w.z > 0.22:
            door_f.append(f)
    dme = bpy.data.meshes.new('Door')
    dbm = bmesh.new()
    vmap = {}
    for f in door_f:
        vs = []
        for v in f.verts:
            if v.index not in vmap:
                vmap[v.index] = dbm.verts.new(v.co)
            vs.append(vmap[v.index])
        try:
            dbm.faces.new(vs)
        except ValueError:
            pass
    dbm.to_mesh(dme)
    dbm.free()
    bmesh.ops.delete(bm, geom=door_f, context='FACES')
    bm.to_mesh(body.data)
    bm.free()
    door = bpy.data.objects.new('Door', dme)
    for c in body.users_collection:
        c.objects.link(door)
    door.matrix_world = mwb.copy()
    door.data.materials.clear()
    door.data.materials.append(pm)
    sol = door.modifiers.new('thick', 'SOLIDIFY')
    sol.thickness = 0.03 / door.matrix_world.to_scale()[0]
    sol.offset = 1.0
    sol.material_offset_rim = 0
    inner = lib.mat('door_inner', (0.35, 0.27, 0.18), 0.7)
    door.data.materials.append(inner)
    sol.material_offset = 1
    # door glass: glass faces in the same y-range on the -x side above the belt
    mwg = glass.matrix_world
    bm = bmesh.new()
    bm.from_mesh(glass.data)
    gf = [f for f in bm.faces if (lambda w: w.x < -0.55 and SEAMS[0] + 0.05 < w.y < SEAMS[1] - 0.01 and w.z > BELT + 0.0)(mwg @ f.calc_center_median())]
    gme = bpy.data.meshes.new('DoorGlass')
    gbm = bmesh.new()
    vmap = {}
    for f in gf:
        vs = []
        for v in f.verts:
            if v.index not in vmap:
                vmap[v.index] = gbm.verts.new(v.co)
            vs.append(vmap[v.index])
        try:
            gbm.faces.new(vs)
        except ValueError:
            pass
    gbm.to_mesh(gme)
    gbm.free()
    bmesh.ops.delete(bm, geom=gf, context='FACES')
    bm.to_mesh(glass.data)
    bm.free()
    dg = bpy.data.objects.new('DoorGlass', gme)
    for c in body.users_collection:
        c.objects.link(dg)
    dg.matrix_world = mwg.copy()
    for m in glass.data.materials:
        dg.data.materials.append(m)
    # hinge pivot at the front edge of the door, outer skin
    lo, hi = lib.bb_bounds([door])
    hinge = bpy.data.objects.new('DoorHinge', None)
    for c in body.users_collection:
        c.objects.link(hinge)
    hinge.location = (lo[0] + 0.02, SEAMS[0] + 0.01, 0.5)
    bpy.context.view_layer.update()
    for o in (door, dg):
        mw = o.matrix_world.copy()
        o.parent = hinge
        o.matrix_world = mw
    hinge.parent = car
    hinge.matrix_parent_inverse = car.matrix_world.inverted()
    # door handle (chrome pull bar) on the door skin near the rear top edge
    hb = lib.rounded_slab('DoorHandle', 0.026, 0.20, 0.022, 0.009)
    hb.data.materials.append(lib.mat('handle_chrome', (0.85, 0.85, 0.85), 0.12, 1.0))
    # find the door surface x at the handle spot
    hy, hz = SEAMS[1] - 0.17, BELT - 0.13
    dgp = bpy.context.evaluated_depsgraph_get()
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromObject(door, dgp)
    loc, nrm, _, _ = tree.ray_cast(door.matrix_world.inverted() @ Vector((-3, hy, hz)), door.matrix_world.inverted().to_3x3() @ Vector((1, 0, 0)))
    sx = (door.matrix_world @ loc).x if loc else lo[0]
    hb.location = (sx - 0.012, hy, hz)
    for c in list(hb.users_collection):
        c.objects.unlink(hb)
    for c in body.users_collection:
        c.objects.link(hb)
    bpy.context.view_layer.update()
    mw = hb.matrix_world.copy()
    hb.parent = hinge
    hb.matrix_world = mw
    return {'door': door, 'hinge': hinge, 'handle': hb, 'door_glass': dg}


# ------------------------------------------------------------------ interiors
def raycast_down(objs, x, y, z=2.2):
    from mathutils.bvhtree import BVHTree
    import bmesh
    best = None
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        bm = bmesh.new()
        bm.from_object(o, dg)
        bm.transform(o.matrix_world)
        t = BVHTree.FromBMesh(bm)
        h = t.ray_cast(Vector((x, y, z)), Vector((0, 0, -1)))
        if h[0] is not None and (best is None or h[0].z > best[0].z):
            best = (h[0], o.name)
        bm.free()
    return best


def indoor_world(strength=0.05):
    lib.world_hdri(lib.TEX + 'moonless_golf_1k.hdr', strength, tint=(0.5, 0.6, 0.9))


def build_apartment():
    """owner's home: modern apartment, L-shaped sectional around x -1.5..0.6, y 0.4..1.45
    (seats facing -Y). Warm evening lamps."""
    c = lib.coll('apartment')
    new = lib.import_any(lib.A + 'buildings/modern_apartment_interior/Modern_apartment_interior.usdz')
    ms = [o for o in new if o.type == 'MESH']
    g = lib.group(new, 'Apartment', c)
    g.scale = (0.01, 0.01, 0.01)
    bpy.context.view_layer.update()
    indoor_world()
    # warm interior lights: ceiling panels + a floor-lamp glow + cool window light
    lib.area('Ceil1', (-0.6, 0.3, 2.25), (-0.6, 0.6, 0), 700, (1.0, 0.80, 0.58), 1.6)
    lib.area('Ceil2', (1.8, -0.8, 2.25), (1.8, -0.8, 0), 450, (1.0, 0.80, 0.58), 1.4)
    lib.area('Lamp', (-1.6, 1.3, 1.5), (-0.6, 0.9, 0.9), 220, (1.0, 0.70, 0.42), 0.5)
    return {'g': g, 'meshes': ms}


def build_living_room():
    """teen's room: living room with the red 2-seat sofa (x ~1.6..3.3 after placement)"""
    c = lib.coll('living')
    new = lib.import_any(lib.A + 'buildings/living_room/Living_Room.usdz')
    ms = [o for o in new if o.type == 'MESH']
    g = lib.group(new, 'LivingRoom', c)
    g.scale = (0.01, 0.01, 0.01)
    bpy.context.view_layer.update()
    indoor_world()
    lib.area('Ceil1', (2.0, -1.8, 2.75), (2.0, -1.5, 0), 750, (1.0, 0.80, 0.58), 1.8)
    lib.area('Lamp', (0.6, -1.2, 1.4), (1.7, -0.9, 0.9), 200, (1.0, 0.70, 0.42), 0.4)
    return {'g': g, 'meshes': ms}


def build_arrest():
    """night street outside the thieves' shabby house; the modern police car parks at the curb"""
    c = lib.coll('arrest')
    lib.ground_plane('Road', -60, 60, -12, 0, 0, lib.pbr_mat('asphalt', 'asphalt_02', 0.25, (0.55, 0.55, 0.55)), c)
    lib.box_obj('Curb', (0, 0.08, 0.075), (120, 0.16, 0.15), lib.pbr_mat('curbm', 'concrete_pavement', 0.6, (0.6, 0.6, 0.6)), c, 0.01)
    lib.ground_plane('Sidewalk', -60, 60, 0.16, 1.9, 0.15, lib.pbr_mat('walk', 'concrete_pavement', 0.45, (0.7, 0.7, 0.7)), c)
    lib.ground_plane('Lawn', -60, 60, 1.9, 40, 0.14, lib.pbr_mat('lawn', 'aerial_grass_rock', 0.18, (0.40, 0.48, 0.34)), c)
    house, hm = lib.load_asset(lib.A + 'buildings/suburban_shabby_house/Suburban_shabby_house.usdz', 'ShabbyHouse', 0, 10.0, c=c)
    lib.move_group(house, (0.5, 9.5, 0.14), rot_z_deg=180)
    pc, pm = lib.load_asset(lib.A + 'vehicles/police_car_modern/Police_car.usdz', 'PoliceCar', 1, 5.25, c=c)
    lib.move_group(pc, None, rot_z_deg=90)
    # no text on screen: livery without the 'POLICE' lettering / numbers
    for o in pm:
        for mt in o.data.materials:
            if mt and mt.use_nodes:
                for nd in mt.node_tree.nodes:
                    if nd.type == 'TEX_IMAGE' and nd.image and nd.image.name.startswith('body_baseColor'):
                        nd.image = bpy.data.images.load(lib.TEX + 'police_body_clean.jpg', check_existing=True)
    L = lib.street_light('SL', (-4.5, 1.2), 6.0, (0, -1), c, power=1100)
    night_world(0.10)
    return {'house': house, 'pc': pc, 'pc_meshes': pm, 'light': L}
