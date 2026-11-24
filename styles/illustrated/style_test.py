"""Style test stills for the illustrated look (STYLE.md, bottom).

    python -I style_test.py <shot: closeup|street|night> <out.png> [scale=1.0]

shot 1 closeup : Cool Man close-up, worried, warm sunset light
shot 2 street  : Cool Man full body on a street (Old Apartment Building), sunset
shot 3 night   : Living Room at night, warm lamp + blue moonlight
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(REPO, 'mocap'), os.path.join(REPO, 'mocap', 'examples')]
import bpy, numpy as np
from mathutils import Vector
import mocap, scene_utils as su, npr

SHOT, OUT = sys.argv[-3], sys.argv[-2]
SCALE = float(sys.argv[-1])
A = os.path.join(REPO, 'assets')
RES = (int(720 * SCALE), int(1280 * SCALE))

su.clear()
npr.setup_render(RES)
scn = bpy.context.scene
CHAR = bpy.data.collections.new('CHAR'); scn.collection.children.link(CHAR)
BG = bpy.data.collections.new('BG'); scn.collection.children.link(BG)


def move_to(objs, coll):
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)


def import_set(path, scale, loc=(0, 0, 0), rot_z=0.0, drop=()):
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    piv = bpy.data.objects.new('set_root', None); scn.collection.objects.link(piv)
    for o in new:
        if o.parent is None:
            o.parent = piv
    piv.scale = (scale,) * 3
    piv.location = loc; piv.rotation_euler = (0, 0, math.radians(rot_z))
    for o in list(new):
        if o.type == 'MESH' and any(d in (o.data.materials[0].name if o.data.materials else '') for d in drop):
            new.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    move_to(new + [piv], BG)
    bpy.context.view_layer.update()
    return [o for o in new if o.type == 'MESH']


def smooth_upper_body(arm, sigma=1.6):
    """UPDATES 2026-11-24: no shaking - gaussian-filter the rotation curves of spine, neck,
    head, arms and hands (legs/hips untouched so planted feet stay planted)."""
    act = arm.animation_data.action if arm.animation_data else None
    if act is None:
        return
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    skip = ('Hips', 'UpLeg', 'Leg', 'Foot', 'Toe')
    for fc in act.fcurves:
        if 'rotation' not in fc.data_path or '"' not in fc.data_path:
            continue
        bone = fc.data_path.split('"')[1].split(':')[-1]
        if any(bone.startswith(sk) or ('Up' + sk) in bone or bone.startswith(('Left' + sk, 'Right' + sk)) for sk in skip):
            continue
        n = len(fc.keyframe_points)
        if n < 2 * r + 2:
            continue
        v = np.empty(n * 2); fc.keyframe_points.foreach_get('co', v); v = v.reshape(-1, 2)
        y = np.convolve(np.pad(v[:, 1], r, mode='edge'), k, mode='valid')
        v[:, 1] = y
        fc.keyframe_points.foreach_set('co', v.ravel()); fc.update()


def import_cool_man(at, heading, clip, t0, t1, pick, floor_z=0.0, obstacles=(), head_pitch=0.0, head_turn=0.0):
    root, arm, meshes = su.import_character(os.path.join(A, 'characters/cool_man/scene.gltf'), 1.8,
                                            at=(at[0], at[1], floor_z))
    allnew = [arm] + list(arm.children_recursive)
    r = arm
    while r.parent:
        r = r.parent; allnew.append(r)
    for o in list(bpy.data.objects):        # glTF bone-display spheres
        if o.type == 'MESH' and o not in meshes and o.name.startswith('Icosphere'):
            bpy.data.objects.remove(o, do_unlink=True)
    move_to(set(allnew) - {None}, CHAR)
    seq = mocap.Sequence(30)
    if isinstance(clip, (list, tuple)):        # [(clip, start, end, blend), ...]
        for c, a, b, bl in clip:
            seq.add(c, start=a, end=b, blend=bl)
    else:
        seq.add(clip, start=t0, end=t1)
    res = mocap.apply(arm, seq, start_frame=1, at=at, heading=heading, floor_z=floor_z)
    smooth_upper_body(arm)
    f = 1 + int(round(pick * 30))
    # put the hips exactly at `at` on the picked frame (moves the whole character)
    scn.frame_set(f); bpy.context.view_layer.update()
    pbh = next(b for b in arm.pose.bones if b.name.split(':')[-1].startswith('Hips'))
    hw = arm.matrix_world @ pbh.head
    top = arm
    while top.parent:
        top = top.parent
    top.location.x += at[0] - hw.x; top.location.y += at[1] - hw.y
    bpy.context.view_layer.update()
    if head_pitch or head_turn:      # small head turn on top of the mocap (allowed by CLAUDE.md 11)
        from mathutils import Quaternion
        for bn, k in (('Neck', 0.4), ('Head', 0.6)):
            b = next(x for x in arm.pose.bones if x.name.split(':')[-1].startswith(bn + '_') or x.name.split(':')[-1] == bn)
            q = Quaternion((1, 0, 0), math.radians(head_pitch * k)) @ Quaternion((0, 1, 0), math.radians(head_turn * k))
            for fr in range(res.frames[0], res.frames[1] + 1):
                scn.frame_set(fr)
                b.rotation_quaternion = b.rotation_quaternion @ q
                b.keyframe_insert('rotation_quaternion', frame=fr)
    rep = mocap.check(arm, res, obstacles=list(obstacles), every=1, verbose=False)
    print('MOCAP CHECK', SHOT, {k: v for k, v in rep.items() if k != 'frames'})
    scn.frame_set(f)                          # check() leaves the timeline elsewhere
    bpy.context.view_layer.update()
    pb = {b.name.split(':')[-1].rsplit('_', 1)[0]: b for b in arm.pose.bones}
    W = arm.matrix_world
    head = W @ pb['Head'].head
    l, r = W @ pb['LeftArm'].head, W @ pb['RightArm'].head
    fwd = (l - r).cross(Vector((0, 0, 1))); fwd.z = 0; fwd.normalize()
    def lowest():
        dg = bpy.context.evaluated_depsgraph_get()
        return min((o.matrix_world @ v.co).z for o in meshes for v in o.evaluated_get(dg).to_mesh().vertices)
    dz = floor_z - lowest()                    # soles exactly on the floor
    top.location.z += dz
    bpy.context.view_layer.update()
    print('FLOOR', round(floor_z, 4), 'snap cm', round(dz * 100, 2), 'sole z', round(lowest(), 4))
    print('HEAD', tuple(round(v, 2) for v in head), 'FWD', tuple(round(v, 2) for v in fwd), 'frame', f)
    return arm, meshes, head, fwd, f


def camera(loc, target, lens, roll=0.0):
    cam = bpy.data.cameras.new('cam'); cam.lens = lens   # AUTO fit: 36 mm across the long (vertical) side
    cam.clip_start = 0.05; cam.clip_end = 500
    co = bpy.data.objects.new('cam', cam); scn.collection.objects.link(co); scn.camera = co
    co.location = loc
    d = Vector(target) - Vector(loc)
    co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    co.rotation_euler.rotate_axis('Z', math.radians(roll))
    return co


def sun(direction, color, strength, angle_deg=0.6, shadow=True, name='sun'):
    l = bpy.data.lights.new(name, 'SUN'); l.color = color; l.energy = strength
    l.angle = math.radians(angle_deg); l.use_shadow = shadow
    o = bpy.data.objects.new(name, l); scn.collection.objects.link(o)
    o.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler()
    return o


SKIN = npr.hexcol('E9A08F')
CHAR_OV = {
    'Skin': dict(flat=SKIN, tex_keep=1.0),
    'Body': dict(flat=SKIN, tex_keep=0.0),
    'Eye': dict(tex_keep=1.0, hatch=0.0),
    'Teeth': dict(tex_keep=0.0, hatch=0.0),
    'Hair': dict(flat=npr.hexcol('E8B64A'), tex_keep=0.0),            # blond (reference palette)
    'Outfit_Top': dict(tex_keep=0.8),
    'Outfit_Bottom': dict(flat=npr.hexcol('3E5C9A'), tex_keep=0.3),  # blue trousers
}

if SHOT in ('closeup', 'street', 'walk'):
    # ---------------- sunset street
    look = npr.Look(shadow=(.50, .50, .78), mid=(.92, .80, .80), light=(1.06, .98, .92),
                    t1=0.30, t2=1.05, hue=0.55, hatch_t1=0.30, hatch_t2=0.16, hatch_lines=150,
                    haze=npr.hexcol('F2A27A'), haze_near=10, haze_far=70, haze_max=0.5)
    bg_objs = import_set(os.path.join(A, 'buildings/old_apartment_building/Old_Apartment_Building.usdz'), 0.043)
    # more copies of the same building down the block and behind it (street depth)
    APT = os.path.join(A, 'buildings/old_apartment_building/Old_Apartment_Building.usdz')
    bg_objs += import_set(APT, 0.043, loc=(21.5, 0, 0), drop=('Ground',))
    bg_objs += import_set(APT, 0.043, loc=(12, 24, 0), rot_z=90, drop=('Ground',))
    bg_objs += import_set(APT, 0.043, loc=(36, 14, 0), rot_z=90, drop=('Ground',))
    # wide street ground around the building's own lot
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -0.01))
    gnd = bpy.context.object; gnd.name = 'street'
    gm = bpy.data.materials.new('street_asphalt'); gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*npr.hexcol('8C6F68'), 1)
    gnd.data.materials.append(gm); move_to([gnd], BG); bg_objs.append(gnd)
    bpy.context.view_layer.update()
    def ground_z(x, y):
        hit, loc, *_ = scn.ray_cast(bpy.context.view_layer.depsgraph, Vector((x, y, 20)), Vector((0, 0, -1)))
        return loc.z if hit else 0.0
    if SHOT == 'closeup':
        arm, meshes, head, fwd, f = import_cool_man((1.2, -7.8), 20, 'scared', 31.4, 33.4, 0.7, floor_z=ground_z(1.2, -7.8),
                                                   head_pitch=30, head_turn=-10)
    elif SHOT == 'walk':      # 6 s test clip: walks along the sidewalk past the corner
        arm, meshes, head, fwd, f = import_cool_man((12.5, -7.0), 0, [('walk_basic', 0.45, 3.9, 0.3),
                                                                         ('idle_still', 0.9, 4.0, 0.5)], 0, 0, 0.0,
                                                   floor_z=ground_z(12.5, -7.0))
        NF = 180
        hb = next(b for b in arm.pose.bones if b.name.split(':')[-1].startswith('Hips'))
        H = []
        for fr in range(1, NF + 1):
            scn.frame_set(fr); H.append(np.array(arm.matrix_world @ hb.head))
        H = np.array(H)
        fwd = Vector((*(H[-1, :2] - H[0, :2]), 0)).normalized()
        print('WALK from', H[0].round(2), 'to', H[-1].round(2), 'fwd', tuple(round(v, 2) for v in fwd))
    else:
        arm, meshes, head, fwd, f = import_cool_man((6.3, -7.6), 10, 'idle_still', 1.8, 3.6, 0.6,
                                                   floor_z=ground_z(6.3, -7.6))
    npr.toonify_objects(meshes + [o for o in CHAR.objects if o.type == 'MESH'], look, 'char', CHAR_OV, tag='A')
    npr.toonify_objects(bg_objs, look, 'bg', {'glass': dict(flat=npr.hexcol('3A4A7A'), tex_keep=0.2),
                                              'Material': dict(flat=npr.hexcol('C98063'), tex_keep=0.5),
                                              'Ground': dict(flat=npr.hexcol('B9A27E'), tex_keep=0.4)},
                        tag='A', tex_keep=0.35, hatch=0.6)
    npr.world_gradient(top=npr.hexcol('6C86C9'), horizon=npr.hexcol('F5A06E'),
                       ambient=npr.hexcol('5468B8'), ambient_strength=0.9, horizon_y=0.35, soft=0.5)
    # low warm sunset key from front-left, warm rim from behind-right
    side = Vector((fwd.y, -fwd.x, 0))
    ks = {'closeup': 2.2, 'walk': -0.9}.get(SHOT, 0.9)   # walk: sun from the street side, not from behind the building
    sun(-(fwd * 1.0 + side * ks + Vector((0, 0, 0.32))), (1.0, 0.56, 0.30), 4.2, name='key')
    sun(-(-fwd * 1.0 - side * 0.6 + Vector((0, 0, 0.5))), (1.0, 0.80, 0.55), 2.2, shadow=False, name='rim')
    if SHOT == 'walk':   # soft warm fill from the camera side so he never drops into the darkest tone
        sun(-(fwd * 1.0 - side * 0.5 + Vector((0, 0, 0.15))), (1.0, 0.75, 0.6), 1.2, shadow=False, name='fill')
    if SHOT == 'closeup':
        tgt = head + Vector((0, 0, -0.06))
        tgt = head + Vector((0, 0, -0.16))
        camera(tgt + fwd * 0.95 + side * 0.75 + Vector((0, 0, 0.02)), tgt, 50, roll=-5)
    elif SHOT == 'walk':
        # front retreat (CLAUDE.md 13.3 #2): camera backs away in front of him, low, from the
        # street side, easing in from 3.6 m to 2.7 m; path smoothed so it never shakes
        scn.frame_start, scn.frame_end = 1, NF
        k = np.exp(-0.5 * (np.arange(-30, 31) / 12.0) ** 2); k /= k.sum()
        Hp = np.pad(H, ((30, 30), (0, 0)), mode='edge')
        Hs = np.stack([np.convolve(Hp[:, i], k, mode='valid') for i in range(3)], 1)
        co = camera((0, 0, 0), (1, 0, 0), 30)
        for i, fr in enumerate(range(1, NF + 1)):
            t = i / (NF - 1); e = 1 - (1 - t) ** 2          # starts moving, lands soft
            d = 3.6 - 0.9 * e
            hp = Vector(Hs[i]); hp.z = H[0][2]
            tg = hp + Vector((0, 0, 0.32)) + fwd * 0.2
            loc = hp + fwd * d - side * (1.25 + 0.25 * e) + Vector((0, 0, -0.05))
            co.location = loc
            co.rotation_euler = (tg - loc).to_track_quat('-Z', 'Y').to_euler()
            co.keyframe_insert('location', frame=fr); co.keyframe_insert('rotation_euler', frame=fr)
        scn.frame_set(1)
    else:
        tgt = head * 0.5 + Vector((head.x, head.y, 0.95)) * 0.5
        camera(tgt + fwd * 2.0 + side * 2.0 + Vector((0, 0, -0.35)), tgt + Vector((0, 0, 0.35)), 26)
    npr.line_art(CHAR, 'ink_char', thickness=5, crease_deg=135)
    npr.line_art(BG, 'ink_bg', thickness=3, color=(0.10, 0.07, 0.16), opacity=0.85, crease_deg=120,
                 intersection=False)

elif SHOT == 'night':
    look = npr.Look(shadow=(.42, .46, .85), mid=(.80, .72, .85), light=(1.10, .98, .88),
                    t1=0.07, t2=0.34, hue=0.75, hatch_t1=0.07, hatch_t2=0.035, hatch_lines=150,
                    haze=npr.hexcol('1D2550'), haze_near=4, haze_far=14, haze_max=0.35)
    bg_objs = import_set(os.path.join(A, 'buildings/living_room/Living_Room.usdz'), 0.01)
    floor_z = 0.02
    obst = [o for o in bg_objs if o.name in ('Object_12', 'Object_20', 'Object_30', 'Object_7', 'Object_13')]
    arm, meshes, head, fwd, f = import_cool_man((3.4, -2.3), 0, 'idle_still', 1.8, 3.6, 0.6,
                                               floor_z=floor_z, obstacles=obst)
    # the posters on the brick wall show real film titles -> plain painted panels
    ov = {'lambert28': dict(flat=npr.hexcol('B5523B'), tex_keep=0),
          'lambert29': dict(flat=npr.hexcol('3F6FA8'), tex_keep=0),
          'lambert30': dict(flat=npr.hexcol('D9A441'), tex_keep=0),
          'lambert31': dict(flat=npr.hexcol('6E8F5A'), tex_keep=0)}
    npr.toonify_objects(meshes + [o for o in CHAR.objects if o.type == 'MESH'], look, 'char', CHAR_OV, tag='N')
    npr.toonify_objects(bg_objs, look, 'bg', ov, tag='N', tex_keep=0.4, hatch=0.8, lift=0.95, sat=1.3)
    # lamp shade glows warm
    shade = bpy.data.objects['Object_8']
    sm = shade.material_slots[0].material
    nt = sm.node_tree
    em = next(n for n in nt.nodes if n.type == 'EMISSION')
    for l in list(em.inputs['Color'].links):
        nt.links.remove(l)
    em.inputs['Color'].default_value = (*npr.hexcol('FFD08A'), 1)
    shade.visible_shadow = False
    npr.world_gradient(top=npr.hexcol('0E1433'), horizon=npr.hexcol('27336B'),
                       ambient=npr.hexcol('1B2A66'), ambient_strength=0.55, horizon_y=0.5, soft=0.5)
    # warm lamp bulb
    lb = bpy.data.lights.new('lamp', 'POINT'); lb.color = (1.0, 0.62, 0.32); lb.energy = 260
    lb.shadow_soft_size = 0.05
    lo = bpy.data.objects.new('lamp', lb); scn.collection.objects.link(lo); lo.location = (0.045, -1.24, 1.12)
    # cool moonlight through the balcony side
    sun((0.55, 0.75, -0.45), (0.45, 0.55, 1.0), 0.5, name='moon')
    # rim behind the character (blue)
    sun((0.3, -0.9, -0.3), (0.55, 0.65, 1.0), 0.8, shadow=False, name='rim')
    tgt = Vector((2.4, -1.6, 1.05))
    camera((3.9, -4.0, 1.45), tgt, 24, roll=0)
    npr.line_art(CHAR, 'ink_char', thickness=5, crease_deg=135)
    npr.line_art(BG, 'ink_bg', thickness=3, color=(0.03, 0.03, 0.08), opacity=0.9, crease_deg=125,
                 intersection=False)

if SHOT == 'walk':           # OUT = folder for frames
    os.makedirs(OUT, exist_ok=True)
    for fr in range(scn.frame_start, scn.frame_end + 1):
        scn.frame_set(fr)
        raw = os.path.join(OUT, f'raw_{fr:04d}.png')
        scn.render.filepath = raw
        bpy.ops.render.render(write_still=True)
        npr.paper_post(raw, os.path.join(OUT, f'f_{fr:04d}.png'))
        os.remove(raw)
else:
    raw = OUT.replace('.png', '_raw.png')
    scn.render.filepath = raw
    bpy.ops.render.render(write_still=True)
    npr.paper_post(raw, OUT)
print('WROTE', OUT)
