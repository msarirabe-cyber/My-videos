"""sets: street + Donald's house (with his computer room inside), police office, police car"""
import bpy, math, os, sys, numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, '/home/user/My-videos/selfie_short/build')
import props as P

A = '/home/user/My-videos/assets/'
B = '/home/user/My-videos/selfie_short/build/'
PH = B + 'ph/'
HOUSE_S = 1.12


def import_usd(path, name, scale=0.01, loc=(0, 0, 0), rot_z=0.0):
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = P.empty(name, loc); root.rotation_euler = (0, 0, rot_z); root.scale = (scale,) * 3
    for o in new:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    return root, [o for o in new if o.type == 'MESH']


def pbr(name, folder, scale=1.0, tint=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    fs = os.listdir(PH + folder)
    def tex(key, non_color=False):
        f = [x for x in fs if key in x][0]
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(PH + folder + '/' + f, check_existing=True)
        if non_color: t.image.colorspace_settings.name = 'Non-Color'
        t.projection = 'BOX'; t.projection_blend = 0.2
        nt.links.new(mp.outputs[0], t.inputs[0]); return t
    d = tex('diff')
    if tint:
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
        mx.inputs[7].default_value = (*tint, 1); nt.links.new(d.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    else:
        nt.links.new(d.outputs[0], b.inputs['Base Color'])
    r = tex('rough', True); nt.links.new(r.outputs[0], b.inputs['Roughness'])
    n = tex('nor_gl', True); nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m


def plane(name, x0, y0, x1, y1, z, material):
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new(Vector(c)) for c in [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]]
    bm.faces.new(vs); bm.to_mesh(me); bm.free()
    o = P._obj(name, me); me.materials.append(material)
    return o


def sky(strength=1.0, sun=4.0, sun_rot=(math.radians(50), 0, math.radians(140))):
    scn = bpy.context.scene
    w = bpy.data.worlds.new('sky'); scn.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(PH + 'sky.hdr', check_existing=True)
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(200))
    nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    L = bpy.data.lights.new('sun', 'SUN'); L.energy = sun; L.angle = math.radians(2.0); L.color = (1.0, 0.96, 0.9)
    o = bpy.data.objects.new('sun', L); scn.collection.objects.link(o); o.rotation_euler = sun_rot
    return o


def clear_glass(mats):
    for m in mats:
        m.use_nodes = True
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
        out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
        g = nt.nodes.new('ShaderNodeBsdfPrincipled')
        g.inputs['Base Color'].default_value = (0.9, 0.95, 0.97, 1)
        g.inputs['Roughness'].default_value = 0.02
        g.inputs['Transmission Weight'].default_value = 1.0
        g.inputs['IOR'].default_value = 1.05      # thin pane: almost no refraction offset
        g.inputs['Alpha'].default_value = 1.0
        nt.links.new(g.outputs[0], out.inputs[0])


# ---------------------------------------------------------------- street + house
def street():
    """Donald's house faces +X (porch, front door) onto a street running along Y at x = 15."""
    house, hm = import_usd(A + 'buildings/suburban_house/Suburban_House.usdz', 'house', 0.01 * HOUSE_S)
    for o in hm:
        if 'Glass' in o.name:
            clear_glass(o.data.materials)
        if o.name.startswith('Cube_070'):     # stray piece
            pass
    # ground: lawn, driveway, sidewalk, road
    grass = pbr('grass', 'tex_sparse_grass', 0.5, tint=(0.75, 0.95, 0.6))
    asph = pbr('asphalt', 'tex_asphalt_02', 0.25)
    conc = pbr('concrete', 'tex_concrete_floor_02', 0.5)
    plane('lawn', -40, -40, 11.5, 40, -0.06, grass)
    side = P.rbox('sidewalk', (2.0, 80, 0.12), 0.01, material=conc, loc=(12.5, 0, -0.06))
    curb = P.rbox('curb', (0.2, 80, 0.16), 0.02, material=conc, loc=(13.6, 0, -0.1))
    plane('road', 13.7, -60, 24, 60, -0.16, asph)
    plane('lawn_far', 24, -60, 60, 60, -0.06, grass)
    walk = P.rbox('walk', (9.0, 1.4, 0.1), 0.01, material=conc, loc=(7.3, 2.2 * HOUSE_S, -0.05))
    # road markings: a dashed centre line (paint, no text)
    paint = P.mat('road_paint', (0.85, 0.75, 0.3), 0.6)
    for i in range(-20, 21):
        P.rbox(f'dash{i}', (0.12, 1.6, 0.004), 0, material=paint, loc=(18.85, i * 3.2, -0.158))
    # neighbours
    n1, _ = import_usd(A + 'buildings/suburban_shabby_house/Suburban_shabby_house.usdz', 'neighbour1', 0.026, loc=(0, 17, -0.06))
    n2, _ = import_usd(A + 'buildings/suburban_shabby_house/Suburban_shabby_house.usdz', 'neighbour2', 0.026, loc=(0, -17, -0.06))
    trees = []
    for i, (x, y, s, r) in enumerate([(10.5, -11.0, 1.0, 0.3), (10.0, 9.0, 0.9, 2.0), (27, -18, 1.1, 1.0), (27, 8, 1.0, 4.0), (-6, 9, 1.0, 3.0)]):
        t, _ = P.ph_model('island_tree_01', f'tree{i}', (x, y, -0.06), r, s)
        trees.append(t)
    return house


def fit_usd_size(root, target_height=None):
    pass


def donald_room(screen_img):
    """furnish the ground-floor room behind the +X wing window (inside the house model).
    room: x -5.13..1.11, y -5.08..-1.48, floor z 0.045, ceiling 2.47.
    Desk against the -Y wall; Donald faces -Y."""
    S = HOUSE_S
    floor_z = 0.04 * S
    wall_y = -4.54 * S
    desk_root, _ = P.ph_model('metal_office_desk', 'desk', (-0.75, wall_y + 0.40, floor_z), 0.0, 0.8)
    bpy.context.view_layer.update()
    return dict(floor_z=floor_z, wall_y=wall_y, desk=desk_root)


def measure(root):
    bpy.context.view_layer.update()
    pts = []
    for o in [root] + list(root.children_recursive):
        if o.type == 'MESH':
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
    return mn, mx


# ---------------------------------------------------------------- police car
def police_car(loc=(0, 0, 0), rot_z=0.0):
    car, cm = import_usd(A + 'vehicles/police_car_modern/Police_car.usdz', 'police_car', 0.0081, loc, rot_z)
    clean = B + 'tex/car_body_clean.jpg'
    for o in cm:
        for m in o.data.materials:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and 'body_baseColor' in n.image.name:
                    n.image = bpy.data.images.load(clean, check_existing=True)
        if 'glass' in o.name:
            for m in o.data.materials:
                b = m.node_tree.nodes.get('Principled BSDF')
                if b:
                    b.inputs['Transmission Weight'].default_value = 0.85; b.inputs['Roughness'].default_value = 0.03
                    b.inputs['Base Color'].default_value = (0.35, 0.38, 0.42, 1)
    return car, cm


# ---------------------------------------------------------------- seat a character at a desk
def seated_layout(ch, clip='typing_laptop', start=0.5, end=None, at=(0, 0), heading=0.0, start_frame=1, seq=None):
    """apply a seated clip, return (res, info) with hips/wrist positions to fit furniture."""
    import mocap
    from mocap import target_fk
    if seq is None:
        seq = mocap.Sequence(); seq.add(clip, start=start, end=end)
    res = mocap.apply(ch['arm'], seq, start_frame=start_frame, at=at, heading=heading)
    T = res.T; Pp = target_fk(T, res.M, res.hips)
    hz = Pp[:, T.map['Hips'], 2]
    seated = np.nonzero(hz < np.percentile(hz, 95) - 0.15)[0]
    if len(seated) == 0: seated = np.arange(len(hz))
    lw = Pp[seated, T.map['LeftHand']]; rw = Pp[seated, T.map['RightHand']]
    info = dict(hips=Pp[seated, T.map['Hips']].mean(0), lw=lw.mean(0), rw=rw.mean(0),
                hands_min_z=min(lw[:, 2].min(), rw[:, 2].min()), seated=seated)
    return res, info


def place_chair_under(ch, res, yaw=0.0, name='chair', frames=None, every=4):
    """put the Poly Haven office chair under the seated body. Seat height = the lowest the
    buttocks/thighs get over the seat area (so the body rests ON it); gas lift height adjusted."""
    import mocap
    from mocap import target_fk, body_meshes, vertex_parts, _part_group, _eval_points
    T = res.T; Pp = target_fk(T, res.M, res.hips)
    F = len(Pp)
    frames = range(0, F, every) if frames is None else frames
    hips = Pp[list(frames), T.map['Hips']].mean(0)
    fwd = np.array([math.sin(yaw), -math.cos(yaw), 0.0])       # chair front direction (yaw 0 -> -Y)
    side = np.cross([0, 0, 1.0], fwd)
    c = hips + fwd * 0.06
    meshes = body_meshes(ch['arm']); labels = vertex_parts(meshes, step=1)
    seat_parts = np.array([_part_group(l) in ('hips', 'thigh') for l in labels])
    top = np.inf
    for f in frames:
        bpy.context.scene.frame_set(res.frames[0] + int(f))
        pts = _eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=1)
        rel = pts - c; u, v = rel @ fwd, rel @ side
        sel = seat_parts & (np.abs(u) < 0.22) & (np.abs(v) < 0.24)
        if sel.any(): top = min(top, pts[sel, 2].min())
    seat_top = top - 0.004
    floor = res.floor_z
    sz = (seat_top - floor) / 0.54          # the model's cushion top is at 0.54 m
    # model seat centre is ~0.05 m behind its origin (towards its back)
    o = c - fwd * 0.08                     # a little back: shins clear the front of the seat
    root = P.office_chair(name, seat_top - floor, (o[0], o[1], floor), yaw)
    bpy.context.view_layer.update()
    return root, seat_top
