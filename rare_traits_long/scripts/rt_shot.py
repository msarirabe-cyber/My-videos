"""rare_traits_long - the 12 new shots of the long video (16:9). One continuous camera inside each shot: close on what the
voice names, then, as the "1 in N" number rises out of the paving, a smooth pull back that shows that many people.
   blender: python rt_shot.py -- <key> <out_dir> [W H SAMP]
   env LIST=1,40,90   render only these frames        FORCE=1  re-render existing files
Shot keys and timing come from rare_traits_long/timeline.json (rt_timeline.py). Frames are <key>_0001.png ... at 24 fps.
Everyone moves with mocap (the extras too: animated copies, each person a different idle take); no boxy models built in
code: the props are the downloaded ones (rt_props.py); only effects (marker strokes, the blood bag, the gold drop, the
coloured light orbs) are made here."""
import bpy, sys, os, math, time, random, json
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'rare_traits_long/scripts', REPO + 'blue_eyes_short/scripts', REPO + 'one_in_a_million_short/scripts',
                REPO + 'walmart_short/scripts', REPO + 'mocap']
import om_common as C, be_set, be_cam, mocap, rt_cast, rt_props, rt_numbers as NUM
import om_crowd as CR
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index('--') + 1:]
KEY, OUT = a[0], a[1]
W, H, SAMP = (int(a[2]), int(a[3]), int(a[4])) if len(a) > 4 else (960, 540, 12)
os.makedirs(OUT, exist_ok=True)
SEG = next(s for s in json.load(open(REPO + 'rare_traits_long/timeline.json')) if s['key'] == KEY)
DUR = SEG['t1'] - SEG['t0']; NF = int(round(DUR * 24))
ONE = (SEG['one'] - SEG['t0']) if SEG['one'] else DUR * 0.62
FPS = 24


def F(t): return int(round(t * FPS)) + 1


t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
cam = C.render_setup(W, H, SAMP); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, NF
cam.data.clip_end = 6000
be_set.build((0, -5))
import be_scene
print('SET', KEY, 'frames', NF, 'one', round(ONE, 2), round(time.time() - t0, 1), flush=True)
HOOKS = []                     # per-frame callables, run before each render
HEROES = []                    # (name, arm, meshes, mocap result) of every person() for the scan
EXTRAS = []                    # crowd instances (any standing where the low camera flies is removed)


def B(arm, name):
    """a bone by its plain name, whatever the rig's prefix (mixamorig:, CC_Base_)"""
    for b in arm.pose.bones:
        if b.name == name or b.name.endswith(':' + name) or b.name.endswith('_' + name): return b
    raise KeyError(name)


def bone_world(arm, name, tail=False):
    b = B(arm, name)
    return arm.matrix_world @ (b.tail if tail else b.head)


def top_of(arm):
    t = arm
    while t.parent is not None: t = t.parent
    return t


def upright(arm, heading, amount=0.9):
    """no sideways lean of the head (CLAUDE: upright posture): per frame, turn the neck about the facing axis so the
    head's up line stands vertical seen from the front (nodding forward/back is kept)"""
    nk = next((b for b in arm.pose.bones if b.name.split(':')[-1] in ('Neck', 'CC_Base_NeckTwist01')), None)
    hd = next((b for b in arm.pose.bones if b.name.split(':')[-1] in ('Head', 'CC_Base_Head')), None)
    if not nk or not hd: return
    h = math.radians(heading); Fw = Vector((math.sin(h), -math.cos(h), 0)); Z = Vector((0, 0, 1)); worst = 0.0
    # the head's own up axis: the bone axis that stands most vertical in the rest pose (Y for Mixamo / CC, but the
    # Rocketbox Biped head bone lies along another axis)
    rest = (arm.matrix_world.to_3x3() @ hd.bone.matrix_local.to_3x3())
    axes = [Vector(v) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), (0, -1, 0), (0, 0, -1))]
    a_up = max(axes, key=lambda v: (rest @ v).normalized().dot(Z))
    if any(b.parent == nk and ('Shoulder' in b.name or 'Clavicle' in b.name) for b in arm.pose.bones):
        nk = hd                          # Biped: the arms hang off the neck, so turn the head itself
    for f in range(1, NF + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        up = (arm.matrix_world.to_3x3() @ hd.matrix.to_3x3()) @ a_up
        up_p = up - Fw * up.dot(Fw)
        if up_p.length < 1e-6: continue
        q = up_p.normalized().rotation_difference(Z)
        ang = q.angle; worst = max(worst, math.degrees(ang))
        if ang < math.radians(2): nk.keyframe_insert('rotation_quaternion' if nk.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=f); continue
        R = q.to_matrix().to_4x4(); R = Matrix.Identity(4).lerp(R, amount) if False else Matrix.Rotation(ang * amount, 4, q.axis)
        pw = arm.matrix_world @ nk.head; Wn = arm.matrix_world @ nk.matrix
        Wn2 = Matrix.Translation(pw) @ R @ Matrix.Translation(-pw) @ Wn
        nk.matrix = arm.matrix_world.inverted() @ Wn2
        nk.keyframe_insert('rotation_quaternion' if nk.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=f)
    print('UPRIGHT', arm.name, 'worst head lean', round(worst, 1), flush=True)



def ground(arm, ms, tol=0.012):
    """the scan found her floating once the second clip takes over: per frame, lower the whole figure by how far her
    lowest point is above the paving (eased, never below it); frames already on the ground are left as they are"""
    import numpy as np
    meshes = mocap.body_meshes(arm); lift = []
    for f in range(1, NF + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        lift.append(max(0.0, float(mocap._eval_points(meshes, dg, step=4)[:, 2].min())))
    lift = np.array(lift); lift[lift < tol] = 0.0
    k = np.exp(-0.5 * (np.arange(-3, 4) / 1.2) ** 2); k /= k.sum()
    sm = np.minimum(lift, np.convolve(np.pad(lift, 3, mode='edge'), k, mode='valid'))
    z0 = arm.location.z; pz = arm.parent.matrix_world.to_scale().z if arm.parent else 1.0
    for f in range(1, NF + 1):
        arm.location.z = z0 - float(sm[f - 1]) / pz; arm.keyframe_insert('location', index=2, frame=f)
    print('GROUND', arm.name, 'max lift', round(float(lift.max()), 3), 'frames lifted', int((lift > 0).sum()), flush=True)


def hold_arms(arm, f_until, res=None):
    """keep the arms in their frame-`f_until` pose on the frames before it (the clip's first moments push a hand
    through the body there, which the scan caught); frames from f_until on are unchanged"""
    act = arm.animation_data.action if arm.animation_data else None
    if not act: return
    n = 0
    for fc in act.fcurves:
        bn = fc.data_path.split('"')[1].split(':')[-1] if '"' in fc.data_path else ''
        if not any(w in bn for w in ('Shoulder', 'Clavicle', 'Arm', 'Hand')) or 'rotation' not in fc.data_path: continue
        v = fc.evaluate(f_until)
        for kp in fc.keyframe_points:
            if kp.co[0] < f_until - 0.5: kp.co[1] = v; kp.handle_left[1] = v; kp.handle_right[1] = v
        fc.update(); n += 1
    if res is not None:                 # the same hold in the mocap arrays the scan's self-intersection test reads
        k = f_until - res.frames[0]
        for j, bn in enumerate(res.T.bnames):
            if any(w in bn.split(':')[-1] for w in ('Shoulder', 'Clavicle', 'Arm', 'Hand')): res.M[:k, j] = res.M[k, j]
    print('HOLD ARMS', arm.name, 'until', f_until, n, 'curves', flush=True)


def smooth_bones(arm, keys=('RightArm', 'RightForeArm', 'RightHand'), sigma=1.3):
    """gaussian-smooth the keyed rotations of a few bones (removes a mocap twitch the scan found)"""
    import numpy as np
    act = arm.animation_data.action if arm.animation_data else None
    if not act: return
    k = np.exp(-0.5 * (np.arange(-4, 5) / sigma) ** 2); k /= k.sum(); n = 0
    for fc in act.fcurves:
        bn = fc.data_path.split('"')[1] if '"' in fc.data_path else ''
        if bn.split(':')[-1] not in keys or 'rotation' not in fc.data_path: continue
        v = np.array([kp.co[1] for kp in fc.keyframe_points])
        if len(v) < 9: continue
        sm = np.convolve(np.pad(v, 4, mode='edge'), k, mode='valid')
        for kp, y in zip(fc.keyframe_points, sm): kp.co[1] = float(y); kp.handle_left[1] = float(y); kp.handle_right[1] = float(y)
        fc.update(); n += 1
    print('SMOOTH', arm.name, n, 'curves', flush=True)


def person(load, clips, at, heading, mirror=False):
    """clips: [(clip, start, end, blend, speed, hold)]; mirror=True swaps left and right (a left-handed take of a
    right-handed mocap) by mirroring the whole figure across its own facing line"""
    root, arm, ms = load()
    seq = mocap.Sequence(fps=FPS)
    for c in clips:
        c = tuple(c) + (None, 0.3, 1.0, 0.0)[len(c) - 2:] if len(c) < 6 else c
        seq.add(c[0], start=c[1], end=c[2], blend=c[3], speed=c[4], hold=c[5])
    if 'CC_Base_Hip' in arm.pose.bones: res = rt_cast.apply_cc(arm, seq, at, heading)
    else: res = mocap.apply(arm, seq, start_frame=1, at=at, heading=heading)
    try: be_scene.fix_knees(res)
    except Exception as e: print('knees skip', e)
    upright(arm, heading)
    HEROES.append((arm.name, arm, ms, res))
    if mirror:
        e = bpy.data.objects.new(arm.name + '_mirror', None); sc.collection.objects.link(e)
        e.location = (at[0], at[1], 0.0); bpy.context.view_layer.update()
        t = top_of(arm); mw = t.matrix_world.copy(); t.parent = e; t.matrix_parent_inverse = e.matrix_world.inverted()
        t.matrix_world = mw; e.scale = (-1, 1, 1) if heading % 180 == 0 else (1, -1, 1)
    bpy.context.view_layer.update()
    return arm, ms, res


# ---------------------------------------------------------------- the extras: animated copies used as instances
POOL = {'redhair': lambda: rt_cast.teen('redhair', 'X_redhair'), 'donor': lambda: rt_cast.teen('donor', 'X_donor'),
        'both': lambda: rt_cast.teen('both', 'X_both'), 'nurse': lambda: rt_cast.teen('nurse', 'X_nurse'),
        'twin': lambda: rt_cast.teen('twin', 'X_twin'), 'tall': lambda: rt_cast.teen('tall', 'X_tall'),
        'f07': lambda: rt_cast.woman('f07', 'X_f07'), 'f03': lambda: rt_cast.woman('f03', 'X_f03'),
        'f11': lambda: rt_cast.woman('f11', 'X_f11'), 'f12': lambda: rt_cast.woman('f12', 'X_f12'),
        'blonde01': lambda: rt_cast.woman('blonde01', 'X_blonde01')}
IDLES = ('idle_standing', 'idle_still')   # no look_around: it bends over


def live_protos(exclude=(), seed=3, takes=1):
    rnd = random.Random(seed); out = []
    exclude = tuple(exclude) + ('nurse',)          # teal scrubs read as nurses: only the nurse wears them
    for k, name in enumerate([n for n in POOL if n not in exclude]):
        for tk in range(takes):
            root, arm, ms = POOL[name]()
            clip = IDLES[(k + tk) % len(IDLES)]; off = rnd.uniform(0.2, 6.0) if clip == 'idle_standing' else rnd.uniform(0.2, 3.5)
            seq = mocap.Sequence(fps=FPS); seq.add(clip, start=off, end=off + DUR + 0.6, blend=0.0)
            res = mocap.apply(arm, seq, start_frame=1, at=(0.0, 0.0), heading=0.0)
            try: be_scene.fix_knees(res)
            except Exception: pass
            coll = bpy.data.collections.new(f'live_{name}_{tk}')
            for o in {root, arm, *ms, *root.children_recursive}:
                for c in list(o.users_collection): c.objects.unlink(o)
                coll.objects.link(o)
            out.append((name, coll))
    print('PROTOS', len(out), round(time.time() - t0, 1), flush=True)
    return out


def crowd(protos, pts, face=None, jitter=22.0, seed=11, tag='ex'):
    """one instance per point; face = a point everyone turns toward (else they face -Y)"""
    rnd = random.Random(seed); last = None; obs = []
    for i, (x, y) in enumerate(pts):
        while True:
            k = rnd.randrange(len(protos))
            if len(protos) < 2 or protos[k][0] != last: break
        last = protos[k][0]
        o = bpy.data.objects.new(f'{tag}_{i:05d}', None)
        o.instance_type = 'COLLECTION'; o.instance_collection = protos[k][1]
        yaw = math.atan2(face[0] - x, -(face[1] - y)) if face else 0.0
        o.location = (x, y, 0.0); o.rotation_euler = (0, 0, yaw + math.radians(rnd.uniform(-jitter, jitter)))
        s = rnd.uniform(0.97, 1.03); o.scale = (s, s, s)
        sc.collection.objects.link(o); obs.append(o); EXTRAS.append(o)
    return obs


def number(text, at, height, yaw=0.0, t_up=None, tilt=0.0):
    ob = NUM.make(text, at, height=height, yaw=yaw)
    if tilt: ob.rotation_euler[0] = math.radians(90.0 - tilt)
    if '\n' in text:                                   # two lines: the block's bottom on the ground
        ob.data.align_y = 'BOTTOM'; ob['base'] = (at[0], at[1], at[2] - 0.21 * height); ob['height'] = 2.1 * height
    NUM.key_rise(ob, F((ONE - 0.45) if t_up is None else t_up), None, rise=0.9)
    return ob


# ---------------------------------------------------------------- effects
def marker(arm, hand, colour=(0.02, 0.03, 0.12)):
    """a marker held in the hand (a thin dark cylinder, the cap toward the board), riding on the index finger"""
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0085, depth=0.13, vertices=16)
    mk = bpy.context.active_object; mk.name = 'marker_' + hand
    m = bpy.data.materials.new('marker'); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = colour + (1,)
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.35
    mk.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    c = mk.constraints.new('CHILD_OF'); c.target = arm; c.subtarget = B(arm, hand + 'HandIndex2').name
    sc.frame_set(1); bpy.context.view_layer.update()
    pb = B(arm, hand + 'HandIndex2'); M = arm.matrix_world @ pb.matrix
    tip = arm.matrix_world @ B(arm, hand + 'HandIndex3').tail
    d = (tip - (arm.matrix_world @ pb.head)).normalized()
    mk.matrix_world = Matrix.Translation(arm.matrix_world @ pb.head + d * 0.03) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    c.inverse_matrix = M.inverted()
    return mk


def strokes(arm, hand, plane_y, face_sign, x_rng, z_rng, colour=(0.01, 0.025, 0.16), tol=0.07, name='ink'):
    """ink lines on the board where the fingertip runs along it. Pre-tracked over all frames (so any frame renders the
    same), drawn on per frame by curve bevel factor. plane_y = the board face, face_sign = side of the writer (-1: -Y)."""
    pts = []
    for f in range(1, NF + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        tip = arm.matrix_world @ B(arm, hand + 'HandIndex3').tail
        pts.append((f, tip))
    plane = plane_y + face_sign * 0.004
    runs, cur = [], []
    for f, p in pts:
        near = abs(p.y - plane_y) < tol and x_rng[0] < p.x < x_rng[1] and z_rng[0] < p.z < z_rng[1]
        if near: cur.append((f, Vector((p.x, plane, p.z))))
        elif cur:
            if len(cur) > 3: runs.append(cur)
            cur = []
    if len(cur) > 3: runs.append(cur)
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    bs = mat.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = colour + (1,)
    bs.inputs['Roughness'].default_value = 0.6
    obs = []
    for r in runs:
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0035; cu.bevel_resolution = 2
        sp = cu.splines.new('POLY'); sp.points.add(len(r) - 1)
        for i, (f, p) in enumerate(r): sp.points[i].co = (p.x, p.y, p.z, 1)
        ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob); ob.data.materials.append(mat)
        obs.append((ob, [f for f, _ in r]))
    print('STROKES', name, len(runs), sum(len(r) for r in runs), flush=True)

    def hook(f):
        for ob, fs in obs:
            n = sum(1 for x in fs if x <= f)
            ob.hide_render = n < 2
            ob.data.bevel_factor_end = max(0.0, min(1.0, (n - 1) / max(1, len(fs) - 1)))
    HOOKS.append(hook)
    return obs, pts


def soft_prop(name, size, colour, emit=0.0, metal=0.0, rough=0.35, trans=0.0):
    """a smooth rounded effect shape (subdivided sphere scaled to `size`): blood bag, gold drop, light orb"""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=32, ring_count=16)
    ob = bpy.context.active_object; ob.name = name; ob.scale = size; bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = colour + (1,); bs.inputs['Metallic'].default_value = metal
    bs.inputs['Roughness'].default_value = rough
    if trans: bs.inputs['Transmission Weight'].default_value = trans
    if emit:
        bs.inputs['Emission Color'].default_value = colour + (1,); bs.inputs['Emission Strength'].default_value = emit
    ob.data.materials.append(m)
    return ob


def pillow(name, size, colour, rough=0.3, trans=0.0, flat=False):
    """a soft flat pouch (a subdivided box rounded into a pillow): the blood bag, the test card. flat = square corners
    with a small rounded edge (reads as a bag or a card, not an egg)"""
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    ob = bpy.context.active_object; ob.name = name; ob.scale = size
    if flat:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        md = ob.modifiers.new('edge', 'BEVEL'); md.width = min(size) * 0.45; md.segments = 4
    else:
        md = ob.modifiers.new('round', 'SUBSURF'); md.levels = 3; md.render_levels = 3
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = colour + (1,); bs.inputs['Roughness'].default_value = rough
    if trans: bs.inputs['Transmission Weight'].default_value = trans
    ob.data.materials.append(m)
    return ob


def hold_in(ob, arm, bone, frame, at, rot=None):
    """Child Of the hand bone, posed at `at` (world) on `frame`"""
    sc.frame_set(frame); bpy.context.view_layer.update()
    c = ob.constraints.new('CHILD_OF'); c.target = arm; c.subtarget = B(arm, bone).name
    ob.location = at
    if rot: ob.rotation_euler = rot
    bpy.context.view_layer.update()
    c.inverse_matrix = (arm.matrix_world @ B(arm, bone).matrix).inverted()
    return ob


def head_of(arm):
    return bone_world(arm, 'Head', tail=False)


def spots(n, x0, x1, y0, y1, spacing, keep, seed):
    p = CR.spots(int(n * 1.6) + 10, x0, x1, y0, y1, spacing=spacing, keep_out=keep, seed=seed)
    if len(p) < n: print('SPOTS short', len(p), 'of', n, flush=True)
    return p[:n]


# ---------------------------------------------------------------- the shots
CAMF = None                  # optional function t -> (loc, tgt, lens); else KEYS
KEYS = []
P = ONE - 0.55               # the pull back starts just before "one"

if KEY == 'opening':
    J = (-11.0, 14.0)
    jarm, jms, _ = person(lambda: rt_cast.jake('Jake'), [('idle_standing', 1.0, 1.0 + DUR + 1, 0.0)], J, 300.0)
    PR = live_protos(seed=1); rnd = random.Random(1)
    pts = [(J[0] + 0.85 * (i + 1) + rnd.uniform(-0.08, 0.08), J[1] + rnd.uniform(-0.12, 0.12)) for i in range(16)]
    crowd(PR, pts, face=(J[0] - 30, J[1]), jitter=10, seed=1)
    jh = head_of(jarm)
    KEYS = [(0.0, (6.2, 10.0, 1.85), (2.0, 14.0, 1.5), 30), (2.2, (-2.5, 10.6, 1.8), (-7.0, 14.0, 1.5), 30),
            (3.6, (-10.6, 11.9, 1.76), (-11.0, 14.0, 1.62), 30), (DUR, (-12.3, 13.1, 1.72), (-11.0, 14.0, 1.64), 30)]

elif KEY == 'tooth':
    J = (0.0, 13.0)
    arm, ms, res = person(lambda: rt_cast.jake('Jake'), [('idle_still', 1.0, 1.0 + DUR + 1, 0.0)], J, 0.0)
    import rt_tooth
    rt_tooth.pull_molar(ms, rank=3)
    rt_tooth.open_wide(ms, 1, jaw_deg=24.0, amount=1.0)
    rt_tooth.open_wide(ms, F(ONE + 0.9), jaw_deg=24.0, amount=1.0)
    rt_tooth.open_wide(ms, F(ONE + 1.6), jaw_deg=0.0, amount=0.0)
    PR = live_protos(seed=4)
    crowd(PR, [(-0.95, 13.15), (0.95, 13.1), (1.9, 13.3)], face=(0.5, 4.0), jitter=8, seed=4)
    number('1 in 4', (0.48, 15.5, 0.0), 2.1)
    # close view in Jake's head space (rides with his head), measured on frame 1 as in the approved still
    sc.frame_set(1); bpy.context.view_layer.update()
    G, FL, FU = rt_tooth.gap_view(ms)
    hb = B(arm, 'Head'); H0 = arm.matrix_world @ hb.bone.matrix_local.translation
    fwd = rt_tooth.posed(arm, hb.name, H0 + Vector((0, -0.1, 0))) - rt_tooth.posed(arm, hb.name, H0)
    lft = rt_tooth.posed(arm, hb.name, H0 + Vector((0.1, 0, 0))) - rt_tooth.posed(arm, hb.name, H0)
    fwd.normalize(); lft.normalize(); M = (FL + FU) / 2
    l_close = M + fwd * 0.20 + Vector((0, 0, 0.08)) - lft * 0.06; t_close = (G + M) / 2
    HM1 = (arm.matrix_world @ hb.matrix).copy(); inv1 = HM1.inverted()
    lc, tc = inv1 @ l_close, inv1 @ t_close
    WIDE = [(P, None, None, 45), (P + 2.3, (0.6, 8.9, 1.85), (0.5, 14.2, 1.45), 28), (DUR, (0.6, 8.4, 1.95), (0.5, 14.3, 1.45), 28)]

    def CAMF(t):
        sc_f = (arm.matrix_world @ hb.matrix)
        L1, T1 = sc_f @ lc, sc_f @ tc
        if t <= P:
            k = t / max(P, 1e-3)                    # a slow creep in toward the gap
            return L1.lerp(T1, 0.10 * k), T1, 45 + 3 * k
        keys = [(P, L1.lerp(T1, 0.10), T1, 48), (P + 0.5, L1 + (L1 - T1).normalized() * 0.25, T1, 44)] + \
               [(k[0], Vector(k[1]), Vector(k[2]), k[3]) for k in WIDE[1:]]
        return be_cam.interp(keys, t)

elif KEY == 'lefty':
    LW = (0.0, 13.0)
    arm, ms, res = person(lambda: rt_cast.woman('f07', 'Lefty'), [('write_whiteboard', 0.0, None, 0.0, 0.85, 1.5)],
                          LW, 180.0, mirror=True)
    smooth_bones(arm)
    # where her (mirrored, so left) hand reaches: the board face goes there
    tips = []
    for f in range(1, NF + 1, 2):
        sc.frame_set(f); bpy.context.view_layer.update(); tips.append(arm.matrix_world @ B(arm, 'RightHandIndex3').tail)
    ys = sorted(p.y for p in tips); BY = ys[int(len(ys) * 0.92)] + 0.012
    xs = [p.x for p in tips if p.y > BY - 0.08]; zs = [p.z for p in tips if p.y > BY - 0.08]
    print('BOARD y', round(BY, 3), 'x', round(min(xs), 2), round(max(xs), 2), 'z', round(min(zs), 2), round(max(zs), 2), flush=True)
    wb = rt_props.whiteboard(); bx = (min(xs) + max(xs)) / 2 + 0.25
    wb.location = (bx, BY + 0.03, 0.0)
    marker(arm, 'Right')
    strokes(arm, 'Right', BY, -1, (bx - 0.85, bx + 0.85), (0.9, 1.85))
    PR = live_protos(exclude=('f07',), seed=7)
    pts = [(-2.4, 12.2), (-1.6, 11.5), (-0.6, 11.0), (0.6, 10.9), (1.6, 11.3), (2.4, 11.9), (-3.0, 13.1), (3.0, 13.0), (-2.0, 10.4)]
    crowd(PR, pts, face=(0.0, 13.4), jitter=10, seed=7)
    number('1 in 10', (bx + 3.1, BY + 1.6, 0.0), 2.4, yaw=-12.0)
    wp = [p for p in tips if p.y > BY - 0.06]
    wz = [p.z for p in wp if p.z > 1.15] or [1.45]
    hand0 = Vector((sum(p.x for p in wp) / len(wp), BY, max(1.3, sum(wz) / len(wz))))
    print('LEFTY write zone', tuple(round(v, 2) for v in hand0), flush=True)
    KEYS = [(0.0, (hand0.x - 1.25, hand0.y - 0.62, hand0.z + 0.28), (hand0.x + 0.05, hand0.y - 0.05, hand0.z - 0.04), 30),
            (P, (hand0.x - 1.1, hand0.y - 0.6, hand0.z + 0.26), (hand0.x + 0.05, hand0.y - 0.05, hand0.z - 0.04), 31),
            (P + 2.2, (-1.2, 6.2, 2.3), (1.2, 13.6, 1.3), 26), (DUR, (-1.3, 5.6, 2.45), (1.2, 13.7, 1.3), 26)]

elif KEY == 'oneg':
    D = (0.0, 13.0)
    arm, ms, res = person(lambda: rt_cast.teen('donor', 'Donor'), [('look_at_device', 2.0, 2.0 + DUR + 1, 0.0)], D, 0.0)
    nurse, nms, _ = person(lambda: rt_cast.teen('nurse', 'Nurse'), [('idle_standing', 1.2, 1.2 + DUR + 1, 0.0)], (1.05, 13.5), 340.0)
    ch = rt_props.donation_chair(); ch.location = (-1.5, 13.6, 0.0); ch.rotation_euler = (0, 0, math.radians(-20))
    # the bag: in his right hand, at chest height on the frame the clip lifts it
    sc.frame_set(1); bpy.context.view_layer.update()
    rh = bone_world(arm, 'RightHand', tail=True); lh = bone_world(arm, 'LeftHand', tail=True)
    mid = (rh + lh) / 2
    bag = pillow('blood_bag', (0.10, 0.014, 0.15), (0.16, 0.004, 0.006), rough=0.6, flat=True)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0035, depth=0.22, vertices=12)
    tb = bpy.context.active_object; tb.name = 'bag_tube'; tb.location = (0.02, 0.0, -0.075 - 0.11); tb.parent = bag
    tb.data.materials.append(bag.data.materials[0])
    hold_in(bag, arm, 'RightHand', 1, rh + Vector((0, -0.03, 0.07)))
    print('BAG at', tuple(round(v, 2) for v in rh), flush=True)
    PR = live_protos(exclude=('donor', 'nurse'), seed=15)
    pts = spots(13, -3.6, 3.6, 13.8, 16.6, 0.95, [(0, 13, 0.9), (1.05, 13.5, 0.7), (-1.5, 13.6, 1.0)], 15)
    crowd(PR, pts, face=(0.0, 5.0), seed=15)
    number('1 in 15', (0.0, 18.2, 0.0), 3.0)
    KEYS = [(0.0, (mid.x + 0.25, mid.y - 0.95, mid.z + 0.12), (mid.x, mid.y, mid.z + 0.02), 32),
            (P, (mid.x + 0.2, mid.y - 0.75, mid.z + 0.14), (mid.x, mid.y, mid.z + 0.05), 34),
            (P + 2.3, (0.2, 8.0, 2.1), (0.0, 14.6, 1.4), 26), (DUR, (0.2, 7.5, 2.2), (0.0, 14.8, 1.4), 26)]

elif KEY == 'tall':
    TM = (0.0, 13.0)
    arm, ms, res = person(lambda: rt_cast.teen('tall', 'Tall'), [('idle_standing', 0.5, 0.5 + DUR + 1, 0.0)], TM, 0.0)
    PR = live_protos(exclude=('tall',), seed=25)
    pts = spots(24, -3.6, 3.6, 13.7, 17.4, 0.95, [(TM[0], TM[1], 0.8)], 25)
    crowd(PR, pts, face=(0.0, 3.0), seed=25)
    number('1 in 25', (0.0, 18.9, 0.0), 4.2)
    hd = head_of(arm)
    KEYS = [(0.0, (0.75, 11.2, 0.75), (0.0, 13.0, 1.75), 24), (P, (0.75, 10.4, 0.95), (0.0, 13.0, 1.9), 24),
            (P + 2.3, (0.0, 6.6, 2.7), (0.0, 15.6, 2.1), 24), (DUR, (0.0, 6.0, 2.85), (0.0, 15.8, 2.1), 24)]

elif KEY == 'colours':
    CG = (0.0, 13.0)
    arm, ms, res = person(lambda: rt_cast.woman('f12', 'Colours'), [('idle_standing', 2.0, 2.0 + DUR + 1, 0.0)], CG, 0.0)
    hp = rt_props.headphones()
    sc.frame_set(1); bpy.context.view_layer.update()
    hb = B(arm, 'Head'); hh = arm.matrix_world @ hb.head
    dg = bpy.context.evaluated_depsgraph_get(); tz = hh.z
    for o in ms:                                  # the top of her head on the skinned mesh (any rig's head axis)
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world
        for v in me.vertices:
            w = mw @ v.co
            if (w.x - hh.x) ** 2 + (w.y - hh.y) ** 2 < 0.13 ** 2 and w.z > tz: tz = w.z
        oe.to_mesh_clear()
    print('HEADPHONES head top', round(tz, 3), 'head joint', round(hh.z, 3), flush=True)
    hp.scale = (1.0, 1.0, 1.0); hold_in(hp, arm, hb.name, 1, Vector((hh.x, hh.y + 0.01, tz - 0.175)))
    # sounds she sees: coloured light orbs drifting around her head, pulsing to the beat (0.5 s), and coloured light
    orbs = []; rnd = random.Random(8)
    HUES = [(1.0, 0.25, 0.6), (0.2, 0.6, 1.0), (1.0, 0.75, 0.1), (0.4, 1.0, 0.45), (0.75, 0.35, 1.0), (0.1, 0.95, 0.9)]
    for i in range(14):
        c = HUES[i % len(HUES)]; r = rnd.uniform(0.018, 0.04)
        o = soft_prop(f'orb_{i}', (r, r, r), c, emit=9.0); o.visible_shadow = False
        orbs.append((o, rnd.uniform(0, 6.28), rnd.uniform(0.30, 0.55), rnd.uniform(-0.15, 0.30), rnd.uniform(0.5, 1.1)))
    lamps = []
    for i, c in enumerate(HUES[:3]):
        L = bpy.data.lights.new(f'col_{i}', 'POINT'); L.color = c; L.energy = 18.0; L.shadow_soft_size = 0.3
        lo = bpy.data.objects.new(f'col_{i}', L); sc.collection.objects.link(lo); lamps.append(lo)

    def orb_hook(f):
        t = (f - 1) / FPS; h = head_of(arm)
        for o, ph, rad, dz, sp in orbs:
            ang = ph + sp * t; o.location = h + Vector((math.cos(ang) * rad, math.sin(ang) * rad * 0.8, 0.05 + dz + 0.06 * math.sin(2 * t + ph)))
            pulse = 0.6 + 0.4 * max(0.0, math.cos(2 * math.pi * (t / 0.5)))
            o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 9.0 * pulse
        for i, lo in enumerate(lamps):
            ang = 2.1 * i + 0.9 * t; lo.location = h + Vector((math.cos(ang) * 0.6, -0.55 + math.sin(ang) * 0.2, 0.1))
    HOOKS.append(orb_hook)
    PR = live_protos(exclude=('f12',), seed=26)
    pts = spots(24, -4.8, 4.8, 13.2, 17.4, 0.95, [(CG[0], CG[1], 0.9)], 26)
    crowd(PR, pts, face=(0.0, 3.0), seed=26)
    number('1 in 25', (3.9, 15.4, 0.0), 3.2, yaw=-18.0)
    hd = head_of(arm)
    KEYS = [(0.0, (0.55, 12.0, 1.62), (0.0, 13.0, 1.5), 32), (P, (0.42, 11.8, 1.6), (0.0, 13.0, 1.5), 34),
            (P + 2.4, (-1.8, 5.4, 2.6), (0.8, 14.6, 1.6), 26), (DUR, (-2.1, 4.8, 2.8), (0.9, 14.8, 1.6), 26)]

elif KEY == 'redhair':
    R = (0.0, 14.0)
    arm, ms, res = person(lambda: rt_cast.teen('redhair', 'Redhair'), [('idle_standing', 3.0, 3.0 + DUR + 1, 0.0)], R, 0.0)
    PR = live_protos(exclude=('redhair', 'tall'), seed=50)
    pts = spots(49, -5.2, 5.2, 10.6, 17.6, 0.95, [(R[0], R[1], 0.8)], 50)
    crowd(PR, pts, face=(0.0, 3.0), seed=50)
    number('1 in 50', (0.0, 19.6, 0.0), 3.6)
    KEYS = [(0.0, (0.35, 13.35, 2.25), (0.0, 14.0, 1.66), 30), (P, (0.3, 13.2, 2.45), (0.0, 14.0, 1.6), 30),
            (P + 2.4, (0.0, 6.4, 9.5), (0.0, 15.0, 0.9), 26), (DUR, (0.0, 5.8, 10.3), (0.0, 15.2, 0.9), 26)]

elif KEY == 'both':
    BW = (0.0, 13.0)
    arm, ms, res = person(lambda: rt_cast.teen('both', 'Both'), [('write_whiteboard', 0.0, None, 0.0, 0.85, 1.5)], BW, 180.0)
    import rt_mirror
    rt_mirror.mirror_arm(arm, 'Right', 'Left', 1, NF, plane_x=BW[0])
    tips = {}
    for hand in ('Right', 'Left'):
        tt = []
        for f in range(1, NF + 1, 2):
            sc.frame_set(f); bpy.context.view_layer.update(); tt.append(arm.matrix_world @ B(arm, hand + 'HandIndex4').tail)
        tips[hand] = tt
    ys = sorted(p.y for p in tips['Right']); BY = ys[int(len(ys) * 0.92)] + 0.012
    wb = rt_props.whiteboard(); wb.location = (BW[0], BY + 0.03, 0.0)
    for hand in ('Right', 'Left'):
        marker(arm, hand); strokes(arm, hand, BY, -1, (BW[0] - 0.9, BW[0] + 0.9), (0.9, 1.9), name='ink_' + hand)
    PR = live_protos(exclude=('both',), seed=100)
    pts = spots(99, -6.4, 6.4, 6.0, 12.0, 0.92, [(BW[0], BW[1], 1.0), (0, BY + 0.4, 1.2)], 100)
    crowd(PR, pts, face=(0.0, 13.5), seed=100)
    number('1 in 100', (0.0, BY + 3.2, 0.0), 3.4)
    h0 = Vector(tips['Right'][len(tips['Right']) // 3]); l0 = Vector(tips['Left'][len(tips['Left']) // 3])
    mid = (h0 + l0) / 2
    KEYS = [(0.0, (mid.x + 0.1, BY - 1.05, mid.z + 1.0), (mid.x, BY, mid.z - 0.05), 30),
            (P, (mid.x + 0.08, BY - 0.95, mid.z + 0.95), (mid.x, BY, mid.z - 0.05), 31),
            (P + 2.4, (0.0, 1.2, 6.2), (0.0, 11.6, 0.6), 24), (DUR, (0.0, 0.4, 6.8), (0.0, 11.8, 0.6), 24)]

elif KEY == 'abneg':
    AB = (0.0, 13.0)
    arm, ms, res = person(lambda: rt_cast.woman('f03', 'Patient'), [('look_at_device', 2.0, 2.0 + DUR + 1, 0.0)], AB, 0.0)
    sc.frame_set(1); bpy.context.view_layer.update()
    rh = bone_world(arm, 'RightHand', tail=True); lh = bone_world(arm, 'LeftHand', tail=True); mid = (rh + lh) / 2
    # the blood-type test card: a small white card with four round wells, no writing
    card = bpy.data.objects.new('test_card', None); sc.collection.objects.link(card)
    body = pillow('test_card_body', (0.11, 0.004, 0.075), (0.85, 0.85, 0.82), rough=0.5, flat=True); body.parent = card
    for i in range(4):
        w = soft_prop(f'well_{i}', (0.018, 0.004, 0.018), (0.30, 0.01, 0.012) if i != 2 else (0.55, 0.06, 0.05), rough=0.25)
        w.location = (-0.039 + 0.026 * i, -0.0025, 0.004); w.parent = card
    hold_in(card, arm, 'RightHand', 1, rh + Vector((0, -0.04, 0.07)))
    PR = live_protos(exclude=('f03',), seed=170)
    pts = spots(169, -10.0, 10.0, 10.5, 19.6, 0.92, [(AB[0], AB[1], 0.9)], 170)
    crowd(PR, pts, face=(0.0, 0.0), seed=170)
    number('1 in 170', (0.0, 20.8, 0.0), 4.6)
    KEYS = [(0.0, (mid.x + 0.2, mid.y - 0.8, mid.z + 0.12), (mid.x, mid.y, mid.z + 0.03), 34),
            (P, (mid.x + 0.15, mid.y - 0.62, mid.z + 0.12), (mid.x, mid.y, mid.z + 0.05), 36),
            (P + 2.4, (0.0, 1.0, 5.6), (0.0, 16.0, 1.0), 26), (DUR, (0.0, 0.2, 6.1), (0.0, 16.2, 1.0), 26)]

elif KEY == 'twins':
    t1, m1, r1 = person(lambda: rt_cast.teen('twin', 'Twin1'), [('idle_standing', 4.0, 4.0 + DUR + 1, 0.0)], (-0.42, 13.0), 0.0)
    t2, m2, r2 = person(lambda: rt_cast.teen('twin', 'Twin2'), [('idle_standing', 4.0, 4.0 + DUR + 1, 0.0)], (0.42, 13.0), 0.0)
    PR = live_protos(exclude=('twin',), seed=250)
    pts = spots(248, -14.0, 14.0, 10.0, 19.6, 0.9, [(-0.42, 13.0, 0.75), (0.42, 13.0, 0.75)], 250)
    crowd(PR, pts, face=(0.0, -2.0), seed=250)
    number('1 in 250', (0.0, 20.8, 0.0), 5.0)
    KEYS = [(0.0, (0.12, 11.4, 1.68), (0.0, 13.0, 1.62), 30), (P, (0.1, 11.15, 1.72), (0.0, 13.0, 1.6), 30),
            (P + 2.5, (0.0, 1.0, 7.4), (0.0, 16.2, 1.0), 24), (DUR, (0.0, 0.0, 8.0), (0.0, 16.4, 1.0), 24)]

elif KEY == 'pitch':
    PC = (0.0, 62.0)
    pn = rt_props.piano(); pn.location = (0.9, 64.3, 0.0); pn.rotation_euler = (0, 0, math.radians(90))
    arm, ms, res = person(lambda: rt_cast.woman('f11', 'Pitch'),
                          [('idle_standing', 2.0, 2.0 + ONE - 0.2, 0.0), ('point', 2.0, 2.0 + DUR, 0.45)], PC, 0.0)
    ground(arm, ms)
    PR = live_protos(exclude=('f11',), seed=10000)
    x0, x1, y0, y1 = be_set.PLAZA
    pts = spots(9998, x0 + 2, x1 - 2, y0 + 2, y1 - 2, 0.82, [(PC[0], PC[1], 3.5), (0.9, 64.3, 2.8)], 10000)
    crowd(PR, pts, face=(0.0, 62.0), jitter=30, seed=10000)
    number('1 in 10,000', (0.0, 70.5, 0.0), 9.0)
    KEYS = [(0.0, (0.7, 60.9, 1.62), (0.0, 62.0, 1.52), 30), (P, (0.6, 60.6, 1.7), (0.0, 62.0, 1.5), 30),
            (P + 2.6, (0.0, 34.0, 26.0), (0.0, 68.0, 0.0), 24), (DUR, (0.0, 31.0, 29.0), (0.0, 69.0, 0.0), 24)]

elif KEY == 'golden':
    J = (0.0, 13.0)
    arm, ms, res = person(lambda: rt_cast.jake('Jake'), [('look_at_device', 2.0, 2.0 + DUR + 1, 0.0)], J, 0.0)
    sc.frame_set(1); bpy.context.view_layer.update()
    idx = sorted(b.name for b in arm.pose.bones if b.name.endswith(('R_Index1', 'R_Index2', 'R_Index3')))
    print('JAKE fingers', idx[:6], flush=True)
    tip = bone_world(arm, idx[-1], tail=True) if idx else bone_world(arm, 'R_Hand', tail=True) + Vector((0, -0.04, 0.0))
    drop = soft_prop('gold_drop', (0.022, 0.022, 0.03), (1.0, 0.62, 0.12), metal=1.0, rough=0.12)
    rb = next(b.name for b in arm.pose.bones if b.name.endswith('R_Hand'))
    hold_in(drop, arm, rb, 1, tip + Vector((0, -0.005, 0.018)))
    PR = live_protos(seed=160)
    pts = spots(600, -16, 16, 8.5, 19.2, 0.9, [(J[0], J[1], 0.9)], 160)
    crowd(PR, pts, face=(0.0, 0.0), jitter=35, seed=160)
    number('1 in 160 million', (0.0, 20.6, 0.0), 2.8, tilt=18.0)
    KEYS = [(0.0, (tip.x + 0.10, tip.y - 0.32, tip.z + 0.05), (tip.x, tip.y, tip.z + 0.01), 40),
            (P, (tip.x + 0.08, tip.y - 0.26, tip.z + 0.05), (tip.x, tip.y, tip.z + 0.015), 42),
            (P + 1.2, (0.3, 8.6, 4.7), (0.0, 15.2, 2.0), 30),
            (DUR, (0.0, -24.0, 70.0), (0.0, 18.0, 0.0), 24)]

else:
    raise SystemExit('unknown shot ' + KEY)



def clear_camera_path():
    """nobody stands where the camera flies low (it never goes through a person)"""
    path = [cam_at(i / FPS * 0.5)[0] for i in range(int(DUR * FPS * 2) + 1)]
    low = [p for p in path if p.z < 2.4]; gone = 0
    for o in list(EXTRAS):
        x, y = o.location.x, o.location.y
        if any((p.x - x) ** 2 + (p.y - y) ** 2 < 0.75 ** 2 for p in low):
            bpy.data.objects.remove(o, do_unlink=True); EXTRAS.remove(o); gone += 1
    # the close part: nobody stands in the line of sight from the camera to what it looks at
    sight = [cam_at(i / FPS * 0.5) for i in range(int(min(DUR, P + 0.8) * FPS * 2) + 1)]
    for o in list(EXTRAS):
        q = Vector((o.location.x, o.location.y))
        for c, g, _ in sight:
            a = Vector((c.x, c.y)); b = Vector((g.x, g.y)); ab = b - a
            if ab.length < 1e-6: continue
            u = max(0.0, min(1.0, (q - a).dot(ab) / ab.length_squared))
            if KEY == 'opening' or (q - b).length < 1.1: continue          # the queue / people beside the hero stay
            if (a + ab * u - q).length < 0.9 and u < 0.92:
                bpy.data.objects.remove(o, do_unlink=True); EXTRAS.remove(o); gone += 1; break
    print('CAMPATH cleared', gone, 'kept', len(EXTRAS), flush=True)


def cam_at(t):
    if CAMF: return CAMF(t)
    return be_cam.interp([(k[0], Vector(k[1]), Vector(k[2]), k[3]) for k in KEYS], t)


clear_camera_path()
print('BUILT', KEY, round(time.time() - t0, 1), flush=True)

if os.environ.get('SCAN'):
    import rt_scan
    def _fb(arm, part):
        alt = {'Head': ('Head', 'CC_Base_Head'), 'RightHand': ('RightHand', 'CC_Base_R_Hand'), 'LeftHand': ('LeftHand', 'CC_Base_L_Hand')}[part]
        for n in alt:
            try: return B(arm, n)
            except KeyError: pass
        return None
    rt_scan.run(sc, KEY, HEROES, cam_at, NF, EXTRAS, os.environ['SCAN'], _fb)
    os._exit(0)


LIST = [int(x) for x in os.environ['LIST'].split(',')] if os.environ.get('LIST') else range(1, NF + 1)
if os.environ.get('QUICK'): LIST = sorted({1, F(ONE * 0.6), F(ONE + 0.5), F(ONE + 1.6), NF})
camlog = {}
for f in LIST:
    path = os.path.join(OUT, f'{KEY}_{f:04d}.png')
    sc.frame_set(f); bpy.context.view_layer.update()
    for h in HOOKS: h(f)
    loc, tgt, lens = cam_at((f - 1) / FPS); C.aim(cam, tuple(loc), tuple(tgt), lens)
    camlog[f] = [list(loc), list(tgt), lens]
    if os.path.exists(path) and not os.environ.get('FORCE'): continue
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    print('RENDER', KEY, f, round(time.time() - t0, 1), flush=True)
json.dump(camlog, open(os.path.join(OUT, f'{KEY}_cam.json'), 'w'))
os._exit(0)
