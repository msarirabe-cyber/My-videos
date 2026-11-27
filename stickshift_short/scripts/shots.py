"""Shot setups. Global frame f <-> time (f-1)/30 s. Each setup animates only what its
shot needs and keys the camera; returns (first_frame, last_frame, info)."""
import bpy, math, numpy as np, json, os
from mathutils import Vector, Euler, Matrix, Quaternion
import mocap, anim, carpose, scene, setbuild as sb

FPS = 30


def F(t):
    return int(round(t * FPS)) + 1


SHOTS = {  # name: (t0, t1)
    's1': (0.00, 1.85), 's2': (1.85, 4.07), 's3a': (4.07, 4.87), 's3b': (4.87, 5.59),
    's4': (5.59, 7.03), 's5': (7.03, 8.87), 's6': (8.87, 10.25), 's7': (10.25, 12.30),
    's8a': (12.30, 12.80), 's8b': (12.80, 14.52), 's9': (14.52, 17.40),
}


def frames(name):
    t0, t1 = SHOTS[name]
    return F(t0), F(t1) - 1 if name != 's9' else F(t1) - 1


# ---------------------------------------------------------------------------
# camera
def camera(lens=28):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new('Cam'); cd.lens = lens; cd.sensor_width = 36
    cd.clip_start = 0.02; cd.clip_end = 400
    cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    return cam


def ease_out(x):
    x = np.clip(x, 0, 1)
    return 1 - (1 - x) ** 3


def ease_io(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def key_cam(cam, f0, f1, pos_fn, look_fn, lens_fn=None, roll_fn=None):
    """pos_fn/look_fn/lens_fn(u) with u in [0,1] over the shot; keyed every frame"""
    for f in range(f0, f1 + 1):
        u = (f - f0) / max(1, f1 - f0)
        p = Vector(pos_fn(u)); l = Vector(look_fn(u))
        cam.location = p
        q = (l - p).to_track_quat('-Z', 'Y')
        if roll_fn:
            q = q @ Quaternion((0, 0, 1), math.radians(roll_fn(u)))
        cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
        if lens_fn:
            cam.data.lens = lens_fn(u); cam.data.keyframe_insert('lens', frame=f)


def lerp(a, b, u):
    return np.array(a) * (1 - u) + np.array(b) * u


# ---------------------------------------------------------------------------
# characters
def idle_seq(n_sec, clip='idle', start=0.5, speed=1.0):
    seq = mocap.Sequence(); seq.add(clip, start=start, end=start + n_sec * speed + 0.2, speed=speed)
    return seq


def fool_hands_relaxed(res):
    w = np.ones(len(res.M))
    for s in ('Left', 'Right'):
        carpose.blend_curls(res, s, 'relaxed', 'relaxed', w)


def world_mat(res, bone, f):
    """world 4x4 of a bone at result-frame f"""
    T = res.T; i = T.map.get(bone, T.bi.get(bone))
    P = mocap.target_fk(T, res.M[f:f + 1], res.hips[f:f + 1])[0]
    R = res.M[f, i]
    m = np.eye(4); m[:3, :3] = R; m[:3, 3] = P[i]
    return m


def place_still(root, at, heading):
    pass


def hide(objs):
    for o in objs:
        o.hide_render = True; o.hide_viewport = True


def char_objs(C, key):
    r, a, m = C[key]
    return [r] + list(r.children_recursive)


def heading_to(src, dst):
    """mocap heading (0 = facing -Y, 90 = +X) for facing from src to dst"""
    d = np.array(dst[:2]) - np.array(src[:2])
    return math.degrees(math.atan2(d[0], -d[1]))


# ---------------------------------------------------------------------------
GRANNY_DOOR = (-0.45, -2.25)        # where she stands in s1/s2 (driver side of car A)


def s1(S, cam):
    f0, f1 = frames('s1'); n = f1 - f0 + 12
    C = S['C']
    B = S['B']
    # three idiots kneeling behind car B (south side), peeking north over it
    spots = {'cool': (-3.35, -10.35), 'fool': (-2.30, -10.28), 'teen': (-1.30, -10.38)}
    starts = {'cool': 1.55, 'fool': 1.45, 'teen': 1.65}
    res = {}
    for k, at in spots.items():
        r, a, m = C[k]
        seq = mocap.Sequence(); seq.add('kneel', start=starts[k], end=starts[k] + n / 30 * 0.45 + 0.3, speed=0.45)
        res[k] = anim.apply_seq(r, a, seq, f0 - 4, at=at, heading=180)
        hands_on_surface(res[k], S, f0 - 4)
    fool_hands_relaxed(res['fool']); anim.rewrite(res['fool'])
    # old lady at her car door, back to them, keys in her right hand
    g = C['granny']
    gseq = idle_seq(n / 30 + 0.4, 'idle_still', start=1.0)
    res['granny'] = anim.apply_seq(g[0], g[1], gseq, f0 - 4, at=GRANNY_DOOR, heading=180)
    keys_follow_hand(S, res['granny'], 'Right', f0 - 4, f1 + 2)
    # camera: low behind the idiots, push in toward them and the car beyond (ease-out)
    tgt0 = Vector((-1.7, -7.0, 0.55)); tgt1 = Vector((-1.5, -6.0, 0.62))
    key_cam(cam, f0, f1,
            lambda u: lerp((-1.7, -14.6, 0.95), (-1.8, -12.5, 1.10), ease_out(u)),
            lambda u: lerp(tgt0, tgt1, ease_out(u)),
            lens_fn=lambda u: 18 + 3 * ease_out(u))
    return f0, f1, res


def keys_follow_hand(S, res, side, fa, fb, offset=(0.0, 0.085, 0.0), local_rot=(0, 0, 0)):
    """keyframe the key ring to hang from the hand (between thumb and index)"""
    k = S['keys']
    T = res.T
    for f in range(fa, fb + 1):
        i = f - res.frames[0]
        if i < 0 or i >= len(res.M): continue
        m = world_mat(res, side + 'Hand', i)
        p = m[:3, :3] @ np.array(offset) + m[:3, 3]
        k.location = Vector(p)
        k.rotation_mode = 'XYZ'
        k.rotation_euler = (0, 0, math.atan2(m[1, 1], m[0, 1]))
        k.keyframe_insert('location', frame=f); k.keyframe_insert('rotation_euler', frame=f)


def s2(S, cam):
    """over the old lady's shoulder: the Fool holds out his open palm, she shrugs and
    drops the keys into it, he closes his fingers"""
    f0, f1 = frames('s2'); lead = 6; fs = f0 - lead; n = f1 - fs + 6
    C = S['C']
    G = GRANNY_DOOR
    fool_at = (G[0] + 0.05, G[1] - 0.82)
    res = {}
    # Fool: idle, right arm comes up palm-up between them
    r, a, m = C['fool']
    res['fool'] = anim.apply_seq(r, a, idle_seq(n / 30 + 0.3, 'idle_still', 1.0), fs, at=fool_at, heading=180)
    # others behind him
    for k, at in (('cool', (G[0] - 0.85, G[1] - 1.55)), ('teen', (G[0] + 0.85, G[1] - 1.45))):
        rr, aa, mm = C[k]
        res[k] = anim.apply_seq(rr, aa, idle_seq(n / 30 + 0.3, 'idle_still', 2.0), fs, at=at, heading=heading_to(at, G))
    # granny: shrug (CMU 141_21) then idle, facing him
    g = C['granny']
    gs = mocap.Sequence()
    gs.add('idle_still', start=1.0, end=1.0 + 0.55)
    gs.add('shrug', start=0.35, end=1.75, blend=0.35)
    gs.add('idle_still', start=3.0, end=3.0 + n / 30, blend=0.4)
    res['granny'] = anim.apply_seq(g[0], g[1], gs, fs, at=G, heading=0)
    rf, rg = res['fool'], res['granny']
    N = len(rf.M)
    # palm position: half way between them, 1.0 m high, slightly to his right
    palm_c = np.array([fool_at[0] - 0.08, (fool_at[1] + G[1]) / 2 - 0.05, 0.92])
    fd = np.array([0.0, 1.0, 0.0])                    # fingers point at her
    up = np.array([0.0, 0.0, 1.0])
    hl = 0.085
    wr = palm_c - fd * hl - up * 0.02
    w_up = anim.ramp(rf, F(1.95), F(2.45))
    carpose.hand_on(rf, 'Right', wr, fd, up, w_up)
    t_land = 3.38
    w_close = anim.ramp(rf, F(t_land + 0.03), F(t_land + 0.30))
    carpose.blend_curls(rf, 'Right', 'cupped', 'closed', w_close)
    carpose.blend_curls(rf, 'Left', 'relaxed', 'relaxed', np.ones(N))
    anim.rewrite(rf)
    # granny: right hand comes over his palm (after the shrug), drops the keys at 3.2 s
    w_g = anim.ramp(rg, F(2.85), F(3.18)) * (1 - anim.ramp(rg, F(3.55), F(3.95)))
    drop_pt = palm_c + np.array([0.0, 0.03, 0.16])
    gfd = np.array([0.0, -0.75, -0.66])               # fingers point down toward his palm
    anim.arm_to(rg, 'Right', drop_pt - gfd * 0.07, w_g)
    anim.rewrite(rg)
    # keys: in her hand until 3.20 s, fall into his palm (3.20-3.38), then in his closed hand
    t_rel = 3.20
    keys_follow_hand(S, rg, 'Right', fs, F(t_rel))
    k = S['keys']
    p_rel = np.array(k.location); r_rel = np.array(k.rotation_euler)
    i_land = F(t_land) - rf.frames[0]
    m_land = world_mat(rf, 'RightHand', i_land)
    land = m_land[:3, :3] @ np.array([0.0, 0.075, 0.0]) + m_land[:3, 3] + up * 0.03
    for f in range(F(t_rel) + 1, F(t_land) + 1):
        u = (f - F(t_rel)) / (F(t_land) - F(t_rel))
        p = p_rel * (1 - u) + land * u; p[2] = p_rel[2] * (1 - u * u) + land[2] * u * u   # falls (gravity)
        k.location = Vector(p); k.rotation_euler = Euler((r_rel[0] + u * 0.9, r_rel[1], r_rel[2] + u * 0.4))
        k.keyframe_insert('location', frame=f); k.keyframe_insert('rotation_euler', frame=f)
    # lying in his palm (keys flat), following the hand as it closes
    for f in range(F(t_land) + 1, f1 + 3):
        i = f - rf.frames[0]
        m = world_mat(rf, 'RightHand', i)
        p = m[:3, :3] @ (np.linalg.inv(m_land[:3, :3]) @ (land - m_land[:3, 3])) + m[:3, 3]
        k.location = Vector(p); k.rotation_euler = Euler((r_rel[0] + 0.9 + math.pi / 2 * 0.0, r_rel[1], r_rel[2] + 0.4))
        k.keyframe_insert('location', frame=f); k.keyframe_insert('rotation_euler', frame=f)
    # camera: over her right shoulder (between her and the car), orbiting left->right,
    # pushing toward the palm for the drop
    G3 = np.array([G[0], G[1], 0])
    mid = np.array([G[0], (G[1] + fool_at[1]) / 2, 0])
    def pos(u):
        # starts behind her right shoulder, orbits round to a 3/4 side view of the hand-over
        e = ease_out(u)
        ang = math.radians(-35 - 50 * e)          # around the midpoint; 0 = behind her (+Y)
        rad = 2.3 - 0.35 * e
        return mid + np.array([math.sin(ang) * rad, math.cos(ang) * rad, 1.60 - 0.20 * e])
    def look(u):
        a = np.array([fool_at[0], fool_at[1], 1.30]); b = palm_c + np.array([0, 0, 0.05])
        return lerp(a, b, ease_io(np.clip((u - 0.05) / 0.45, 0, 1)))
    key_cam(cam, f0, f1, pos, look, lens_fn=lambda u: 28 + 10 * ease_out(u))
    return f0, f1, res


def hands_on_surface(res, S, f_start, h=0.93):
    """crouched hiding: both palms rest flat ON car B's side (ray-cast), fingers up"""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    w = np.ones(len(res.M))
    for side in ('Left', 'Right'):
        sh = P[:, T.map[side + 'Arm']].mean(0)
        hit, loc, nrm, *_ = sc.ray_cast(dg, Vector((sh[0], sh[1], h)), Vector((0, 1, 0)), distance=2.0)
        if not hit: continue
        loc = np.array(loc); nrm = np.array(nrm)
        # wrist 7 cm below the palm centre, 2.5 cm off the surface
        if 'LeftHandIndex1' in T.bi or side + 'HandIndex1' in T.bi and T.arm.get(side + '_palm'):
            pass
        tgt = loc + nrm * 0.03 - np.array([0, 0, 0.07])
        if T.arm.get(side + '_palm') is not None:
            carpose.hand_on(res, side, tgt, np.array([0, 0, 1.0]) + nrm * 0.2, -nrm, w)
        else:
            anim.arm_to(res, side, tgt, w)
    anim.rewrite(res)


# ---------------------------------------------------------------------------
def seat_all(S, fs, n, who=('fool', 'teen', 'cool')):
    """the three idiots seated in car A: Fool driver (drive clip, left hand on the
    wheel rim), teen front passenger, Cool Man rear left. Returns res dict."""
    C = S['C']; A = S['A']
    res = {}
    if 'fool' in who:
        r, a, m = C['fool']
        res['fool'] = rf = carpose.seated(r, a, A, 'driver', fs, n, clip=('drive', 1.0))
        wheel_left_hand(S, rf)
        carpose.blend_curls(rf, 'Right', 'relaxed', 'relaxed', np.ones(len(rf.M)))
        anim.rewrite(rf)
    if 'teen' in who:
        r, a, m = C['teen']
        res['teen'] = carpose.seated(r, a, A, 'front_pass', fs, n, clip=('tv_channel_surf', 2.0))
    if 'cool' in who:
        r, a, m = C['cool']
        res['cool'] = carpose.seated(r, a, A, 'rear_left', fs, n, clip=('tv_channel_surf', 4.0), rear=True)
    return res


def wheel_rim_point(S, clock_deg):
    """car-local point on the rim; clock_deg measured from 12 o'clock toward the
    driver's left (10 o'clock = 60)"""
    W = S['wheel']; c, nrm, rad = W['center'], W['normal'], W['radius']
    up = np.array([0, 0, 1.0]); up = up - (up @ nrm) * nrm; up /= np.linalg.norm(up)
    left = np.cross(nrm, up)
    if left[0] < 0: left = -left
    ur = math.cos(math.radians(clock_deg)) * up + math.sin(math.radians(clock_deg)) * left
    return c + rad * ur, ur, nrm


def wheel_left_hand(S, rf, w=None):
    A = S['A']
    rim, ur, nrm = wheel_rim_point(S, 60)
    wrist = rim - ur * 0.085 + nrm * 0.035
    w = np.ones(len(rf.M)) if w is None else w
    carpose.hand_on(rf, 'Left', carpose.L2W(A, wrist), carpose.L2Wdir(A, ur), carpose.L2Wdir(A, -nrm), w)
    carpose.blend_curls(rf, 'Left', 'relaxed', 'rim', w)


def door_anim(S, key, keys):
    """keys: [(t, angle)], bezier eased"""
    for t, ang in keys:
        sb.open_door(S['A'], key, F(t), ang)


def slam(S, key, t_shut, from_ang=68):
    door_anim(S, key, [(t_shut - 0.22, from_ang), (t_shut, 0.0), (t_shut + 0.06, 1.5), (t_shut + 0.12, 0.0)])


def run_seq(n_sec, start=0.6):
    """CMU 143_42 runs forward then turns back after ~2 s: use its forward part only,
    then loop the one-stride run clip"""
    end = 1.9
    seq = mocap.Sequence(); seq.add('run', start=min(start, 1.2), end=end)
    rest = n_sec - (end - min(start, 1.2))
    while rest > 0:
        seq.add('run_short', start=0.0, end=0.8, blend=0.15, turn=-11); rest -= 0.65
    return seq


def s3a(S, cam):
    f0, f1 = frames('s3a'); fs = f0 - 8; n = f1 - fs + 4
    C = S['C']; res = {}
    plan = {'fool': ((-0.55, -4.55), (-0.45, -1.75)), 'cool': ((1.3, -4.5), (0.55, -1.8)),
            'teen': ((-1.55, -4.85), (-1.5, -1.9))}
    for k, (st, en) in plan.items():
        r, a, m = C[k]
        res[k] = anim.apply_seq(r, a, run_seq(n / 30 + 0.5, 1.0), fs, at=st, heading=heading_to(st, en))
    fool_hands_relaxed(res['fool']); anim.rewrite(res['fool'])
    door_anim(S, 'FL', [(4.55, 0), (4.85, 62)])
    door_anim(S, 'RL', [(4.62, 0), (4.87, 58)])
    key_cam(cam, f0, f1,
            lambda u: lerp((3.2, -7.4, 1.15), (2.2, -7.0, 1.25), ease_out(u)),
            lambda u: lerp((-0.6, -3.4, 0.85), (-0.5, -2.0, 0.90), ease_out(u)),
            lens_fn=lambda u: 22)
    return f0, f1, res


def s3b(S, cam):
    f0, f1 = frames('s3b'); fs = f0 - 4; n = f1 - fs + 4
    res = seat_all(S, fs, n)
    slam(S, 'FL', 5.00); slam(S, 'RL', 5.12, 58); slam(S, 'FR', 5.20, 60)
    key_cam(cam, f0, f1,
            lambda u: lerp((-1.9, -5.0, 1.35), (-1.2, -4.1, 1.3), ease_out(u)),
            lambda u: lerp((0.0, -1.0, 0.95), (0.05, -1.0, 1.0), ease_out(u)),
            lens_fn=lambda u: 26)
    return f0, f1, res


def knob_world(S, frames_):
    sc = bpy.context.scene; out = []
    for f in frames_:
        sc.frame_set(f); out.append(np.array(S['gear']['knob'].matrix_world.translation))
    return np.array(out)


def right_hand_on_knob(S, rf, w, fs):
    A = S['A']
    N = len(rf.M)
    kn = knob_world(S, range(fs, fs + N))
    fd = carpose.L2Wdir(A, (0, -1, 0)); fd = fd / np.linalg.norm(fd)
    wr = kn - fd[None] * 0.075 + np.array([0, 0, 0.026 + 0.03])
    carpose.hand_on(rf, 'Right', wr, fd + np.array([0, 0, -0.25]), np.array([0, 0, -1.0]), w)


def s4(S, cam):
    """macro: the gear stick and the clutch pedal; his right hand lands on the knob"""
    f0, f1 = frames('s4'); fs = f0 - 4; n = f1 - fs + 4
    res = seat_all(S, fs, n, who=('fool',))
    rf = res['fool']; A = S['A']
    w = anim.ramp(rf, F(5.95), F(6.30))
    right_hand_on_knob(S, rf, w, fs)
    carpose.blend_curls(rf, 'Right', 'relaxed', 'knob', anim.ramp(rf, F(6.15), F(6.40)))
    # left foot pushes the clutch in
    clutch = S['pedals']['clutch']
    pad = np.array(clutch[1].matrix_world.translation)
    wl = anim.ramp(rf, F(5.62), F(5.95))
    anim.leg_to(rf, 'Left', pad + carpose.L2Wdir(A, (0, 0.10, 0.05)), wl)
    anim.rewrite(rf)
    piv = clutch[0]
    piv.rotation_euler = (0, 0, 0); piv.keyframe_insert('rotation_euler', frame=F(5.75))
    piv.rotation_euler = (math.radians(-14), 0, 0); piv.keyframe_insert('rotation_euler', frame=F(6.0))
    kn = np.array(S['gear']['knob'].matrix_world.translation)
    pd = pad
    def pos(u):
        e = ease_out(u)
        a = carpose.L2W(A, (-0.42, -0.30, 1.10)); b = kn + carpose.L2Wdir(A, (-0.20, 0.17, 0.10))
        return lerp(a, b, e)
    def look(u):
        e = ease_out(u)
        return lerp((kn + pd) / 2, kn - np.array([0, 0, 0.03]), e)
    key_cam(cam, f0, f1, pos, look, lens_fn=lambda u: 20 + 8 * ease_out(u))
    return f0, f1, res


def s5(S, cam):
    """through the windshield, pulling back: the Fool yanks the stick back and forth,
    the others shout and point, the car lurches and stalls"""
    f0, f1 = frames('s5'); fs = f0 - 4; n = f1 - fs + 4
    A = S['A']
    piv = S['gear']['pivot']
    # stick yanking: forward/back and sideways, 2.4 Hz, eased in, stops at the stall
    for f in range(fs, fs + n):
        t = (f - 1) / 30
        e = np.clip((t - 7.10) / 0.25, 0, 1) * np.clip((8.55 - t) / 0.2, 0, 1)
        ax = math.radians(13) * math.sin((t - 7.1) * 2 * math.pi * 2.4) * e
        ay = math.radians(7) * math.sin((t - 7.1) * 2 * math.pi * 1.2 + 0.6) * e
        piv.rotation_euler = (ax - math.radians(0), ay, 0); piv.keyframe_insert('rotation_euler', frame=f)
    car_lurch(S, 8.30, 8.62)
    res = seat_all(S, fs, n)
    rf = res['fool']
    w = np.ones(len(rf.M))
    right_hand_on_knob(S, rf, w, fs)
    carpose.blend_curls(rf, 'Right', 'knob', 'knob', w)
    anim.rewrite(rf)
    # teen points at the stick with his left hand, Cool Man points forward between the seats
    kn = knob_world(S, [F(7.6)])[0]
    rt = res['teen']; wt = anim.ramp(rt, F(7.25), F(7.55))
    anim.arm_to(rt, 'Left', kn + np.array([0, 0, 0.22]) + carpose.L2Wdir(A, (-0.12, 0.05, 0)), wt)
    anim.rewrite(rt)
    rc = res['cool']; wc = anim.ramp(rc, F(7.45), F(7.80))
    anim.arm_to(rc, 'Right', carpose.L2W(A, (0.08, -0.15, 1.12)), wc)
    anim.rewrite(rc)
    for k, t0 in (('teen', 7.3), ('cool', 7.5)):
        mouth(S['C'][k], [(t0, 0), (t0 + 0.1, 0.9), (8.2, 0.7), (8.5, 0.2)])
    key_cam(cam, f0, f1,
            lambda u: carpose.L2W(A, lerp((0.05, -1.45, 1.62), (0.15, -2.9, 1.98), ease_out(u))),
            lambda u: carpose.L2W(A, lerp((0.08, -0.35, 0.98), (0.05, -0.2, 0.98), ease_out(u))),
            lens_fn=lambda u: 26 + 3 * ease_out(u))
    return f0, f1, res


def mouth(char, keys):
    r, a, m = char
    for o in m:
        sk = o.data.shape_keys
        if not sk: continue
        for nm in ('mouthOpen', 'jawOpen', 'viseme_aa'):
            kb = sk.key_blocks.get(nm)
            if kb:
                for t, v in keys:
                    kb.value = v; kb.keyframe_insert('value', frame=F(t))
                break


def car_lurch(S, t_jerk, t_stall):
    """car jerks forward 10 cm with a nose dip, rocks back, stalls"""
    root = S['A']['root']
    base = root.location.copy(); rx = 0.0
    fwd = Vector(carpose.L2Wdir(S['A'], (0, -1, 0)))
    for t, d, pitch in ((t_jerk - 0.05, 0.0, 0.0), (t_jerk + 0.12, 0.10, -1.4), (t_jerk + 0.25, 0.09, 0.8),
                        (t_stall, 0.10, -0.6), (t_stall + 0.12, 0.10, 0.3), (t_stall + 0.3, 0.10, 0.0)):
        root.location = base + fwd * d
        root.rotation_euler.x = math.radians(pitch)
        root.keyframe_insert('location', frame=F(t)); root.keyframe_insert('rotation_euler', frame=F(t))


def exhaust_puff(S, t, n=5):
    A = S['A']
    pipe = carpose.L2W(A, (0.5 * sb.K, 2.95 * sb.K, 0.24))
    back = carpose.L2Wdir(A, (0, 1, 0))
    m = bpy.data.materials.new('Smoke'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    vol = nt.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Color'].default_value = (0.85, 0.85, 0.86, 1)
    noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 3.0
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.45
    grad = nt.nodes.new('ShaderNodeTexGradient'); grad.gradient_type = 'SPHERICAL'
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Object'], grad.inputs['Vector']); nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(grad.outputs['Fac'], mul.inputs[0]); nt.links.new(noise.outputs['Fac'], mul.inputs[1])
    nt.links.new(mul.outputs[0], ramp.inputs['Fac'])
    dens = nt.nodes.new('ShaderNodeMath'); dens.operation = 'MULTIPLY'; dens.inputs[1].default_value = 14.0
    nt.links.new(ramp.outputs['Color'], dens.inputs[0]); nt.links.new(dens.outputs[0], vol.inputs['Density'])
    nt.links.new(vol.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
    for i in range(n):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
        o = bpy.context.object; o.name = f'puff{i}'; o.data.materials.append(m); o.visible_shadow = False
        rnd = np.random.default_rng(i)
        t0 = t + i * 0.04
        d = back * (0.15 + 0.35 * i / n) + np.array([rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), 0.05 + 0.06 * i])
        o.location = Vector(pipe); o.scale = (0.01,) * 3
        o.keyframe_insert('location', frame=F(t0)); o.keyframe_insert('scale', frame=F(t0))
        o.location = Vector(pipe + d); o.scale = (0.22 + 0.05 * i,) * 3
        o.keyframe_insert('location', frame=F(t0 + 0.4)); o.keyframe_insert('scale', frame=F(t0 + 0.4))
        o.location = Vector(pipe + d * 1.8 + np.array([0, 0, 0.25])); o.scale = (0.45 + 0.08 * i,) * 3
        o.keyframe_insert('location', frame=F(t0 + 1.3)); o.keyframe_insert('scale', frame=F(t0 + 1.3))
        anim.key_visibility([o], frame_on=F(t0), frame_off=F(t0 + 1.35))


GRANNY_WATCH = (4.15, -2.35)


def arms_crossed(res, w, face_dir=None):
    """old lady: forearms folded across her waist, each hand resting ON the other forearm"""
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    ch = (P[:, T.map['Spine2']] + P[:, T.map['Spine1']]) / 2
    l = P[:, T.map['LeftArm']] - P[:, T.map['RightArm']]; l /= np.linalg.norm(l, axis=1, keepdims=True)
    fw = np.cross(np.array([0, 0, 1.0])[None], l); fw /= np.linalg.norm(fw, axis=1, keepdims=True)
    fw = -fw if (fw[0] @ (P[0, T.map['Head']] - P[0, T.map['Neck']])) < -0.5 else fw
    # make fw point out of the chest (toward the face direction)
    if face_dir is not None:
        fd = np.array([face_dir[0], face_dir[1], 0.0]); fd /= np.linalg.norm(fd)
        s = np.sign((fw * fd[None]).sum(1, keepdims=True)); s[s == 0] = 1; fw = fw * s
    tr = ch + l * 0.05 + fw * 0.21 - np.array([0, 0, 0.10])
    tl = ch - l * 0.05 + fw * 0.23 - np.array([0, 0, 0.07])
    anim.arm_to(res, 'Right', tr, w); anim.arm_to(res, 'Left', tl, w)


def head_shake(res, t0, t1, deg=6, cycles=2):
    T = res.T
    fr = np.arange(len(res.M)) + res.frames[0]
    t = (fr - 1) / 30
    e = np.clip((t - t0) / (t1 - t0), 0, 1)
    env = np.sin(e * math.pi)
    ang = np.radians(deg) * np.sin(e * 2 * math.pi * cycles) * env
    R = mocap.rot_axis('Z', ang)
    i = T.map['Neck']
    for j in anim.descendants(T, i):
        # rotate about the neck joint: rotations only (positions come from FK)
        res.M[:, j] = R @ res.M[:, j]


def granny_watching(S, fs, n, shake=None):
    g = S['C']['granny']
    seq = idle_seq(n / 30 + 0.4, 'idle_still', 3.0)
    res = anim.apply_seq(g[0], g[1], seq, fs, at=GRANNY_WATCH, heading=heading_to(GRANNY_WATCH, (0.2, -0.3)))
    arms_crossed(res, np.ones(len(res.M)), face_dir=np.array((0.2, -0.3)) - np.array(GRANNY_WATCH))
    if shake: head_shake(res, *shake)
    anim.rewrite(res)
    return res


def s6(S, cam):
    f0, f1 = frames('s6'); fs = f0 - 4; n = f1 - fs + 4
    car_lurch(S, 9.00, 9.30)
    exhaust_puff(S, 9.05)
    res = seat_all(S, fs, n)
    res['granny'] = granny_watching(S, fs, n)
    key_cam(cam, f0, f1,
            lambda u: lerp((6.2, 0.7, 0.30), (5.2, 0.1, 1.35), ease_out(u)),
            lambda u: lerp((2.6, 0.0, 0.55), (2.4, -0.2, 0.75), ease_out(u)),
            lens_fn=lambda u: 26)
    return f0, f1, res


def s7(S, cam):
    f0, f1 = frames('s7'); fs = f0 - 4; n = f1 - fs + 4
    res = seat_all(S, fs, n)
    res['granny'] = granny_watching(S, fs, n, shake=(11.0, 11.8))
    G = np.array([GRANNY_WATCH[0], GRANNY_WATCH[1], 0])
    fdir = np.array([0.2, -0.3, 0]) - G; fdir /= np.linalg.norm(fdir)
    def pos(u):
        e = ease_out(u)
        ang = math.radians(130 - 14 * e)        # orbit (other way than s2) in front of her, car corner in the foreground
        c, s_ = math.cos(ang), math.sin(ang)
        d = np.array([fdir[0] * c - fdir[1] * s_, fdir[0] * s_ + fdir[1] * c, 0])
        return G + d * (3.0 - 0.3 * e) + np.array([0, 0, 1.15])
    key_cam(cam, f0, f1, pos, lambda u: G + np.array([0, 0, 0.85]) + fdir * 0.6, lens_fn=lambda u: 19 + 3 * ease_out(u))
    return f0, f1, res


RUN = {'fool': ((0.1, -1.95), 12.62), 'cool': ((1.0, -2.0), 12.72), 'teen': ((-0.6, -2.45), 12.80)}


def runners(S, fs, n):
    C = S['C']; res = {}
    for k, (st, t0) in RUN.items():
        r, a, m = C[k]
        f_start = F(t0) - 6
        nn = fs + n - f_start
        res[k] = anim.apply_seq(r, a, run_seq(nn / 30 + 0.3, 0.8), f_start, at=st, heading=0)
        # glance back over the shoulder once
        T = res[k].T
        tg = {'fool': 13.25, 'cool': 13.6, 'teen': 13.9}[k]
        fr = np.arange(len(res[k].M)) + res[k].frames[0]
        t = (fr - 1) / 30
        env = np.sin(np.clip((t - tg) / 0.55, 0, 1) * math.pi)
        R = mocap.rot_axis('Z', np.radians(55) * env)
        for j in anim.descendants(T, T.map['Neck']):
            res[k].M[:, j] = R @ res[k].M[:, j]
        if k == 'fool': fool_hands_relaxed(res[k])
        anim.rewrite(res[k])
        # seated until the jump-out frame: hidden before, inside the car the seated copy is used
        anim.key_visibility([o for o in [r] + list(r.children_recursive) if o.type == 'MESH'], frame_on=F(t0) - 6)
    return res


def s8a(S, cam):
    f0, f1 = frames('s8a'); fs = f0 - 4; n = f1 - fs + 4
    res = seat_all(S, fs, n)
    door_anim(S, 'FL', [(12.36, 0), (12.52, 72)]); door_anim(S, 'RL', [(12.42, 0), (12.58, 66)])
    door_anim(S, 'FR', [(12.46, 0), (12.62, 70)])
    res['granny'] = granny_watching(S, fs, n)
    key_cam(cam, f0, f1,
            lambda u: lerp((-3.2, -4.6, 1.15), (-2.7, -3.9, 1.15), ease_out(u)),
            lambda u: lerp((0.0, -1.0, 0.95), (0.1, -1.1, 0.95), ease_out(u)),
            lens_fn=lambda u: 22)
    return f0, f1, res


def s8b(S, cam):
    f0, f1 = frames('s8b'); fs = f0 - 4; n = f1 - fs + 30
    for kk, a in (('FL', 72), ('RL', 66), ('FR', 70)):
        door_anim(S, kk, [(12.0, a)])
    res = runners(S, fs, n)
    res['granny'] = granny_watching(S, fs, n)
    # camera ahead of the runners, retreating at their speed, slightly low
    P = {k: anim.joint(v, 'Hips') for k, v in res.items() if k != 'granny'}
    def grp(f):
        pts = []
        for k, v in res.items():
            if k == 'granny': continue
            i = min(max(f - v.frames[0], 0), len(v.M) - 1); pts.append(P[k][i])
        return np.mean(pts, 0)
    def pos(u):
        f = int(round(f0 + u * (f1 - f0)))
        g = grp(f)
        return g + np.array([0.3 + 0.8 * u, -5.2 + 0.3 * ease_out(u), 0.05 - 0.2 * u])
    def look(u):
        f = int(round(f0 + u * (f1 - f0)))
        return grp(f) + np.array([0, 0, 0.1])
    key_cam(cam, f0, f1, pos, look, lens_fn=lambda u: 22)
    return f0, f1, res


def s9(S, cam):
    f0, f1 = frames('s9'); fs = f0 - 4; n = f1 - fs + 4
    for kk, a in (('FL', 72), ('RL', 66), ('FR', 70)):
        door_anim(S, kk, [(12.0, a)])
    res = runners(S, fs, n)
    res['granny'] = granny_watching(S, fs, n)
    G = np.array([GRANNY_WATCH[0], GRANNY_WATCH[1], 0.9])
    def pos(u):
        e = ease_out(u)
        return lerp((5.6, 2.2, 2.0), (5.0, 6.5, 11.0), e)
    def look(u):
        e = ease_io(u)
        return lerp(G + np.array([-0.6, -1.5, 0]), (0.8, -12.0, 0.4), 0.5 * e)
    key_cam(cam, f0, f1, pos, look, lens_fn=lambda u: 24 + 4 * u, roll_fn=lambda u: -6 * ease_io(u))
    return f0, f1, res
