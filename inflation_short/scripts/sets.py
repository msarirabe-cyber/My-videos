"""Sets: throne room, castle + courtyard square, apartment bedroom, suburban house."""
from props import *
from mathutils.bvhtree import BVHTree


def ray_down(objs, x, y, z0=200.0):
    dg = bpy.context.evaluated_depsgraph_get(); best = None
    for o in objs:
        if o.type != 'MESH': continue
        e = o.evaluated_get(dg); inv = o.matrix_world.inverted()
        ok, loc, nor, idx = e.ray_cast(inv @ Vector((x, y, z0)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
        if ok:
            w = o.matrix_world @ loc
            if best is None or w.z > best.z: best = w
    return best


def throne_room():
    g, objs = import_usdz(A + 'buildings/throne_room/Throne_room.usdz', 'ThroneRoom')
    # warm golden look: tint the pink plaster toward warm sandstone, carpet stays royal red
    for m in {s.material for o in objs if o.type == 'MESH' for s in o.material_slots if s.material}:
        b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
        if b and not b[0].inputs['Base Color'].links:
            c = b[0].inputs['Base Color'].default_value
            b[0].inputs['Base Color'].default_value = (c[0], c[1] * 0.92, c[2] * 0.8, 1)
    # the model ships with low-poly people (royal family, archers, guards): never shown
    figures = ['Object_%d' % i for i in range(2, 14)] + ['Object_19', 'Object_20']
    for o in objs:
        if o.type == 'MESH' and o.name.split('.')[0] in figures:
            o.hide_render = True; o.hide_viewport = True
    # their props would float without them: the king figure's sword and three goblets
    boxes = {'Object_14': [((-0.2, 11.78, 0.8), (0.9, 12.52, 1.95))],
             'Object_16': [((-0.76, 11.58, 2.25), (-0.5, 11.85, 2.58)), ((1.47, 11.82, 1.45), (1.72, 12.07, 1.77)),
                           ((-1.64, 11.87, 1.05), (-1.32, 12.12, 1.4))]}
    for o in objs:
        key = o.name.split('.')[0]
        if o.type != 'MESH' or key not in boxes: continue
        mw = o.matrix_world
        bm = bmesh.new(); bm.from_mesh(o.data)
        kill = []
        for f in bm.faces:
            ps = [mw @ v.co for v in f.verts]
            for (a, b) in boxes[key]:
                if all(a[i] <= p[i] <= b[i] for p in ps for i in range(3)):
                    kill.append(f); break
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free()
        print('removed', len(kill), 'faces from', o.name)
    return g, objs


THRONE = Vector((0.07, 13.12, 1.15))   # seat cushion top of the middle throne (dais top z=0.7)


def castle():
    # the scan comes in ~3x too small (courtyard ~7 m across); real Bellver's is ~3x that
    g, objs = import_usdz(A + 'buildings/bellver_castle/Bellver_castle.usdz', 'Castle', scale=0.03)
    # the scan is tilted (~11 deg): fit a plane to the courtyard floor and level it
    pts = []
    for r in (1.5, 3, 4.5, 6, 7.5):
        for a in range(0, 360, 20):
            h = ray_down(objs, -0.3 + r * math.cos(math.radians(a)), 8.1 + r * math.sin(math.radians(a)), 300)
            if h is not None and h.z < 62: pts.append(tuple(h))
    P = np.array(pts); A_ = np.c_[P[:, 0], P[:, 1], np.ones(len(P))]
    (ax, ay, az), *_ = np.linalg.lstsq(A_, P[:, 2], rcond=None)
    n = Vector((-ax, -ay, 1)).normalized()
    q = n.rotation_difference(Vector((0, 0, 1)))
    piv = Vector((-0.3, 8.1, ax * -0.3 + ay * 8.1 + az))
    M = Matrix.Translation(piv) @ q.to_matrix().to_4x4() @ Matrix.Translation(-piv)
    g.matrix_world = M @ g.matrix_world
    # put the courtyard floor at z = 0 so everything else is simple
    g.location.z -= piv.z
    bpy.context.view_layer.update()
    print('castle levelled by %.1f deg' % math.degrees(q.angle))
    return g, objs


def apartment():
    g, objs = import_usdz(A + 'buildings/modern_apartment_interior/Modern_apartment_interior.usdz', 'Apartment')
    for o in objs:
        if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('material_1'):
            # the shell uses a 1x1 black texture: give it a light wall plaster
            o.data.materials[0] = cached('plaster', lambda: pbr('plaster', (0.78, 0.75, 0.7), rough=0.8, noise=0.1, noise_scale=6))
    # the textures are very dark (black lacquer look): lift them for a bright daytime room
    done = set()
    for o in objs:
        for sl in getattr(o, 'material_slots', []):
            m = sl.material
            if not m or m.name in done or not m.use_nodes: continue
            done.add(m.name)
            nt = m.node_tree
            b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
            if not b or not b[0].inputs['Base Color'].links: continue
            src = b[0].inputs['Base Color'].links[0].from_socket
            gm = nt.nodes.new('ShaderNodeGamma'); gm.inputs['Gamma'].default_value = 0.55
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
            mx.inputs['B'].default_value = (1.0, 0.93, 0.82, 1)     # warm wood/linen cast
            nt.links.new(src, gm.inputs['Color']); nt.links.new(gm.outputs[0], mx.inputs['A'])
            nt.links.new(mx.outputs[2], b[0].inputs['Base Color'])
    return g, objs


def house():
    g, objs = import_usdz(A + 'buildings/suburban_house/Suburban_House.usdz', 'House')
    return g, objs


def grass_ground(size=80, loc=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc)
    o = bpy.context.object; o.name = 'grass'
    o.data.materials.append(cached('grass', lambda: img_mat('grass', 'leafy_grass', 0.4)))
    return o


def cobble_ground(size=60, loc=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc)
    o = bpy.context.object; o.name = 'cobbles'
    o.data.materials.append(cached('cobble', lambda: img_mat('cobble', 'cobblestone_floor_001', 0.45)))
    return o


def phmodel(name, loc=(0, 0, 0), rz=0.0, scale=1.0):
    g, objs = import_gltf(PH + name + '/' + name + '.gltf', name, loc, rz, scale)
    return g, objs


def bedroom():
    """the apartment's living area turned into a bedroom: sofa/coffee table/armchair removed,
    a Poly Haven bed frame + built mattress in their place. Returns (objs, bed_info)."""
    g, objs = apartment()
    for o in objs:
        if o.type != 'MESH': continue
        a, b = bounds([o])
        overlap = a[0] < 1.4 and b[0] > -1.9 and a[1] < 1.2 and b[1] > -1.4
        if overlap and b[2] < 1.15 and (b[2] - a[2]) > 0.08 and (b[0] - a[0]) < 4 and (b[1] - a[1]) < 4:
            o.hide_render = True; o.hide_viewport = True
    # the sofa is part of the big shell mesh: delete only its faces
    for o in objs:
        if o.type != 'MESH' or len(o.data.vertices) < 5000: continue
        mw = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data)
        kill = [f for f in bm.faces if all(-1.9 < p.x < 1.6 and -1.5 < p.y < 1.6 and 0.17 < p.z < 1.2 for p in (mw @ v.co for v in f.verts))]
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); print('sofa faces removed', len(kill), o.name)
        bm.free()
    bg, bo = phmodel('old_bed_frame', (-0.3, 0.0, 0.0), rz=90)
    bm_ = [o for o in bo if o.type == 'MESH']
    mn, mx = bounds(bm_)
    # stand the frame on the apartment floor
    floor = ray_down([o for o in objs if o.type == 'MESH' and o.visible_get()], -0.3, -1.2, 1.0)
    bg.location.z += floor.z - mn[2]; bpy.context.view_layer.update()
    mn, mx = bounds(bm_)
    c = (mn + mx) / 2
    top = ray_down(bm_, c[0], c[1], 2.0)          # slat / rail height in the middle
    L = max(mx[0] - mn[0], mx[1] - mn[1]) - 0.16; W = min(mx[0] - mn[0], mx[1] - mn[1]) - 0.1
    along_x = (mx[0] - mn[0]) > (mx[1] - mn[1])
    m = mattress('Mattress', (c[0], c[1], top.z), size=(L, W, 0.2), rz=0 if along_x else math.pi / 2)
    print('BED frame', mn.round(2), mx.round(2), 'slats', round(top.z, 3), 'mattress', round(L, 2), round(W, 2))
    return objs, dict(center=Vector((c[0], c[1], top.z)), mattress=m, frame=bg, along_x=along_x, floor=floor.z)


MARKET = A + 'props/medieval_market/Medieval_Market_Asset_Pack.usdz'
COURT = Vector((-0.3, 8.1, 0.0))     # castle courtyard centre, floor levelled to z=0


def bakery(at=None, rz=0.0, loaves=5, seed=0, depth=0.75):
    """the bakery stall: market stall + awning from the Medieval Market pack, produce removed,
    loaves on the counter, flour sacks and pots beside it. Front (customer side) faces -Y
    before rotation. Returns (group, info)."""
    g, objs = import_usdz(MARKET, 'BakeryModel', scale=0.01)
    g.scale = (0.01, 0.01 * depth, 0.01)        # a shallower counter (0.64 m) so hands can meet over it
    root = bpy.data.objects.new('Bakery', None); bpy.context.scene.collection.objects.link(root)
    g.parent = root
    drop = ('Apple', 'Carrot', 'Melon', 'Shroom', 'Box', 'Wooden_Crate', 'Bottle', 'Handcart', 'Barrel1', 'Bucket', 'Sack2_001')
    for o in objs:
        if o.type == 'MESH' and o.name.startswith(drop):
            o.hide_render = True; o.hide_viewport = True
    bpy.context.view_layer.update()
    vis = [o for o in objs if o.type == 'MESH' and not o.hide_render and o.name.startswith('Stall')]
    top = ray_down(vis, -0.05, 0.0, 1.6).z + 0.0005     # real counter-top surface (model at origin)
    rnd = random.Random(seed); L = []
    spots = [(-0.75, 0.2, 'round'), (-0.48, 0.27, 'oval'), (-0.2, 0.2, 'round'), (0.45, 0.26, 'oval'), (0.72, 0.2, 'round'),
             (-0.62, 0.0, 'oval'), (0.6, 0.0, 'round')][:loaves]
    for k, (x, y, kind) in enumerate(spots):
        lo = loaf('Loaf%d' % k, (x, y * depth, top), rz=rnd.uniform(0, 3.14), kind=kind, seed=k + seed)
        lo.parent = root; L.append(lo)
    if at is not None:
        root.location = at
    root.rotation_euler = (0, 0, rz)
    bpy.context.view_layer.update()
    return root, dict(objs=objs, loaves=L, top=top)
