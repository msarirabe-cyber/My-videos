"""Scene building blocks shared by all shots of the gator short."""
import bpy, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
import mocap
from mocap import target_fk, arm_ik, write_action, rot_axis, swing, smooth

FPS = 30
SHOTS = {1: (1, 30), 2: (31, 75), 3: (76, 120), 4: (121, 166), 5: (167, 213), 6: (214, 264), 7: (265, 317),
         8: (318, 363), 9: (364, 408), 10: (409, 459), 11: (460, 507), 12: (508, 552), 13: (553, 624)}

def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3

def smoothstep(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)

def lerp(a, b, t):
    return a + (b - a) * t

def V(*a):
    return Vector(a)

# ------------------------------------------------------------------ world / light
def daylight(sun_energy=4.5, sun_rot=(math.radians(38), 0, math.radians(-35)), hdri='kloofendal_48d_partly_cloudy_puresky', strength=1.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('sky'); w.use_nodes = True; nt = w.node_tree
    t = nt.nodes.new('ShaderNodeTexEnvironment'); t.image = bpy.data.images.load(TEX + '/hdri/%s.hdr' % hdri)
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(110))
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
    nt.links.new(t.outputs['Color'], nt.nodes['Background'].inputs['Color'])
    nt.nodes['Background'].inputs['Strength'].default_value = strength
    sc.world = w
    sun = bpy.data.objects.new('SUN', bpy.data.lights.new('SUN', 'SUN'))
    sun.data.energy = sun_energy; sun.data.angle = math.radians(1.5); sun.data.color = (1.0, 0.96, 0.9)
    sun.rotation_euler = sun_rot
    sc.collection.objects.link(sun)
    return sun

def area(name, loc, target, energy, size=1.0, color=(1, 0.97, 0.92)):
    l = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA'))
    l.data.energy = energy; l.data.size = size; l.data.color = color
    l.location = loc; l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(l)
    return l

# ------------------------------------------------------------------ camera
def camera(fn, f0, f1, name='CAM'):
    """fn(frame)-> (pos, target, lens[, roll_deg]); keyed every frame"""
    sc = bpy.context.scene
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name)); sc.collection.objects.link(cam)
    cam.data.sensor_width = 36; cam.data.clip_start = 0.03; cam.data.clip_end = 400
    sc.camera = cam
    prev = None
    for f in range(f0, f1 + 1):
        r = fn(f)
        p, t, lens = Vector(r[0]), Vector(r[1]), r[2]
        roll = r[3] if len(r) > 3 else 0.0
        q = (t - p).to_track_quat('-Z', 'Y')
        if roll:
            q = q @ Euler((0, 0, math.radians(roll))).to_quaternion()
        e = q.to_euler('XYZ', prev) if prev else q.to_euler('XYZ')
        prev = e
        cam.location = p; cam.rotation_euler = e; cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('lens', frame=f)
    return cam

def shot_t(f, shot):
    f0, f1 = SHOTS[shot]
    return (f - f0) / max(f1 - f0, 1)

# ------------------------------------------------------------------ assets
def load(name, root):
    o, objs = append_root(BUILD + '/%s.blend' % name, root)
    return o, objs

CS = 1.10          # the sedan is shown 10% bigger (a big 70s land yacht) so the driver's head clears the roof
IDIOT_SCALE = 0.95

def load_car():
    root, objs = load('car', 'CAR')
    root.scale = (CS, CS, CS)
    bpy.context.view_layer.update()
    # split the 4 wheels so they can spin
    wh = [o for o in objs if o.type == 'MESH' and 'Wheels' in o.name][0]
    bpy.ops.object.select_all(action='DESELECT'); wh.select_set(True); bpy.context.view_layer.objects.active = wh
    bpy.ops.mesh.separate(type='LOOSE')
    parts = [o for o in bpy.context.selected_objects]
    groups = {}
    for p in parts:
        c = sum((p.matrix_world @ v.co for v in p.data.vertices), Vector()) / len(p.data.vertices)
        groups.setdefault((c.x > 0, c.y > 0), []).append(p)
    wheels = []
    for k, ps in groups.items():
        bpy.ops.object.select_all(action='DESELECT')
        for p in ps: p.select_set(True)
        bpy.context.view_layer.objects.active = ps[0]
        if len(ps) > 1: bpy.ops.object.join()
        w = bpy.context.view_layer.objects.active
        mn, mx = bounds([w]); c = (mn + mx) / 2
        w.data.transform(Matrix.Translation(-(w.matrix_world.inverted() @ c)))
        w.location = c
        w.parent = root; w.matrix_parent_inverse = root.matrix_world.inverted()
        w.name = 'WHEEL_%d%d' % k; wheels.append(w)
    return root, objs, wheels

def drive_path(root, wheels, f0, f1, pos_fn, heading_fn):
    """pos_fn(f)->(x,y) heading_fn(f)->deg (0 = car front towards -Y); keys root + wheel spin"""
    dist = 0.0; prev = None
    for f in range(f0, f1 + 1):
        x, y = pos_fn(f); h = heading_fn(f)
        root.location = (x, y, 0); root.rotation_euler = (0, 0, math.radians(h))
        root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_euler', frame=f)
        if prev: dist += math.hypot(x - prev[0], y - prev[1])
        prev = (x, y)
        for w in wheels:
            w.rotation_euler = (dist / 0.36, 0, 0)       # wheel radius ~0.36 m, axle along local X
            w.keyframe_insert('rotation_euler', frame=f)
    for fc in root.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'

# ------------------------------------------------------------------ characters / mocap helpers
def char(name, root_name):
    root, objs = load(name, root_name)
    if name == 'idiot':
        root.scale = (IDIOT_SCALE,) * 3
        bpy.context.view_layer.update()
    arm = [o for o in objs if o.type == 'ARMATURE'][0]
    return root, arm, objs

def rewrite(res):
    write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)

def P_of(res):
    return target_fk(res.T, res.M, res.hips)

def bone_rot(res, bone, axis_fn, ang, include_children=True):
    """rotate canonical `bone` (and its children) by ang[F] radians about axis_fn(P)->[F,3] (world), pivot = bone head"""
    T = res.T; ib = T.j(bone) if T.j(bone) is not None else T.bi.get(bone)
    P = P_of(res)
    ax = axis_fn(P)
    R = rot_axis(ax, ang)
    desc = {ib}
    if include_children:
        for i in T.order:
            if T.parent[i] in desc: desc.add(i)
    for i in desc:
        res.M[:, i] = R @ res.M[:, i]

def side_axis(T):
    return lambda P: P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]

def up_axis(F):
    return lambda P: np.tile([0, 0, 1.0], (F, 1))

def hand_ik(res, side, target, weight):
    """blend the wrist towards target[F,3] by weight[F] (0..1) with arm IK"""
    P = P_of(res)
    cur = P[:, res.T.map[side + 'Hand']]
    tgt = cur + (np.asarray(target) - cur) * np.asarray(weight)[:, None]
    res.M = arm_ik(res.T, res.M, res.hips, side, tgt, P)

def hand_orient(res, side, want_fn, weight):
    """swing the hand so its palm normal -> want_fn(P)[F,3], blended by weight"""
    T = res.T
    P = P_of(res)
    ih = T.map[side + 'Hand']
    pal = palm_normal(T, P, side)
    want = want_fn(P)
    F = len(res.M)
    for f in range(F):
        w = weight[f]
        if w <= 1e-4: continue
        R = swing(pal[f][None], want[f][None])[0]
        ang = math.acos(max(-1, min(1, (np.trace(R) - 1) / 2)))
        axis = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
        if np.linalg.norm(axis) < 1e-8: continue
        Rw = rot_axis(axis[None] / np.linalg.norm(axis), np.array([ang * w]))[0]
        desc = {ih}
        for i in T.order:
            if T.parent[i] in desc: desc.add(i)
        for i in desc:
            res.M[f, i] = Rw @ res.M[f, i]

def finger_bones(T, side):
    out = {}
    for fing in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky'):
        chain = []
        for k in (1, 2, 3):
            nm = [n for n in T.bnames if ('%sHand%s%d' % (side, fing, k)) in n]
            if nm: chain.append(T.bi[nm[0]])
        out[fing] = chain
    return out

def palm_normal(T, P, side):
    fb = finger_bones(T, side)
    h = P[:, T.map[side + 'Hand']]
    a = P[:, fb['Index'][0]] - h; b = P[:, fb['Pinky'][0]] - h
    n = np.cross(a, b) if side == 'Right' else np.cross(b, a)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)

def curl(res, side, amount, fingers=('Index', 'Middle', 'Ring', 'Pinky'), thumb=None, sign=-1.0):
    """curl finger joints toward the palm by amount[F] radians per joint"""
    T = res.T
    fb = finger_bones(T, side)
    P = P_of(res)
    h = P[:, T.map[side + 'Hand']]
    across = P[:, fb['Index'][0]] - P[:, fb['Pinky'][0]]
    across /= np.linalg.norm(across, axis=1, keepdims=True)
    amount = np.asarray(amount)
    for fing in fingers:
        for j, ib in enumerate(fb[fing]):
            R = rot_axis(across * (1 if side == 'Left' else -1) * sign, amount * (0.8 + 0.1 * j))
            desc = {ib}
            for i in T.order:
                if T.parent[i] in desc: desc.add(i)
            for i in desc:
                res.M[:, i] = R @ res.M[:, i]
    if thumb is not None and fb['Thumb']:
        for ib in fb['Thumb'][1:]:
            R = rot_axis(across * (1 if side == 'Left' else -1) * sign, np.asarray(thumb))
            desc = {ib}
            for i in T.order:
                if T.parent[i] in desc: desc.add(i)
            for i in desc:
                res.M[:, i] = R @ res.M[:, i]

def ramp(F, a, b, c=None, d=None):
    """weight over local frames: 0 before a, ramps to 1 at b, stays, ramps down c->d"""
    w = np.zeros(F)
    for i in range(F):
        x = 1.0
        if i < a: x = 0.0
        elif i < b: x = smoothstep((i - a) / max(b - a, 1))
        if c is not None:
            if i >= d: x = 0.0
            elif i >= c: x = min(x, 1 - smoothstep((i - c) / max(d - c, 1)))
        w[i] = x
    return w

def mats_emission(obj_names_contains, strength_fn, f0, f1):
    pass

# ------------------------------------------------------------------ render
def setup_render(f0, f1, res=(720, 1280), samples=24, out=None):
    render_settings(res, samples)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = f0, f1
    if out:
        sc.render.filepath = out

# ------------------------------------------------------------------ driver in the sedan (car-local coordinates, car front = -Y)
WHEEL_C = np.array([0.40, -0.415, 0.825])
WHEEL_N = np.array([0.0, 0.89, 0.46]); WHEEL_N = WHEEL_N / np.linalg.norm(WHEEL_N)
WHEEL_U = np.array([0.0, -0.46, 0.89])           # towards 12 o'clock
WHEEL_R = 0.225
def rim_point(clock):
    """clock hour on the wheel (12 = top); driver's right = -X; car-world coords (car at origin, scaled CS)"""
    a = math.radians(clock * 30)
    right = np.array([-1.0, 0, 0])
    return CS * (WHEEL_C + WHEEL_R * (math.sin(a) * right + math.cos(a) * WHEEL_U))

def seat_driver(arm, dur, clip=('get_up_from_chair', 0.45, 2.7, 0.55), start_frame=1, hands_on_wheel=None):
    """seated driver; returns res. hands_on_wheel: weight array or None (=1 all)"""
    seq = mocap.Sequence(); seq.add(clip[0], clip[1], clip[2], speed=clip[3])
    while len(seq.items) and sum((i['end'] - i['start']) / i['speed'] for i in seq.items) < dur + 0.2:
        seq.add(clip[0], clip[1], clip[2], speed=clip[3], blend=0.5)
    res = mocap.apply(arm, seq, start_frame=start_frame, at=(0.40 * CS, -0.03 * CS), heading=0, floor_z=0.365 * CS, plant_feet=False)
    F = len(res.M)
    P = P_of(res); T = res.T
    # hips onto the cushion
    res.hips = res.hips + (np.array([0.40 * CS, -0.17 * CS, 0.555 * CS + 0.075]) - res.hips.mean(0))
    # lean the chest a little towards the wheel
    sh0 = P_of(res)[:, T.map['LeftArm'], 1].mean()
    bone_rot(res, 'Spine', side_axis(T), np.full(F, math.radians(20)))
    if P_of(res)[:, T.map['LeftArm'], 1].mean() > sh0:      # leaned the wrong way: flip
        bone_rot(res, 'Spine', side_axis(T), np.full(F, math.radians(-40)))
        lean = -1
    else:
        lean = 1
    bone_rot(res, 'Neck', side_axis(T), np.full(F, math.radians(-16 * lean)))
    # feet on the car floor, forward under the dash
    for s, x in (('Left', 0.52), ('Right', 0.28)):
        tgt = np.tile([x * CS, -0.78 * CS, 0.365 * CS + 0.085], (F, 1))
        res.M = mocap.leg_ik(T, res.M, res.hips, s, tgt, P_of(res))
    if hands_on_wheel is None:
        wheel_hands(res, np.ones(F))
    elif not np.isscalar(hands_on_wheel):
        wheel_hands(res, np.asarray(hands_on_wheel)[:F])
    rewrite(res)
    return res

def nrm(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)

def hand_frame(T, P, side):
    fb = finger_bones(T, side)
    h = P[:, T.map[side + 'Hand']]
    d = P[:, fb['Middle'][0]] - h; d /= np.linalg.norm(d, axis=1, keepdims=True)
    p = palm_normal(T, P, side)
    p = p - (p * d).sum(1, keepdims=True) * d; p /= np.linalg.norm(p, axis=1, keepdims=True)
    return d, p

def hand_align(res, side, d_want, p_want, w):
    """rotate hand (+fingers) so finger direction -> d_want[F,3], palm normal -> p_want[F,3]; blended by w"""
    from scipy.spatial.transform import Rotation as Rot, Slerp
    T = res.T; P = P_of(res)
    d, p = hand_frame(T, P, side)
    ih = T.map[side + 'Hand']
    desc = {ih}
    for i in T.order:
        if T.parent[i] in desc: desc.add(i)
    for f in range(len(res.M)):
        if w[f] <= 1e-4: continue
        dw = nrm(d_want[f]); pw = np.asarray(p_want[f], float); pw = nrm(pw - pw.dot(dw) * dw)
        A = np.stack([d[f], p[f], np.cross(d[f], p[f])], 1)
        B = np.stack([dw, pw, np.cross(dw, pw)], 1)
        R = B @ A.T
        r = Rot.from_matrix(R)
        Rw = (Rot.from_rotvec(r.as_rotvec() * w[f])).as_matrix()
        for i in desc:
            res.M[f, i] = Rw @ res.M[f, i]

def wheel_hands(res, w, curl_amt=1.25):
    F = len(res.M)
    for side, clock in (('Left', 10), ('Right', 2)):
        g = rim_point(clock)
        radial = nrm(g - WHEEL_C)
        d_w = nrm(-WHEEL_N * 0.55 + WHEEL_U * 0.35 - radial * 0.25)      # fingers forward over the rim
        p_w = nrm(-radial)                                               # palm faces the wheel centre
        p_w = nrm(p_w - p_w.dot(d_w) * d_w)
        wrist = g - p_w * 0.03 - d_w * 0.075
        hand_ik(res, side, np.tile(wrist, (F, 1)), w)
        hand_align(res, side, np.tile(d_w, (F, 1)), np.tile(p_w, (F, 1)), w)
        curl(res, side, w * curl_amt, thumb=w * 0.6)

def limit_arm_raise(res, max_deg=55.0, sides=('Left', 'Right')):
    """keep the upper arms below max_deg from hanging straight down (no T-pose looking arms)"""
    T = res.T
    for side in sides:
        ia = T.map[side + 'Arm']; ie = T.map[side + 'ForeArm']
        P = P_of(res)
        d = P[:, ie] - P[:, ia]; d /= np.linalg.norm(d, axis=1, keepdims=True)
        down = np.array([0, 0, -1.0])
        ang = np.arccos(np.clip(d @ down, -1, 1))
        over = np.maximum(0.0, ang - math.radians(max_deg))
        over = smooth(over, 2.0)
        ax = np.cross(d, down); ax /= (np.linalg.norm(ax, axis=1, keepdims=True) + 1e-9)
        R = rot_axis(ax, over)
        desc = {ia}
        for i in T.order:
            if T.parent[i] in desc: desc.add(i)
        for i in desc:
            res.M[:, i] = R @ res.M[:, i]

def seat_person(arm, at, heading, seat_top, floor_z, start_frame, dur, t0=0.45, speed=0.5, back=0.0, foot_fwd=0.48, foot_w=0.11):
    """seated idle (CMU get_up_from_chair, seated part) on a seat whose top is seat_top.
    at = seat centre (x, y); heading as mocap (0 = facing -Y)."""
    seq = mocap.Sequence()
    seg = (t0, 2.7)
    tot = 0.0
    while tot < dur + 0.3:
        seq.add('get_up_from_chair', seg[0], seg[1], speed=speed, blend=0.5)
        tot += (seg[1] - seg[0]) / speed
    res = mocap.apply(arm, seq, start_frame=start_frame, at=at, heading=heading, floor_z=floor_z, plant_feet=False)
    F = len(res.M); T = res.T
    h = math.radians(heading)
    fwd = np.array([math.sin(h), -math.cos(h), 0.0])
    left = np.array([-fwd[1], fwd[0], 0.0])
    tgt = np.array([at[0], at[1], seat_top + 0.085]) - fwd * back
    res.hips = res.hips + (tgt - res.hips.mean(0))
    P = P_of(res)
    for s, sg in (('Left', 1), ('Right', -1)):
        hip = P[:, T.map[s + 'UpLeg']].mean(0)
        ft = np.array([hip[0], hip[1], floor_z + 0.08]) + fwd * foot_fwd + left * sg * 0.02
        res.M = mocap.leg_ik(T, res.M, res.hips, s, np.tile(ft, (F, 1)), P_of(res))
    rewrite(res)
    return res

def seat_top_at(x, y, z_from=2.0):
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, n, i, o, m = bpy.context.scene.ray_cast(dg, Vector((x, y, z_from)), Vector((0, 0, -1)))
    return loc.z if hit else 0.0
