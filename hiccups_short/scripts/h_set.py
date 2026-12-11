"""hiccups_short set: restaurant (night, warm), date table, glass of water, candle, Jake + MJ.
Restaurant USDZ unit ~4.55 cm (tables 16.5 units = 0.75 m). World is in metres after scaling."""
import bpy, bmesh, math, os, sys
from mathutils import Vector
ROOT = '/home/user/My-videos'
HS = f'{ROOT}/hiccups_short'
sys.path[:0] = [f'{ROOT}/mocap', f'{ROOT}/assets/characters/cc_cast']
RS = 0.0455                          # restaurant unit -> m
TABLE = Vector((-84 * RS, -160 * RS, 16.5 * RS))   # date table centre (top surface z)


def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o


def render_setup(w=540, h=960, samples=32, engine='CYCLES'):
    sc = bpy.context.scene; sc.render.engine = engine
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.fps = 24
    if engine == 'CYCLES':
        sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
        sc.cycles.max_bounces = 6; sc.cycles.transmission_bounces = 8
    else:
        sc.eevee.taa_render_samples = samples
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.use_motion_blur = False
    cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24
    return cam


def aim(cam, loc, tgt, lens):
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens


def world(strength=0.35):
    sc = bpy.context.scene; w = bpy.data.worlds.new('night'); w.use_nodes = True; nt = w.node_tree
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(f'{HS}/set/dikhololo_night.hdr', check_existing=True)
    nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0])
    nt.nodes['Background'].inputs[1].default_value = strength
    sc.world = w


def restaurant():
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=f'{ROOT}/assets/buildings/restaurant_interior/Low_Poly_Restaurant_Interior_Scene.usdz')
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('restaurant', None); link(root); root.scale = (RS,) * 3
    for o in new:
        if o.parent is None: o.parent = root
        if o.type == 'MESH' and o.name.startswith('Object_2'):   # big backdrop shell box: keep it out of the windows
            o.hide_render = True
    # window glass: clear and thin, so the night sky shows through
    for m in bpy.data.materials:
        if m.name.startswith('Glass') and m.use_nodes:
            b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if b:
                b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.02
                b.inputs['Base Color'].default_value = (0.9, 0.95, 1.0, 1)
    bpy.context.view_layer.update()
    return root, new


def lights():
    """night look: warm practicals over the tables + cool moonlight rim from the windows"""
    L = []
    def area(name, loc, tgt, energy, col, size):
        o = link(bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA')))
        o.data.energy = energy; o.data.color = col; o.data.size = size; o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); L.append(o); return o
    def point(name, loc, energy, col, r=0.05):
        o = link(bpy.data.objects.new(name, bpy.data.lights.new(name, 'POINT')))
        o.data.energy = energy; o.data.color = col; o.data.shadow_soft_size = r; o.location = loc; L.append(o); return o
    t = TABLE
    area('key_warm', t + Vector((0.9, 0.6, 1.6)), t + Vector((0, 0, 0.4)), 90, (1.0, 0.72, 0.45), 1.2)
    area('rim_moon', t + Vector((-1.8, -1.5, 1.8)), t + Vector((0, 0.2, 0.6)), 420, (0.55, 0.7, 1.0), 2.0)
    area('fill', t + Vector((1.5, -2.2, 1.2)), t + Vector((0, 0, 0.7)), 45, (0.85, 0.85, 1.0), 2.5)
    point('candle_light', t + Vector((0.0, 0.0, 0.12)), 6, (1.0, 0.6, 0.3))
    # a few warm lamps over the other tables so the room reads as a restaurant at night
    for x, y in ((-115, -80), (-80, -110), (-36, -154), (-42, -102), (7, -175), (7, -123), (-79, -30)):
        point(f'lamp_{x}_{y}', Vector((x * RS, y * RS, 2.2)), 25, (1.0, 0.7, 0.45), 0.15)
    return L


def _mat(name, col, rough=0.4, metal=0.0, trans=0.0, ior=1.45, emit=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Transmission Weight'].default_value = trans
    b.inputs['IOR'].default_value = ior
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = estr
    return m


def _lathe(name, prof, segs=48, smooth=True):
    """revolve a (r, z) profile around Z into a closed mesh"""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        ring = [bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in [2 * math.pi * i / segs for i in range(segs)]] if r > 1e-5 else [bm.verts.new((0, 0, z))]
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1: continue
        if len(a) == 1:
            for i in range(segs): bm.faces.new((a[0], b[i], b[(i + 1) % segs]))
        elif len(b) == 1:
            for i in range(segs): bm.faces.new((a[i], b[0], a[(i + 1) % segs]))
        else:
            for i in range(segs): bm.faces.new((a[i], a[(i + 1) % segs], b[(i + 1) % segs], b[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(name, me); link(o); return o


def glass(at, name='glass', fill=0.72):
    """real water glass: 11.5 cm tall, 7.4 cm rim, 6 cm base, 2.5 mm walls, 9 mm thick base, + water with meniscus"""
    H, R1, R0, w, base = 0.115, 0.037, 0.030, 0.0025, 0.009
    prof = [(0, 0), (R0 - 0.002, 0), (R0, 0.002), (R0 + (R1 - R0) * 0.5, H * 0.5), (R1, H - 0.0012), (R1 - 0.0008, H),
            (R1 - w + 0.0004, H), (R1 - w, H - 0.0012), (R0 - w + (R1 - R0) * 0.5, H * 0.5), (R0 - w, base + 0.002), (R0 - w - 0.002, base), (0, base)]
    g = _lathe(name, prof)
    g.data.materials.append(_mat('glass_clear', (1, 1, 1), rough=0.0, trans=1.0, ior=1.5))
    wz = base + (H - base) * fill
    rz = lambda z: (R0 - w) + (R1 - R0) * z / H - 0.0003
    wprof = [(0, base + 0.0002), (rz(base) - 0.002, base + 0.0002), (rz(base), base + 0.002), (rz(wz - 0.002), wz - 0.002),
             (rz(wz) - 0.0008, wz), (rz(wz) - 0.004, wz - 0.0006), (0, wz - 0.0008)]
    wa = _lathe(name + '_water', wprof)
    wa.data.materials.append(_mat('water', (0.92, 0.97, 1.0), rough=0.0, trans=1.0, ior=1.33))
    wa.parent = g; g.location = at
    return g


def candle(at):
    """small glass votive with a white tea-light candle + flame"""
    holder = _lathe('votive', [(0, 0), (0.028, 0), (0.030, 0.003), (0.031, 0.055), (0.0285, 0.055), (0.0275, 0.006), (0, 0.006)])
    holder.data.materials.append(_mat('votive_glass', (1.0, 0.75, 0.5), rough=0.15, trans=0.9))
    wax = _lathe('wax', [(0, 0.006), (0.019, 0.006), (0.020, 0.008), (0.020, 0.024), (0.018, 0.0255), (0, 0.025)])
    wax.data.materials.append(_mat('wax', (0.95, 0.93, 0.88), rough=0.5))
    wick = _lathe('wick', [(0, 0.025), (0.0008, 0.025), (0.0008, 0.031), (0, 0.032)], segs=8)
    wick.data.materials.append(_mat('wick', (0.05, 0.04, 0.03)))
    flame = _lathe('flame', [(0, 0.029), (0.0035, 0.032), (0.0042, 0.036), (0.003, 0.041), (0.0012, 0.046), (0, 0.049)], segs=16)
    flame.data.materials.append(_mat('flame', (1, 0.7, 0.3), emit=(1.0, 0.62, 0.22), estr=25))
    for o in (wax, wick, flame): o.parent = holder
    holder.location = at
    return holder


def plate(at):
    p = _lathe('plate', [(0, 0), (0.07, 0), (0.09, 0.008), (0.13, 0.016), (0.135, 0.019), (0.128, 0.019), (0.088, 0.011), (0.07, 0.004), (0, 0.004)], segs=64)
    p.data.materials.append(_mat('porcelain', (0.95, 0.95, 0.93), rough=0.15)); p.location = at; return p


def table_top_z(x, y):
    """ray-cast down onto the restaurant to find the surface under (x, y)"""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    ok, loc, n, *_ = sc.ray_cast(dg, Vector((x, y, 1.5)), Vector((0, 0, -1)))
    return loc.z if ok else None


def bounds(objs):
    dg = bpy.context.evaluated_depsgraph_get(); lo = Vector((1e9,) * 3); hi = -lo
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        for v in me.vertices:
            w = o.matrix_world @ v.co; lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
        oe.to_mesh_clear()
    return lo, hi


def level_head(arm, frames, keep_yaw=0.0):
    """Upright rule (owner 2026-11-29): no sideways head tilt, head faces where the hips face
    (+ keep_yaw degrees, a small purposeful head turn). Corrects only CC_Base_Head, keyed per frame."""
    sc = bpy.context.scene; pb = arm.pose.bones['CC_Base_Head']
    W = arm.matrix_world
    for f in frames:
        sc.frame_set(f)
        P = lambda b: W @ arm.pose.bones[b].head
        e = (P('CC_Base_L_Eye') - P('CC_Base_R_Eye')).normalized()
        h = P('CC_Base_L_Thigh') - P('CC_Base_R_Thigh'); h.z = 0; h.normalize()
        from mathutils import Matrix
        want = Matrix.Rotation(math.radians(keep_yaw), 3, 'Z') @ h
        R = e.rotation_difference(want).to_matrix().to_4x4()
        Mw = W @ pb.matrix; piv = Mw.translation.copy()
        Mn = Matrix.Translation(piv) @ R @ Matrix.Translation(-piv) @ Mw
        pb.matrix = W.inverted() @ Mn
        bpy.context.view_layer.update()
        pb.keyframe_insert('rotation_quaternion', frame=f); pb.keyframe_insert('location', frame=f)
