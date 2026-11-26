"""Builds the living-room set for the TV short (Cycles, evening light)."""
import bpy, os, sys, math
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, 'mocap')); sys.path.insert(0, os.path.join(REPO, 'mocap', 'examples'))
import props
TEX = os.path.join(REPO, 'tv_short', 'textures')
ROOM = os.path.join(REPO, 'assets/buildings/living_room/Living_Room.usdz')
RS = 0.0092            # room import is in cm; 0.92 m per 100 units keeps furniture at real sizes
FLOOR = 0.02 * 0.92
# key places (room units after scaling, metres)
def P(x, y, z=0.0):
    return Vector((x * 0.92, y * 0.92, z * 0.92))

WALL_Y = -5.17 * 0.92           # brick wall behind the TV (its surface)
TV_FRONT_Y = -4.683 * 0.92
TV_SHIFT_X = 0.0
TV_X = (0.99 + TV_SHIFT_X, 2.57 + TV_SHIFT_X)
TV_Z = (0.77 * 0.92, 1.82 * 0.92)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    return c


def plaster_mat():
    def extra(nt, b):
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 10
        r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (0.62, 0.60, 0.56, 1); r.color_ramp.elements[1].color = (0.70, 0.68, 0.64, 1)
        nt.links.new(nz.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.05
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return props._mat('TV_plaster', (0.66, 0.64, 0.6), 0.9, 0, extra)


def plane(name, center, size, rot, mat, c):
    bpy.ops.mesh.primitive_plane_add(size=1, location=center, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = (size[0], size[1], 1)
    for cc in o.users_collection: cc.objects.unlink(o)
    c.objects.link(o); o.data.materials.append(mat); return o


def build_room():
    c = coll('Room')
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=ROOM)
    new = [o for o in bpy.data.objects if o not in before]
    root = [o for o in new if o.parent is None][0]; root.name = 'LivingRoom'; root.scale = (RS,) * 3
    for o in new:
        for cc in o.users_collection: cc.objects.unlink(o)
        c.objects.link(o)
    # generic poster art + black TV screen
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                base = os.path.splitext(os.path.basename(n.image.name))[0]
                rep = os.path.join(TEX, base + '.png')
                if os.path.exists(rep):
                    n.image = bpy.data.images.load(rep, check_existing=True)
    # franchise/brand items in the model: anime photo frame, look-alike game console -> removed
    for n in ('Object_25', 'Object_14'):
        bpy.data.objects[n].hide_render = True; bpy.data.objects[n].hide_viewport = True
    tv = bpy.data.objects['Object_3']; tv.name = 'TV'
    bpy.context.view_layer.update()
    mw = tv.matrix_world.copy(); mw.translation.x += TV_SHIFT_X; tv.matrix_world = mw
    b = tv.data.materials[0].node_tree.nodes['Principled BSDF'] if 'Principled BSDF' in tv.data.materials[0].node_tree.nodes else \
        [n for n in tv.data.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    for l in list(b.inputs['Roughness'].links): tv.data.materials[0].node_tree.links.remove(l)
    b.inputs['Roughness'].default_value = 0.12; b.inputs['Coat Weight'].default_value = 0.6
    bpy.context.view_layer.update()
    # the model has no side walls / ceiling: add plain plaster ones
    pm = plaster_mat()
    x0, x1 = -3.72 * 0.92, 4.49 * 0.92; y0, y1 = -5.25 * 0.92, 0.19 * 0.92; H = 3.02 * 0.92
    plane('WallLeft', (x0, (y0 + y1) / 2, H / 2), (y1 - y0, H), (math.pi / 2, 0, math.pi / 2), pm, c)
    plane('WallRight', (x1, (y0 + y1) / 2, H / 2), (y1 - y0, H), (math.pi / 2, 0, math.pi / 2), pm, c)
    plane('Ceiling', ((x0 + x1) / 2, (y0 + y1) / 2, H), (x1 - x0, y1 - y0), (math.pi, 0, 0), pm, c)
    return root, tv


OUTLET_POS = None
PLUG_POS = None


def build_power(c=None):
    """wall outlet right of the TV stand, cable from the TV back to a plug lying on the floor"""
    global OUTLET_POS, PLUG_POS
    c = c or coll('Props')
    ox = 3.72 * 0.92; oz = 0.26
    OUTLET_POS = Vector((ox, WALL_Y, oz))
    ol = props.outlet(c); ol.location = OUTLET_POS          # front faces +Y (into the room)
    # plug on the floor ~20 cm out from the wall, blades pointing back at the outlet
    PLUG_POS = Vector((ox - 0.10, WALL_Y + 0.21, FLOOR))
    pg = props.plug(c); pg.location = PLUG_POS
    d = (OUTLET_POS - PLUG_POS); ang = math.atan2(d.y, d.x)
    pg.rotation_euler = (0, 0, ang)
    # cable: TV back (centre-right) -> down behind the stand -> along the floor by the wall -> plug
    ca, sa = math.cos(ang), math.sin(ang)
    relief = PLUG_POS + Vector((-0.04 * ca, -0.04 * sa, 0.0095))
    r = 0.0035; fz = FLOOR + r
    # TV back is at y=-4.50, the stand's back at -4.59, the wall at -4.756 (metres, scaled room)
    pts = [Vector((2.20, -4.515, 0.95)), Vector((2.23, -4.56, 0.80)), Vector((2.27, -4.64, 0.55)),
           Vector((2.31, -4.69, 0.22)), Vector((2.36, -4.705, fz + 0.01)), Vector((2.50, -4.712, fz)),
           Vector((2.95, -4.715, fz)), Vector((3.20, -4.69, fz)), relief + Vector((-0.12 * ca, -0.12 * sa, -0.006)),
           relief]
    cb = props.cable(pts, c)
    return ol, pg, cb


def lights():
    scn = bpy.context.scene
    w = bpy.data.worlds.new('night'); scn.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.012, 0.016, 0.03, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    c = coll('Lights')
    def L(name, typ, loc, energy, color, size=0.5, rot=(0, 0, 0)):
        d = bpy.data.lights.new(name, typ); d.energy = energy; d.color = color
        if typ == 'AREA': d.size = size
        if typ in ('POINT', 'SPOT'): d.shadow_soft_size = size
        o = bpy.data.objects.new(name, d); o.location = loc; o.rotation_euler = rot; c.objects.link(o); return o
    # warm table lamp by the couch (inside its shade)
    L('LampWarm', 'POINT', (0.04 * 0.92, -1.245 * 0.92, 1.05 * 0.92), 70, (1.0, 0.62, 0.32), 0.08)
    # warm ceiling bounce (dim)
    L('CeilingWarm', 'AREA', (1.9 * 0.92, -2.6 * 0.92, 2.7), 120, (1.0, 0.75, 0.5), 2.5, (0, 0, 0))
    # cool moonlight fill from the left side (window direction)
    L('MoonFill', 'AREA', (-2.8, -2.6, 2.0), 90, (0.45, 0.6, 1.0), 2.0, (0, math.radians(-60), 0))
    return c


def render_settings(res=(720, 1280), samples=48):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = samples
    scn.cycles.use_denoising = True; scn.render.use_motion_blur = False
    scn.render.resolution_x, scn.render.resolution_y = res; scn.render.fps = 30
    scn.view_settings.view_transform = 'AgX'; scn.view_settings.look = 'AgX - Medium High Contrast'
    scn.cycles.max_bounces = 6; scn.cycles.light_sampling_threshold = 0.01


def camera(name='Cam', lens=35):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name)); bpy.context.scene.collection.objects.link(cam)
    cam.data.lens = lens; cam.data.sensor_width = 36; bpy.context.scene.camera = cam
    return cam


def look(cam, loc, target, roll=0.0):
    cam.location = Vector(loc)
    q = (Vector(target) - cam.location).to_track_quat('-Z', 'Y')
    cam.rotation_euler = (q @ __import__('mathutils').Quaternion((0, 0, 1), math.radians(roll))).to_euler()


def rim(target, from_dir, energy=60, color=(1.0, 0.85, 0.7), name='Rim'):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.color = color; d.size = 0.6
    o = bpy.data.objects.new(name, d); coll('Lights').objects.link(o)
    o.location = Vector(target) + Vector(from_dir)
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
    return o


def build(res=(720, 1280), samples=48):
    clear(); render_settings(res, samples)
    room, tv = build_room(); power = build_power(); lights()
    return dict(room=room, tv=tv, power=power)


def lower_couch(seat_target):
    """the model's couch seat is 0.59 m high (CMU seated clips use ~0.40): squash the couch
    (and the cushions lying on it) toward the floor so the seat top is at `seat_target`"""
    import bmesh
    seat_now = None
    dg = bpy.context.evaluated_depsgraph_get()
    hit = bpy.context.scene.ray_cast(dg, Vector((1.2, -0.62, 2.0)), Vector((0, 0, -1)))
    seat_now = hit[1].z
    k = (seat_target - FLOOR) / (seat_now - FLOOR)
    for n in ('Object_7', 'Object_30', 'Object_19'):
        o = bpy.data.objects[n]; mw = o.matrix_world; mi = mw.inverted()
        for v in o.data.vertices:
            w = mw @ v.co
            if n == 'Object_19' and not (w.x > 0.6 and w.y > -1.1):
                continue
            w.z = FLOOR + (w.z - FLOOR) * k
            v.co = mi @ w
        o.data.update()
    bpy.context.view_layer.update()
    return seat_now, k


def fit(cam, points, direction, lens=None, margin=1.15, up_shift=0.0):
    """aim the camera along `direction` (from the camera toward the subject) so that all
    `points` fit in a vertical 9:16 frame"""
    if lens: cam.data.lens = lens
    pts = [Vector(p) for p in points]
    c = sum(pts, Vector()) / len(pts)
    d = Vector(direction).normalized()
    r = max((p - c).length for p in pts) * margin + 0.02
    rx = bpy.context.scene.render.resolution_x; ry = bpy.context.scene.render.resolution_y
    half_w = math.atan((cam.data.sensor_width * rx / max(rx, ry)) / 2 / cam.data.lens)
    dist = r / math.sin(half_w)
    look(cam, c - d * dist + Vector((0, 0, up_shift)), c)
    return c, dist
