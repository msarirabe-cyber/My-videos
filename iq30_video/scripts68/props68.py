"""Scenes 6-8 small props + simple built set pieces (stage platform, gym room shell, launch tower).
Real-world sizes (metres), bevelled, real materials; no text anywhere."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from common import mat
import toeprops as T


def _box(name, size, loc, material, bevel=0.01, segs=2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    if bevel:
        b = o.modifiers.new('b', 'BEVEL')
        b.width = bevel
        b.segments = segs
    o.data.materials.append(material)
    return o


def _cyl(name, r, h, loc, material, verts=24, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    if bevel:
        b = o.modifiers.new('b', 'BEVEL')
        b.width = bevel
        b.segments = 2
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.append(material)
    return o


def cardboard_mat():
    m = bpy.data.materials.new('Cardboard')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 40
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].color = (0.55, 0.40, 0.24, 1)
    r.color_ramp.elements[1].color = (0.68, 0.52, 0.33, 1)
    nt.links.new(n.outputs['Fac'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.9
    return m


def protest_sign(name='Sign', loc=(0, 0, 0), w=0.6, h=0.45):
    """Blank corrugated-cardboard placard stapled to a wooden stick (no text)."""
    wood = mat('Wood', (0.55, 0.38, 0.22), rough=0.8)
    stick = _box(name + '_stick', (0.025, 0.018, 1.25), (loc[0], loc[1] + 0.012, loc[2] + 0.625), wood, bevel=0.004)
    board = _box(name, (w, 0.006, h), (loc[0], loc[1], loc[2] + 1.25 - h / 2 + 0.05), cardboard_mat(), bevel=0.002)
    bpy.context.view_layer.update()
    stick.parent = board
    stick.matrix_parent_inverse = board.matrix_world.inverted()
    return board


def vinyl_mat():
    m = mat('Vinyl', (0.80, 0.50, 0.40), rough=0.3)
    m.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.6
    return m


def inflatable_foot(name='GiantFoot', scale=7.0, loc=(0, 0, 0), tilt=98):
    """Giant inflatable bare foot (vinyl, glossy, seam-free) with a huge clear toenail, on a pole."""
    foot = T.make_foot(name, with_leg=False, voxel=0.0016)
    nails = [T.make_nail(foot, i, size=1.6) for i in range(5)]
    foot.data.materials[0] = vinyl_mat()
    nm = mat('VinylNail', (0.97, 0.96, 0.92), rough=0.15)
    for n_ in nails:
        n_.data.materials[0] = nm
    root = bpy.data.objects.new(name + '_root', None)
    bpy.context.scene.collection.objects.link(root)
    for o in [foot] + nails:
        o.parent = root
    root.scale = (scale, scale, scale)
    # held up like a placard: toes up, the top of the foot (with the big toenails) facing the viewer (-Y);
    # the pole top is fixed into the heel; the leg is cut just above the ankle
    root.rotation_euler = (math.radians(tilt), 0, 0)
    pole = _cyl(name + '_pole', 0.022, 2.4, (0, 0, 1.2), mat('Pole', (0.6, 0.6, 0.62), rough=0.3, metal=1.0))
    bpy.context.view_layer.update()
    heel = root.matrix_world @ Vector((0.0, 0.0, 0.03))
    root.location += Vector((0, 0, 2.38)) - heel
    grp = bpy.data.objects.new(name + '_grp', None)
    bpy.context.scene.collection.objects.link(grp)
    root.parent = grp
    pole.parent = grp
    grp.location = loc
    return grp


def phone(name='Phone', loc=(0, 0, 0), screen=(0.05, 0.05, 0.06), screen_img=None):
    """Smartphone 147x71x8 mm, rounded slab, black bezel, blank screen (or an image), no logos."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.scale = (0.071, 0.008, 0.147)
    o.location = loc
    b = o.modifiers.new('b', 'BEVEL')
    b.width = 0.08
    b.segments = 6
    b.affect = 'EDGES'
    me.materials.append(mat('PhoneBody', (0.08, 0.08, 0.09), rough=0.3, metal=0.6))
    # screen
    bpy.ops.mesh.primitive_plane_add(size=1, location=(loc[0], loc[1] - 0.0042, loc[2]), rotation=(math.radians(90), 0, 0))
    s = bpy.context.object
    s.name = name + '_screen'
    s.scale = (0.064, 0.138, 1)
    if screen_img:
        m = bpy.data.materials.new('Screen')
        m.use_nodes = True
        nt = m.node_tree
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(screen_img, check_existing=True)
        e = nt.nodes.new('ShaderNodeEmission')
        e.inputs['Strength'].default_value = 1.2
        nt.links.new(t.outputs['Color'], e.inputs['Color'])
        nt.links.new(e.outputs[0], nt.nodes['Material Output'].inputs[0])
        s.data.materials.append(m)
    else:
        s.data.materials.append(mat('ScreenOff', screen, rough=0.05))
    s.parent = o
    s.matrix_parent_inverse = o.matrix_world.inverted()
    return o


def tripod(name='Tripod', loc=(0, 0, 0), height=1.5):
    """Aluminium tripod: 3 splayed legs, centre column, phone clamp holding a phone."""
    al = mat('Alu', (0.15, 0.15, 0.16), rough=0.35, metal=0.8)
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    top = Vector((0, 0, height * 0.72))
    for k in range(3):
        a = k / 3 * 2 * math.pi
        foot = Vector((math.cos(a) * height * 0.32, math.sin(a) * height * 0.32, 0.01))
        d = top - foot
        leg = _cyl(name + '_leg%d' % k, 0.011, d.length, (foot + top) / 2, al, verts=12)
        leg.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        leg.parent = root
        rf = _cyl(name + '_rf%d' % k, 0.016, 0.03, foot + Vector((0, 0, 0.005)), mat('Rubber', (0.03, 0.03, 0.03), rough=0.9), verts=12)
        rf.parent = root
    col = _cyl(name + '_col', 0.014, height * 0.3, top + Vector((0, 0, height * 0.15)), al, verts=12)
    col.parent = root
    head = _box(name + '_clamp', (0.09, 0.03, 0.03), top + Vector((0, 0, height * 0.3 + 0.02)), al, bevel=0.004)
    head.parent = root
    ph = phone(name + '_phone', loc=tuple(top + Vector((0, -0.02, height * 0.3 + 0.03 + 0.0735))))
    ph.parent = root
    root.location = loc
    return root


def coin_mat():
    m = mat('Gold', (1.0, 0.76, 0.30), rough=0.22, metal=1.0)
    return m


def coin(name, loc, rot=(0, 0, 0)):
    """Gold coin 26 mm x 2.2 mm with a raised rim (no text/faces)."""
    bm = bmesh.new()
    prof = [(0, 0.0011), (0.0105, 0.0009), (0.0112, 0.0012), (0.013, 0.0011), (0.013, -0.0011), (0.0112, -0.0012),
            (0.0105, -0.0009), (0, -0.0011)]
    vs = [bm.verts.new((x, 0, z)) for x, z in prof]
    for a, b in zip(vs, vs[1:]):
        bm.edges.new((a, b))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=32)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(_COIN.setdefault('m', coin_mat()))
    o.location = loc
    o.rotation_euler = rot
    return o


_COIN = {}


def coin_tower(loc=(0, 0, 0), n=60, seed=1):
    """Stacked gold coins, each resting on the one below (2.2 mm pitch, slight jitter)."""
    rnd = random.Random(seed)
    out = []
    for k in range(n):
        out.append(coin('Coin%d' % k, (loc[0] + rnd.uniform(-0.0015, 0.0015), loc[1] + rnd.uniform(-0.0015, 0.0015),
                                       loc[2] + 0.0011 + k * 0.0022), (0, 0, rnd.uniform(0, 6.28))))
    return out


def market_stall(name='Stall', loc=(0, 0, 0)):
    """Wooden market stall: counter, 4 posts, tiled pitched roof (clay tiles as separate pieces so they can fly)."""
    wood = mat('StallWood', (0.50, 0.33, 0.18), rough=0.75)
    tile = mat('RoofTile', (0.62, 0.25, 0.14), rough=0.7)
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    parts = [_box(name + '_counter', (2.0, 0.7, 0.95), (0, 0, 0.475), wood, bevel=0.015),
             _box(name + '_top', (2.1, 0.8, 0.04), (0, 0, 0.97), mat('CounterTop', (0.62, 0.45, 0.28), rough=0.5), bevel=0.008)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(_box(name + '_post', (0.07, 0.07, 2.3), (sx * 1.0, sy * 0.35, 1.15), wood, bevel=0.008))
    tiles = []
    for side in (-1, 1):
        for i in range(8):
            for j in range(3):
                t = _box(name + '_tile', (0.27, 0.2, 0.02), (-0.94 + i * 0.27, side * (0.08 + j * 0.17), 2.36 - j * 0.07), tile, bevel=0.005)
                t.rotation_euler = (side * math.radians(-22), 0, 0)
                tiles.append(t)
    parts.append(_box(name + '_ridge', (2.25, 0.08, 0.06), (0, 0, 2.42), tile, bevel=0.01))
    for p in parts + tiles:
        p.parent = root
    root.location = loc
    return root, tiles


def red_planet(name='Mars', r=1.0, loc=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r, location=loc)
    o = bpy.context.object
    o.name = name
    for p in o.data.polygons:
        p.use_smooth = True
    m = bpy.data.materials.new('Mars')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 3.0
    n.inputs['Detail'].default_value = 8
    rmp = nt.nodes.new('ShaderNodeValToRGB')
    rmp.color_ramp.elements[0].color = (0.45, 0.12, 0.05, 1)
    rmp.color_ramp.elements[1].color = (0.85, 0.38, 0.16, 1)
    nt.links.new(n.outputs['Fac'], rmp.inputs['Fac'])
    nt.links.new(rmp.outputs['Color'], b.inputs['Base Color'])
    v = nt.nodes.new('ShaderNodeTexVoronoi')
    v.inputs['Scale'].default_value = 9
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.4
    nt.links.new(v.outputs['Distance'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.9
    o.data.materials.append(m)
    return o


def _extrude_outline(name, pts, depth, material, bevel=0.0):
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z)) for x, z in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]:
        v.co.y += depth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(material)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL')
        b.width = bevel
        b.segments = 4
    for p in me.polygons:
        p.use_smooth = True
    return o


def heart(name='Heart', size=0.3, loc=(0, 0, 0)):
    pts = []
    for k in range(64):
        t = k / 64 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x / 32 * size, z / 32 * size))
    o = _extrude_outline(name, pts, size * 0.25, mat('HeartRed', (0.95, 0.08, 0.15), rough=0.25), bevel=size * 0.06)
    o.location = loc
    return o


def thumbs_up(name='Thumb', size=0.3, loc=(0, 0, 0)):
    """Thumbs-up icon: rounded fist block + raised thumb (blue, glossy), no text."""
    s = size
    pts = [(-0.30, -0.45), (0.25, -0.45), (0.38, -0.38), (0.40, -0.05), (0.33, 0.05), (0.05, 0.08), (0.10, 0.40),
           (0.05, 0.52), (-0.05, 0.52), (-0.14, 0.38), (-0.22, 0.10), (-0.30, 0.05)]
    o = _extrude_outline(name, [(x * s, z * s) for x, z in pts], s * 0.25, mat('ThumbBlue', (0.15, 0.45, 0.95), rough=0.25), bevel=s * 0.05)
    cuff = _box(name + '_cuff', (s * 0.18, s * 0.27, s * 0.62), (-0.40 * s, s * 0.125, -0.15 * s), mat('ThumbBlue2', (0.10, 0.32, 0.75), rough=0.3), bevel=s * 0.03)
    cuff.parent = o
    o.location = loc
    return o


def clipping_bowl(loc=(0, 0, 0), n=110, seed=3):
    """Bowl heaped with white-yellow curved toenail clippings. Each clipping is dropped straight down onto
    the bowl / the pile (ray cast) and laid on the surface it lands on, so every piece rests on something."""
    from mathutils.bvhtree import BVHTree
    bw = T.bowl('ClipBowl', r=0.075, h=0.05, color=(0.22, 0.32, 0.42))
    bpy.context.view_layer.objects.active = bw
    bpy.ops.object.modifier_apply(modifier='s')
    rnd = random.Random(seed)
    placed = [bw]

    def tree():
        bm = bmesh.new()
        for o in placed:
            t = bmesh.new()
            t.from_mesh(o.data)
            t.transform(o.matrix_world)
            tm = bpy.data.meshes.new('tmp')
            t.to_mesh(tm)
            bm.from_mesh(tm)
            bpy.data.meshes.remove(tm)
            t.free()
        tr = BVHTree.FromBMesh(bm)
        bm.free()
        return tr

    tr = tree()
    for k in range(n):
        c = T.clipping('Clip%d' % k, width=rnd.uniform(0.013, 0.02), band=rnd.uniform(0.0022, 0.0034), thick=0.0008)
        bpy.context.view_layer.objects.active = c
        bpy.ops.object.modifier_apply(modifier='s')
        a, rr = rnd.uniform(0, 6.28), 0.045 * math.sqrt(rnd.uniform(0, 1))
        hit = tr.ray_cast(Vector((math.cos(a) * rr, math.sin(a) * rr, 0.3)), Vector((0, 0, -1)))
        if hit[0] is None:
            bpy.data.objects.remove(c)
            continue
        nrm = hit[1] if hit[1].z > 0.3 else Vector((0, 0, 1))
        q = nrm.to_track_quat('Z', 'Y') @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, 'Z').to_quaternion()
        c.rotation_mode = 'QUATERNION'
        c.rotation_quaternion = q
        bpy.context.view_layer.update()
        # lift so the clipping's lowest point (along the normal) sits on the hit surface
        low = min((c.matrix_world.to_3x3() @ v.co).dot(nrm) for v in c.data.vertices)
        c.location = hit[0] - nrm * low + nrm * 0.0002
        bpy.context.view_layer.update()
        placed.append(c)
        if k % 4 == 3:
            tr = tree()
    root = bpy.data.objects.new('ClipBowlGrp', None)
    bpy.context.scene.collection.objects.link(root)
    for o in placed:
        o.parent = root
    root.location = loc
    return root


def stage(w=7.0, d=4.0, h=0.7):
    """Press-conference stage: carpeted platform with a fabric skirt, side steps, pleated navy backdrop."""
    carpet = mat('Carpet', (0.05, 0.05, 0.07), rough=0.95)
    skirt = mat('Skirt', (0.06, 0.06, 0.08), rough=0.9)
    parts = [_box('StageTop', (w, d, 0.05), (0, 0, h - 0.025), carpet, bevel=0.01),
             _box('StageBody', (w - 0.04, d - 0.04, h - 0.05), (0, 0, (h - 0.05) / 2), skirt, bevel=0.0)]
    for i in range(3):  # steps on the right side
        parts.append(_box('Step%d' % i, (0.9, 0.32, (i + 1) * h / 4), (w / 2 + 0.45, -d / 2 + 0.6 + (2 - i) * 0.0, (i + 1) * h / 8),
                          carpet, bevel=0.01))
        parts[-1].location.x = w / 2 + 0.16 + (2 - i) * 0.32
    # pleated backdrop curtain
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=2, size=1)
    c = bpy.context.object
    c.name = 'Backdrop'
    for v in c.data.vertices:
        x = v.co.x * (w + 1)
        v.co = Vector((x, 0.04 * math.sin(x * 9), (v.co.y + 0.5) * 3.6))
    c.location = (0, d / 2 + 0.1, h)
    c.data.materials.append(mat('Curtain', (0.03, 0.05, 0.14), rough=0.85))
    for p in c.data.polygons:
        p.use_smooth = True
    parts.append(c)
    return parts


def gym_room(w=12.0, d=12.0, h=3.6):
    """Plain gym room: rubber tile floor, painted block walls, a mirror wall, ceiling strip lights."""
    m_floor = bpy.data.materials.new('RubberTiles')
    m_floor.use_nodes = True
    nt = m_floor.node_tree
    b = nt.nodes['Principled BSDF']
    br = nt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Color1'].default_value = (0.09, 0.09, 0.10, 1)
    br.inputs['Color2'].default_value = (0.11, 0.11, 0.12, 1)
    br.inputs['Mortar'].default_value = (0.05, 0.05, 0.05, 1)
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Mortar Size'].default_value = 0.01
    br.offset = 0.0
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 2.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.9
    wall = mat('Paint', (0.78, 0.80, 0.82), rough=0.7)
    accent = mat('Accent', (0.85, 0.15, 0.12), rough=0.6)
    parts = [_box('GymFloor', (w, d, 0.05), (0, 0, -0.025), m_floor, bevel=0)]
    parts.append(_box('WallN', (w, 0.2, h), (0, d / 2 + 0.1, h / 2), wall, bevel=0))
    parts.append(_box('WallW', (0.2, d, h), (-w / 2 - 0.1, 0, h / 2), wall, bevel=0))
    parts.append(_box('WallE', (0.2, d, h), (w / 2 + 0.1, 0, h / 2), wall, bevel=0))
    parts.append(_box('Stripe', (w, 0.02, 0.25), (0, d / 2 - 0.01, 1.2), accent, bevel=0))
    parts.append(_box('Mirror', (w * 0.7, 0.02, 1.8), (0, d / 2 - 0.02, 1.25 + 0.9 + 0.15), mat('Mirror', (0.9, 0.9, 0.92), rough=0.02, metal=1.0), bevel=0.005))
    parts.append(_box('Ceiling', (w, d, 0.1), (0, 0, h + 0.05), wall, bevel=0))
    for i in range(3):
        l = _box('Strip%d' % i, (w * 0.6, 0.15, 0.04), (0, -d / 3 + i * d / 3, h - 0.02), mat('LightPanel', (1, 1, 1), emit=((1, 0.97, 0.9), 6.0)), bevel=0)
        parts.append(l)
    return parts


def launch_tower(height=34.0, loc=(0, 0, 0)):
    """Steel lattice launch tower (4 corner columns, cross braces every 3 m, swing arms), on a concrete pad."""
    steel = mat('TowerSteel', (0.65, 0.12, 0.08), rough=0.5, metal=0.6)
    conc = mat('Concrete', (0.58, 0.57, 0.55), rough=0.9)
    parts = [_box('Pad', (40, 40, 0.6), (0, 0, -0.3), conc, bevel=0.05)]
    s = 2.4
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(_box('Col', (0.25, 0.25, height), (sx * s / 2, sy * s / 2, height / 2), steel, bevel=0.02))
    for k in range(int(height / 3)):
        z = 1.5 + k * 3
        for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            pa = Vector((a[0] * s / 2, a[1] * s / 2, z))
            pb = Vector((b[0] * s / 2, b[1] * s / 2, z + 3))
            for p0, p1 in ((pa, Vector((b[0] * s / 2, b[1] * s / 2, z))), (pa, pb)):
                dv = p1 - p0
                br = _box('Brace', (0.12, 0.12, dv.length), (p0 + p1) / 2, steel, bevel=0.01)
                br.rotation_euler = dv.to_track_quat('Z', 'Y').to_euler()
                parts.append(br)
    for z in (height * 0.45, height * 0.8):  # swing arms toward the rocket (+x)
        parts.append(_box('Arm', (6.0, 0.6, 0.5), (s / 2 + 3.0, 0, z), steel, bevel=0.03))
    for p in parts:
        p.location += Vector(loc)
    return parts
