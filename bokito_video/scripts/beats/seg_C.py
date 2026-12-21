"""Bokito video - SEGMENT C, 31.2-61.4 s (beats 5-8), set zoo_rotterdam (BEATS.md).
Yvonne and her husband at the Rotterdam viewing glass, her right palm flat ON the glass, the stare, Bokito staring back,
the dream bubble (dream picture rendered here, in this set), her toothy grin, his head lowering + one chest beat, the
keeper's warning, she ignores him and smiles at the glass again.
usage (bpy venv):
  python seg_C.py -- stills [names...]      key-moment stills -> stills/segC_<t>s_<what>.png + wip/segC_*.jpg
  python seg_C.py -- frames <f0> <f1> <dir>  render frames (skip existing)
  python seg_C.py -- scan                    every-frame checks (mocap.check, contacts, camera)
  python seg_C.py -- dream                   the dream picture (dream/dream_staring.png + wip copy)
  python seg_C.py -- probe <out.png> <t> <cam x y z> <tgt x y z> <lens>   quick low-res look
Frames are VIDEO frames: frame = 1 + round(t * 30); this segment covers F0..F1 (31.2-61.4 s)."""
import bpy, sys, os, math, json, time, types, shutil
import numpy as np
from mathutils import Vector, Matrix, Quaternion
REPO = '/home/user/My-videos/'
BK = REPO + 'bokito_video/'
sys.path[:0] = [BK + 'scripts', BK + 'scripts/sets', BK + 'facecap', REPO + 'mocap']

# apply_face smooths its curves with scipy.ndimage.gaussian_filter1d; scipy isn't in the bpy venv: a numpy stand-in
try:
    import scipy.ndimage  # noqa
except ImportError:
    def _gf1d(x, sigma, axis=0, mode='nearest'):
        x = np.asarray(x, float); r = max(1, int(round(4 * sigma)))
        k = np.exp(-0.5 * (np.arange(-r, r + 1) / max(sigma, 1e-6)) ** 2); k /= k.sum()
        xm = np.moveaxis(x, axis, 0); pad = np.concatenate([np.repeat(xm[:1], r, 0), xm, np.repeat(xm[-1:], r, 0)], 0)
        out = np.stack([np.convolve(pad[:, j], k, mode='valid') for j in range(pad.shape[1])], 1) if pad.ndim == 2 else np.convolve(pad, k, mode='valid')
        return np.moveaxis(out, 0, axis)
    _sp = types.ModuleType('scipy'); _nd = types.ModuleType('scipy.ndimage'); _nd.gaussian_filter1d = _gf1d; _sp.ndimage = _nd
    sys.modules['scipy'] = _sp; sys.modules['scipy.ndimage'] = _nd

FPS = 30
PF = '/mnt/project-files/bokito_video/'
FACECAP = PF + 'facecap_json/'
STILLS, WIP = PF + 'stills/', PF + 'wip/'
T0, T1 = 31.2, 61.4


def F(t): return 1 + int(round(t * FPS))


F0, F1 = F(T0), F(T1)          # 937 .. 1843
A0 = F0 - 12                   # animation starts a little early (dissolve + blends)
A1 = F1 + 6
WORDS = json.load(open(PF + 'voice_final_words.json'))


def W(word, after=30.0):
    """start time of the first `word` at or after `after` s"""
    return next(a for a, b, w in WORDS if w == word and a >= after - 1e-6)


# key word times (s) from the forced alignment
TW = dict(enclosure=W('enclosure'), husband=W('husband'), visit=W('visit'), press=W('press', 38), hand=W('hand', 38),
          flat=W('flat', 38), glass=W('glass', 40), stare=W('stare', 41), eyes=W('eyes', 42), smile=W('smile', 43),
          convinced=W('convinced', 45), bond=W('bond', 46), gorilla=W('gorilla', 49), staring=W('staring', 49),
          teeth=W('teeth', 51), love=W('love', 52), challenge=W('challenge', 53), zookeepers=W('zookeepers', 54),
          warned=W('warned', 56), touching=W('touching', 57), looking=W('looking', 58), eyes2=W('eyes', 59),
          ignored=W('ignored', 60))


# ---------------------------------------------------------------- staging (world metres; set built at the origin)
HEAD_YV = 180.0                         # Yvonne faces the glass (+Y)
HUSB_AT, HUSB_HEAD = (-0.95, -10.72), 166.0     # husband on her left, turned a little toward Bokito
KEEP_FROM, KEEP_HEAD = (3.02, -13.31), 226.0   # keeper walks up the visitor path from behind her right shoulder, stops ~(1.15, -11.5)


def idle_seq(clip, total, offset=1.0, piece=4.5, blend=0.45):
    """a long calm idle made of overlapping pieces of one clip (never frozen)"""
    import mocap
    b = mocap.load_clip(clip); L = (len(b.local) - 1) * b.frame_time
    seq = mocap.Sequence(fps=FPS); t = 0.0; i = 0
    while t < total + 0.5:
        st = (offset + 2.9 * i) % max(0.1, L - piece - 0.2)
        seq.add(clip, start=st, end=st + piece, blend=0.0 if i == 0 else blend)
        t += piece - (0 if i == 0 else blend); i += 1
    return seq


def glass_look():
    """the viewing glass reads as glass but stays normal: a faint sheen / sky reflection, light smudges, and a greasy
    hand print where her palm rests (UV: 1 unit = 1.6 m from the panel's left edge x -1.96, bottom z 0.34)"""
    import zoo_kit as K
    u = ((0.215 + 1.96) / 1.6) % 1.0; v = (1.38 - 0.34) / 1.6
    img = K.handprint_image('segC_handprints', prints=((0.30, 0.42, 0.9, 0.0), (0.62, 0.55, 1.0, 0.3), (0.47, 0.18, 0.7, -0.2),
                                                         (0.80, 0.30, 0.85, 0.15), (u, v, 1.0, 0.12)))
    for m in bpy.data.materials:
        if not m.name.startswith('zr_glass') or not m.use_nodes: continue
        for nd in m.node_tree.nodes:
            if nd.type == 'TEX_IMAGE': nd.image = img
            if nd.type == 'BSDF_PRINCIPLED' and nd.inputs['Transmission Weight'].default_value > 0.99:
                nt = m.node_tree; nd.inputs['IOR'].default_value = 1.45
                geo = nt.nodes.new('ShaderNodeNewGeometry'); sx = nt.nodes.new('ShaderNodeSeparateXYZ')
                mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
                mr.inputs['From Min'].default_value = 0.9; mr.inputs['From Max'].default_value = 2.4
                mr.inputs['To Min'].default_value = 0.9; mr.inputs['To Max'].default_value = 1.3
                nt.links.new(geo.outputs['Position'], sx.inputs[0]); nt.links.new(sx.outputs['Z'], mr.inputs['Value'])
                nt.links.new(mr.outputs['Result'], nd.inputs['Specular IOR Level'])
            if nd.type == 'MATH' and nd.operation == 'MULTIPLY': nd.inputs[1].default_value = 0.4


def shirt_tone(c):
    """Jake's white shirt -> off-white with its own shading (it read flat white)"""
    for o in c['ms']:
        if 'Shirt' not in o.name: continue
        for sl in o.material_slots:
            m = sl.material
            if not m or not m.use_nodes: continue
            nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not b: continue
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
            mx.inputs[7].default_value = (0.80, 0.78, 0.74, 1)
            if b.inputs['Base Color'].links: nt.links.new(b.inputs['Base Color'].links[0].from_socket, mx.inputs[6])
            else: mx.inputs[6].default_value = b.inputs['Base Color'].default_value
            nt.links.new(mx.outputs[2], b.inputs['Base Color'])
            if not b.inputs['Roughness'].links: b.inputs['Roughness'].default_value = 0.75
            b.inputs['Sheen Weight'].default_value = 0.3


def build(quick=False, motion_only=False):
    """the whole segment: set, cast, motion, faces, effects, camera. Returns dict X."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.fps = FPS
    import zoo_rotterdam as Z, zoo_kit as K
    t0 = time.time()
    S = Z.build((0.0, 0.0, 0.0), dense_grass=not quick); sun = Z.look(sc)
    K.render_settings(sc, samples=64)
    glass_look()
    print('SET built %.0f s' % (time.time() - t0), flush=True)
    import bk_cast as C
    X = dict(sc=sc, S=S, sun=sun)
    X['yv'] = C.yvonne(); sc.render.fps = FPS
    X['hb'] = C.husband(); sc.render.fps = FPS; shirt_tone(X['hb'])
    X['kp'] = C.keeper(0); sc.render.fps = FPS
    X['g'] = C.gorilla(1.0); sc.render.fps = FPS
    for im in bpy.data.images:          # the gorilla's textures are colour maps (bk_faces / test_effects do the same)
        if im.name.startswith('Image_0'): im.colorspace_settings.name = 'sRGB'
    sc.frame_start, sc.frame_end = A0, A1
    motion(X)
    if not motion_only:
        looks(X); faces(X); camera(X); gorilla_light(X); bubble(X)
    return X


def place_rig(arm, at, heading):
    """stand the rig (rest pose) with its hips over `at`, facing `heading` (0 = -Y, 90 = +X), by moving its top object.
    (mocap.apply's own at/heading misplaces rigs whose rest heading isn't 0, e.g. Jake: so place first, apply with None)"""
    import mocap
    if arm.animation_data: arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    T = mocap.Target(arm); base = Vector(T.head('Hips')); psi = mocap.rest_heading(T)
    top = arm
    while top.parent is not None: top = top.parent
    piv = Matrix.Translation(base)
    top.matrix_world = Matrix.Translation(Vector((at[0] - base.x, at[1] - base.y, 0))) @ piv @ \
        Matrix.Rotation(math.radians(heading - psi), 4, 'Z') @ piv.inverted() @ top.matrix_world
    bpy.context.view_layer.update()


def detrend(T, M, hips, sigma_s=2.5, fix_yaw=True):
    """take out the slow drift (position and heading) that chained idle pieces build up; keeps the small sways"""
    import mocap
    sig = sigma_s * FPS
    hips = hips.copy(); sm = _gf1d_(hips[:, :2], sig); hips[:, :2] -= sm - sm[0]
    if fix_yaw:
        P = mocap.target_fk(T, M, hips); sd = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
        yaw = np.unwrap(np.arctan2(sd[:, 1], sd[:, 0])); ys = _gf1d_(yaw[:, None], sig)[:, 0]; dy = ys - ys[0]
        M = np.einsum('fij,fbjk->fbik', rot_z(-dy), M)
    return M, hips


def _gf1d_(x, sigma):
    gf = sys.modules['scipy.ndimage'].gaussian_filter1d if 'scipy.ndimage' in sys.modules else None
    if gf is None:
        import scipy.ndimage; gf = scipy.ndimage.gaussian_filter1d
    return gf(np.asarray(x, float), sigma, axis=0, mode='nearest')


def apply_at(arm, seq, at, heading, start=None, floor=0.0, drift=True, hips_fn=None, **kw):
    """mocap.apply with the rig placed first, the idle drift taken out, then the feet planted"""
    import mocap
    place_rig(arm, at, heading)
    res = mocap.apply(arm, seq, start_frame=A0 if start is None else start, at=None, heading=None, floor_z=floor, plant_feet=False, **kw)
    M, hips = (detrend(res.T, res.M, res.hips, sigma_s=1.2) if drift else (res.M, res.hips))
    if hips_fn is not None: hips = hips_fn(hips)
    M, hips, info = mocap.foot_plant(res.T, M, hips, FPS, floor)
    res.M, res.hips = M, hips; res.info.update(info)
    mocap.write_action(res.T, M, hips, res.frames[0], arm.name + '_segC')
    res.action = arm.animation_data.action
    return res


def _ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def env(frames, keys):
    """piecewise smooth envelope over video frames: keys = [(t, value), ...] (eased between keys)"""
    t = (np.asarray(frames, float) - 1) / FPS; out = np.full(len(t), float(keys[0][1]))
    for (ta, va), (tb, vb) in zip(keys, keys[1:]):
        m = (t >= ta) & (t <= tb); out[m] = va + (vb - va) * _ease((t[m] - ta) / max(1e-6, tb - ta))
    out[t > keys[-1][0]] = keys[-1][1]
    return out


def rot_z(ang):
    """[F,3,3] rotations about world Z by ang[F] radians"""
    c, s_ = np.cos(ang), np.sin(ang); R = np.zeros((len(ang), 3, 3))
    R[:, 0, 0] = c; R[:, 0, 1] = -s_; R[:, 1, 0] = s_; R[:, 1, 1] = c; R[:, 2, 2] = 1
    return R


def sub_of(T, name):
    i0 = T.map[name]; out = []
    for i in T.order:
        p = i
        while p >= 0 and p != i0: p = T.parent[p]
        if p == i0: out.append(i)
    return out


def rotate_sub(T, M, hips, name, R):
    """turn bone `name` and everything below it by per-frame world rotations R[F,3,3] about its own head"""
    sub = sub_of(T, name); M = M.copy()
    M[:, sub] = np.einsum('fij,fbjk->fbik', R, M[:, sub])
    return M


def hand_frame(T, side):
    """rest: unit finger direction e1, palm normal n (pointing out of the palm), across-palm e2 (world)"""
    h, m1, i1, p1 = (T.map[side + k] for k in ('Hand', 'HandMiddle1', 'HandIndex1', 'HandPinky1'))
    vf = T.H[m1] - T.H[h]; vt = T.H[i1] - T.H[p1]
    e1 = vf / np.linalg.norm(vf)
    n = np.cross(vf, vt) * (-1.0 if side == 'Right' else 1.0); n /= np.linalg.norm(n)
    e2 = np.cross(n, e1)
    return e1, e2, n


def fingers(T, side):
    return [T.map[k] for k in T.map if k.startswith(side + 'Hand') and k != side + 'Hand' and not k.endswith('_End')]


def finger_close(T, side, nrm, k_fing=0.8, k_thumb=0.45, curl_deg=0.0):
    """rest-space rotations that bring the rest pose's spread fingers together beside the middle finger (and the thumb
    in toward the index), with a slight natural bend: a relaxed flat palm. {bone index: 3x3 (world rest frame)}"""
    import mocap
    def proj(v): v = v - nrm * (v @ nrm); return v / (np.linalg.norm(v) + 1e-9)
    def chain(f): return [T.map[side + 'Hand' + f + str(k)] for k in (1, 2, 3) if (side + 'Hand' + f + str(k)) in T.map]
    mid = chain('Middle'); dm = proj(T.H[mid[1]] - T.H[mid[0]]) if len(mid) > 1 else None
    out = {}
    if dm is None: return out
    for f, kk in (('Index', k_fing), ('Ring', k_fing), ('Pinky', k_fing), ('Thumb', k_thumb), ('Middle', 0.0)):
        ch = chain(f)
        if len(ch) < 2: continue
        d = proj(T.H[ch[1]] - T.H[ch[0]])
        ang = math.atan2(np.cross(d, dm) @ nrm, d @ dm)
        Rz = mocap.rot_axis(nrm, ang * kk)
        for j, b in enumerate(ch):
            side_ax = np.cross(nrm, Rz @ d)          # bend about the knuckle axis, toward the palm (a few degrees)
            Rc = mocap.rot_axis(side_ax, -math.radians(curl_deg) * (j + 1) * (0.0 if f == 'Thumb' else 1.0))
            out[b] = Rc @ Rz
    return out


def yvonne_motion(X):
    """idle at the glass; right palm flat ON the glass from 'press'; shoulders turn a little toward the keeper"""
    import mocap
    Y = X['yv']; S = X['S']; vs = S['visitor_spot']
    def hip_shift(h):
        # Solo: flirty while she stares - her weight settles onto one leg, the hip pops out to her left
        f_ = np.arange(len(h)) + A0; h = h.copy()
        h[:, 0] += -0.045 * env(f_, [(40.9, 0), (41.9, 1), (54.3, 1), (55.1, 0)])
        return h
    T, M, hips, res = _yv_pose(X, legacy=True, hip_shift=hip_shift)
    Mo, ho = M.copy(), hips.copy()
    T, M, hips, res = _yv_pose(X, legacy=False, hip_shift=hip_shift)
    fr = np.arange(max(len(M), len(Mo))) + A0
    M, hips = lock_end(M, hips, Mo, ho, fr)                  # 61.4 s end frames = round-3 pose exactly (segment D starts there)
    res.M, res.hips = M, hips; res.frames = (A0, A0 + len(M) - 1)
    mocap.write_action(T, M, hips, A0, 'yvonne_segC')
    res.action = Y['arm'].animation_data.action
    mocap.fix_floor(Y['arm'], res, tol=0.004)
    X['yv_res'] = res


def _yv_pose(X, legacy=False, hip_shift=None):
    """Yvonne's whole motion. legacy=True: the round-3 motion (idle_still), only used for the locked end frames.
    Otherwise (Solo's Mixamo picks): Mixamo Idle underneath; in the dream bubble (44.6-47.6 s) Mixamo Thinking,
    mirrored so her free LEFT hand goes to her chin while the right palm stays flat on the glass."""
    import mocap
    Y = X['yv']; S = X['S']; vs = S['visitor_spot']
    total = (A1 - A0 + 1) / FPS
    # hips and legs: the calm standing clip (feet planted, as scanned); upper body: Solo's Mixamo Idle over it
    res = apply_at(Y['arm'], idle_seq('idle_still', total, offset=1.0), (vs.x, vs.y), HEAD_YV, hips_fn=hip_shift)
    T, M, hips = res.T, res.M.copy(), res.hips.copy(); n = len(M); fr = np.arange(n) + A0
    if not legacy:
        place_rig(Y['arm'], (vs.x, vs.y), HEAD_YV)
        ri = mocap.apply(Y['arm'], idle_seq('mx_idle', total, offset=1.0, piece=8.0, blend=0.5), start_frame=A0, at=None, heading=None, plant_feet=False)
        M = overlay_upper(T, M, ri.M, 0, np.ones(n))
        t_k = 44.30
        sq = mocap.Sequence(fps=FPS); sq.add('mx_thinking', start=0.2, end=3.3)
        place_rig(Y['arm'], (vs.x, vs.y), HEAD_YV)
        rt = mocap.apply(Y['arm'], sq, start_frame=F(t_k), at=None, heading=None, plant_feet=False)
        w = env(fr, [(t_k, 0), (t_k + 0.45, 1), (46.75, 1), (47.25, 0)])     # back to idle before the clip's own wide hand-down
        M = overlay_upper(T, M, mirror_pose(T, rt.M), F(t_k) - A0, w)
    # chest turns toward the keeper while he talks (the neck and head do the rest, by constraint)
    yaw = np.radians(env(fr, [(55.55, 0), (56.25, -11), (59.95, -11), (60.65, 0)]))
    M = rotate_sub(T, M, hips, 'Spine1', rot_z(yaw * 0.5)); M = rotate_sub(T, M, hips, 'Spine2', rot_z(yaw * 0.5))
    # right hand: palm flat ON the glass (fingers up, a little outward), reached from 'press'
    P = mocap.target_fk(T, M, hips); ih = T.map['RightHand']
    e1, e2, nrm = hand_frame(T, 'Right')
    tilt = math.radians(12.0)
    e1p = np.array([math.sin(tilt), 0.0, math.cos(tilt)]); nP = np.array([0.0, 1.0, 0.0]); e2p = np.cross(nP, e1p)
    D = np.stack([e1p, e2p, nP], 1) @ np.stack([e1, e2, nrm], 1).T
    t_r0, t_r1, t_c = TW['press'] - 0.45, TW['press'] + 0.08, TW['press'] + 0.30     # lift, approach, contact
    w_rot = env(fr, [(t_r0, 0), (t_r1 + 0.1, 1)])
    w_pos = env(fr, [(t_r0, 0), (t_r1, 1)])
    w_in = env(fr, [(t_r1 - 0.05, 0), (t_c, 1)])
    goal = np.array([vs.x + 0.215, GY_FRONT - X.get('palm_off', 0.035), 1.43])
    approach = goal + np.array([0, -0.07, -0.02])
    tgt = P[:, ih] * (1 - w_pos)[:, None] + approach[None] * w_pos[:, None]
    tgt = tgt + (goal - approach)[None] * w_in[:, None]
    tgt[:, 2] -= 0.07 * env(fr, [(45.7, 0), (47.3, 1)])         # Solo: her palm slides slowly down the glass
    Hg = D @ T.R[ih]
    M[:, ih] = mocap.slerp_mats(M[:, ih], np.repeat(Hg[None], n, 0), w_rot)
    close = finger_close(T, 'Right', nrm, k_fing=1.15, k_thumb=0.6, curl_deg=4.0)    # fingers together, relaxed and flat
    for fi in fingers(T, 'Right'):
        M[:, fi] = mocap.slerp_mats(M[:, fi], np.repeat((D @ close.get(fi, np.eye(3)) @ T.R[fi])[None], n, 0), w_rot)
    M = mocap.arm_ik(T, M, hips, 'Right', tgt, mocap.target_fk(T, M, hips))
    # Solo: flirty - her free (left) hand tucks her hair behind her left ear on the smile
    P = mocap.target_fk(T, M, hips); il = T.map['LeftHand']; ihd = T.map['Head']
    le1, le2, ln = hand_frame(T, 'Left')
    up_back = np.array([-0.15, -0.25, 1.0]); up_back /= np.linalg.norm(up_back)
    nL = np.array([1.0, 0.0, 0.0]); e2L = np.cross(nL, up_back)
    DL = np.stack([up_back, e2L, nL], 1) @ np.stack([le1, le2, ln], 1).T
    t_h = TW['smile'] + 0.15 if legacy else 42.05      # Mixamo version: tuck during 'into his eyes', hand down before the dream
    wl = env(fr, [(t_h, 0), (t_h + 0.5, 1), (t_h + 1.05, 1), (t_h + 1.6, 0)])
    slide = env(fr, [(t_h + 0.5, 0), (t_h + 1.05, 1)])
    ear = P[:, ihd] + np.array([-X.get('ear_out', 0.175), -0.05, -0.03])[None] + np.array([0, -0.06, 0.01])[None] * slide[:, None]
    tL = P[:, il] * (1 - wl)[:, None] + ear * wl[:, None]
    M[:, il] = mocap.slerp_mats(M[:, il], np.repeat((DL @ T.R[il])[None], n, 0), wl)
    M = mocap.arm_ik(T, M, hips, 'Left', tL, P)
    if not legacy: M = mocap.fix_arms(T, M, hips, mocap.capsule_radii(T))      # Mixamo arms hang closer: keep hands off her thighs/torso
    X['yv_goal'] = goal; X['yv_frames'] = (F(t_c), A1)
    return T, M, hips, res


def lock_end(Mn, hn, Mo, ho, fr, t0=60.70, t1=61.30):
    """cross-fade into the round-3 motion before 61.4 s so the end frames (61.4 s + 3 frames) stay exactly as segment D
    starts from them"""
    import mocap
    nn = min(len(Mn), len(Mo), len(fr)); Mn, hn, Mo, ho, fr = Mn[:nn], hn[:nn], Mo[:nn], ho[:nn], fr[:nn]
    w = env(fr, [(t0, 0), (t1, 1)])
    M = mocap.slerp_mats(Mn, Mo, w[:, None]); h = hn * (1 - w)[:, None] + ho * w[:, None]
    k = fr >= F(t1); M[k] = Mo[k]; h[k] = ho[k]
    return M, h


def overlay_upper(T, M, Mov, k0, w):
    """blend another clip's upper body (Mov, starting at frame index k0 of M) over M with weights w[F]; the overlay is
    turned about Z each frame so its hips face the same way as M's (legs and hips stay M's)"""
    import mocap
    ih = T.map['Hips']; n = len(M); k1 = min(n, k0 + len(Mov)); L = k1 - k0
    Db = M[k0:k1, ih] @ T.R[ih].T; Do = Mov[:L, ih] @ T.R[ih].T
    dy = mocap.yaw_of(Db) - mocap.yaw_of(Do)
    Rz = rot_z(dy)
    full = M.copy()
    full[k0:k1] = np.einsum('fij,fbjk->fbik', Rz, Mov[:L])
    out = M.copy()
    for i in upper_body(T):
        out[:, i] = mocap.slerp_mats(M[:, i], full[:, i], w)
    return out


def upper_body(T):
    """bone indices from Spine up (spine, neck, head, shoulders, arms, hands, fingers)"""
    sp = T.map['Spine']; legs = {T.map['LeftUpLeg'], T.map['RightUpLeg']}; out = []
    for i in range(len(T.bnames)):
        j = i; leg = False
        while j >= 0 and j != sp:
            if j in legs: leg = True
            j = T.parent[j]
        if j == sp and not leg: out.append(i)          # (Rocketbox thighs hang off the spine: keep the legs out)
    return out


def mirror_pose(T, M):
    """left-right mirror of a pose (world rotations), about the body's own centre plane (she faces +-Y, so the plane
    normal is world X): each bone takes its partner's mirrored world turn"""
    Sm = np.diag([-1.0, 1.0, 1.0])
    D = M @ np.transpose(T.R, (0, 2, 1))[None]
    Dm = Sm @ D @ Sm
    out = M.copy()
    for i, nm in enumerate(T.bnames):
        j = i
        if ' L ' in nm: j = T.bi.get(nm.replace(' L ', ' R '), i)
        elif ' R ' in nm: j = T.bi.get(nm.replace(' R ', ' L '), i)
        out[:, i] = Dm[:, j] @ T.R[i]
    return out


GY_FRONT = -10.225      # front face of the glass (zoo_rotterdam.GY)
G_BACK = 0.18           # Bokito sits 18 cm further back than gorilla_spot (room for the chest beat)


def palm_gap(X, f):
    """how far the right hand's skin stays in front of the glass (m, + = gap, - = through) at frame f"""
    import mocap
    Y = X['yv']; sc = X['sc']; sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); body = Y['ms'][0]
    labels = mocap.vertex_parts([body], step=1)
    oe = body.evaluated_get(dg); me = oe.to_mesh(); mw = body.matrix_world
    ys = [(mw @ me.vertices[i].co).y for i, l in enumerate(labels) if l.startswith('RightHand')]
    oe.to_mesh_clear()
    return GY_FRONT - max(ys)


def mesh_low(ms, frames):
    """lowest skin point (z) of meshes ms at each frame (evaluated every 2 frames, interpolated)"""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); fs = list(range(frames[0], frames[-1] + 1, 2))
    if fs[-1] != frames[-1]: fs.append(frames[-1])
    zs = []
    for f in fs:
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); z = 9.0
        for o in ms:
            if o.type != 'MESH': continue
            oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
            if len(me.vertices):
                co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
                M4 = np.array(mw); z = min(z, float((co @ M4[:3, :3].T + M4[:3, 3])[:, 2].min()))
            oe.to_mesh_clear()
        zs.append(z)
    return np.interp(frames, fs, zs)


def ground_mesh(c, res, floor, only_up=False, write=True):
    """shift the hips so the lowest skin point rests on the floor every frame (smoothed): no floating, no sinking"""
    import mocap
    fr = np.arange(res.frames[0], res.frames[0] + len(res.hips))
    low = mesh_low(c['ms'], fr); d = floor - low
    if only_up: d = np.clip(d, 0, None)
    d = _gf1d_(d[:, None], 2.0)[:, 0]
    res.hips = res.hips.copy(); res.hips[:, 2] += d
    if write: mocap.write_action(res.T, res.M, res.hips, res.frames[0], c['arm'].name + '_segC'); res.action = c['arm'].animation_data.action
    print('GROUND', c['arm'].name, 'shift min %.3f max %.3f' % (d.min(), d.max()), flush=True)
    return res


def husband_motion(X):
    import mocap
    Hb = X['hb']
    total = (A1 - A0 + 1) / FPS
    ro = apply_at(Hb['arm'], idle_seq('idle_still', total, offset=6.0), HUSB_AT, HUSB_HEAD)      # round 3 (end frames)
    Mo, ho = ro.M.copy(), ro.hips.copy()
    res = ro                                         # hips and legs as before; upper body: Solo's Mixamo Idle
    place_rig(Hb['arm'], HUSB_AT, HUSB_HEAD)
    ri = mocap.apply(Hb['arm'], idle_seq('mx_idle', total, offset=6.0, piece=8.0, blend=0.5), start_frame=A0, at=None, heading=None, plant_feet=False)
    res.M = overlay_upper(res.T, res.M, ri.M, 0, np.ones(len(res.M)))
    fr = np.arange(max(len(res.M), len(Mo))) + A0
    res.M, res.hips = lock_end(res.M, res.hips, Mo, ho, fr); res.frames = (A0, A0 + len(res.M) - 1)
    mocap.write_action(res.T, res.M, res.hips, A0, Hb['arm'].name + '_segC'); res.action = Hb['arm'].animation_data.action
    X['hb_res'] = res


def keeper_motion(X):
    """hidden until he walks in (from her right) at 'zookeepers'; waves her back from the glass ('warned'),
    points at Bokito's eyes ('looking him in the eyes'), then turns and walks back the way he came"""
    import mocap
    Kp = X['kp']
    t_walk = TW['zookeepers'] - 1.15
    seq = mocap.Sequence(fps=FPS)
    seq.add('walk_casual', start=0.35, end=2.95, blend=0.0)               # in along the path
    seq.add('idle_still', start=2.0, end=2.7, blend=0.45)
    seq.add('wave', start=0.55, end=2.9, blend=0.4)                       # legs/feet while he warns her (upper body: Mixamo Talking below)
    seq.add('point', start=1.25, end=3.6, blend=0.45, turn=-21.0)         # points at Bokito through the glass
    seq.add('idle_still', start=3.0, end=3.5, blend=0.45, turn=0.0)
    seq.add('walk_casual', start=0.35, end=2.95, blend=0.6, turn=-135.0)  # turns and walks back off to the right
    seq.add('walk_casual', start=0.35, end=2.95, blend=0.3)
    def knees(h):          # standing still while he points: knees soft, not locked straight
        f_ = np.arange(len(h)) + F(t_walk); h = h.copy(); h[:, 2] -= 0.025 * env(f_, [(57.9, 0), (58.3, 1), (59.9, 1), (60.3, 0)]); return h
    res = apply_at(Kp['arm'], seq, KEEP_FROM, KEEP_HEAD, start=F(t_walk), drift=False, hips_fn=knees)
    ground_mesh(Kp, res, 0.0, write=False)
    # Solo: Mixamo Talking for the warning ('warned her to stop touching the glass'), both hands; the point stays
    k_t = 56.15
    sq = mocap.Sequence(fps=FPS); sq.add('mx_talking', start=0.75, end=3.55)
    hf = F(k_t) - F(t_walk); place_rig(Kp['arm'], tuple(res.hips[hf][:2]), KEEP_HEAD)
    rt = mocap.apply(Kp['arm'], sq, start_frame=F(k_t), at=None, heading=None, plant_feet=False)
    fr = np.arange(len(res.M)) + F(t_walk)
    w = env(fr, [(k_t, 0), (k_t + 0.45, 1), (58.05, 1), (58.5, 0)])
    res.M = overlay_upper(res.T, res.M, rt.M, hf, w)
    place_rig(Kp['arm'], KEEP_FROM, KEEP_HEAD)
    mocap.write_action(res.T, res.M, res.hips, F(t_walk), Kp['arm'].name + '_segC'); res.action = Kp['arm'].animation_data.action
    X['kp_res'] = res
    # hidden while waiting off screen
    show = F(t_walk) - 2
    for o in Kp['ms'] + [Kp['arm']]:
        o.hide_render = True; o.keyframe_insert('hide_render', frame=A0)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=show)
        o.hide_viewport = False


def gorilla_motion(X):
    """crouched at the glass staring at her; 'teeth': chest drops, shoulders rise (brow-drop glare); rises onto his
    legs and gives one chest beat on 'challenge'; settles back into the crouch"""
    import mocap, bk_gorilla
    G = X['g']; gs = X['S']['gorilla_spot']
    tc = TW['challenge']
    t_up0, t_beat0, t_beat1, t_down = tc - 0.95, tc - 0.2, tc + 0.35, tc + 0.6
    lead = t_up0 - (A0 - 1) / FPS
    seq = mocap.Sequence(fps=FPS); t = 0.0; i = 0
    while t < lead - 0.2:
        a = 0.5 + (i % 2) * 1.5; b = min(7.5, a + (lead - t) + 0.6)
        seq.add('ape_crouch', start=a, end=b, blend=0.0 if i == 0 else 0.6); t += (b - a) - (0 if i == 0 else 0.6); i += 1
    seq.add('ape_crouch', start=8.45, end=9.75, blend=0.25, speed=1.35)          # rises onto his legs
    seq.add('ape_crouch', start=9.75, end=10.6, blend=0.2)                        # upright (the beat is added by IK)
    seq.add('ape_crouch', start=1.0, end=7.5, blend=0.85)                         # back down into the crouch
    seq.add('ape_crouch', start=2.0, end=7.5, blend=0.6)
    nfr = A1 - A0 + 1
    fr = np.arange(nfr + 400) + A0
    hold = env(fr, [(0, 1), (t_up0 + 0.05, 1), (t_up0 + 0.35, 0), (t_down + 0.2, 0), (t_down + 0.75, 1)])
    orig = mocap.apply
    def _apply(arm, sq, start_frame=1, at=None, heading=None, floor_z=0.0, plant_feet=True, fix_arm_collisions=True, name=None):
        r = orig(arm, sq, start_frame, at, heading, floor_z, plant_feet=False, fix_arm_collisions=fix_arm_collisions, name=name)
        M_, h_ = detrend(r.T, r.M, r.hips, sigma_s=3.0)
        if plant_feet: M_, h_, _ = mocap.foot_plant(r.T, M_, h_, sq.fps, floor_z)
        r.M, r.hips = M_, h_; mocap.write_action(r.T, M_, h_, start_frame, 'gorilla_raw'); r.action = arm.animation_data.action
        return r
    mocap.apply = _apply
    try:
        res = bk_gorilla.animate(G, seq, at=(gs.x, gs.y + G_BACK), heading=0.0, hold=hold, fps=FPS, floor=gs.z, reach=0.5, down=0.35)
    finally:
        mocap.apply = orig
    T, M, hips = res.T, res.M.copy(), res.hips.copy(); n = len(M); fr = np.arange(n) + A0
    # glare: the upper chest (which carries his head) dips and the shoulders lift, just before he rises
    tt = TW['teeth']
    glare = np.radians(env(fr, [(tt + 0.1, 0), (tt + 0.7, 7.0), (t_up0 + 0.2, 7.0), (t_up0 + 0.6, 0)]))
    M = bk_gorilla.lean_chest(T, M, hips, glare, 'Spine2')
    # one chest beat: both cupped hands come up to the chest, right then left
    P = mocap.target_fk(T, M, hips)
    i2 = T.map['Spine2']; ihd = T.map['Head']; ihp = T.map['Hips']
    fwd = P[:, ihd] - P[:, ihp]; fwd[:, 2] = 0; fwd /= np.linalg.norm(fwd, axis=1, keepdims=True) + 1e-9
    for side, hit in (('Right', tc - 0.02), ('Left', tc + 0.14)):
        ish = T.map[side + 'Arm']; ihn = T.map[side + 'Hand']
        chest = P[:, i2] * 0.55 + P[:, ish] * 0.45 + fwd * X.get('chest_fwd', 0.30); chest[:, 2] = P[:, i2, 2] - 0.05
        w = env(fr, [(t_beat0 - 0.15, 0), (hit - 0.08, 0.75), (hit, 1.0), (hit + 0.12, 0.7), (t_beat1 + 0.25, 0)])
        tgt = P[:, ihn] * (1 - w)[:, None] + chest * w[:, None]
        M = mocap.arm_ik(T, M, hips, side, tgt, P); P = mocap.target_fk(T, M, hips)
    back = np.radians(env(fr, [(t_up0 + 0.2, 0), (t_beat0, 9.0), (t_beat1 + 0.1, 9.0), (t_down + 0.5, 0)]))
    M = bk_gorilla.lean_chest(T, M, hips, -back)
    res.M = M
    mocap.write_action(T, M, hips, A0, 'gorilla_segC')
    res.frames = (A0, A0 + n - 1)
    ground_mesh(G, res, gs.z, only_up=True, write=False); hips = res.hips
    mocap.write_action(T, M, hips, A0, 'gorilla_segC')
    act = G['arm'].animation_data.action
    for fc in list(act.fcurves):
        if any(fc.data_path.startswith('pose.bones["mixamorig:%s"]' % k) for k in ('Neck', 'Head')) and 'rotation' in fc.data_path:
            act.fcurves.remove(fc)
    res.action = act; res.frames = (A0, A0 + n - 1)
    # mouth: a short open-mouthed hoot with the beat (white teeth show)
    jb = G['arm'].pose.bones.get('Jaw')
    if jb:
        jb.rotation_mode = 'XYZ'
        for t, deg in ((T0, 0), (tc - 0.35, 0), (tc - 0.05, 16), (tc + 0.4, 16), (tc + 0.8, 0)):
            jb.rotation_euler = (math.radians(deg), 0, 0); jb.keyframe_insert('rotation_euler', frame=F(t))
    X['g_res'] = res


def motion(X):
    yvonne_motion(X)
    gap = palm_gap(X, F(TW['flat']))
    print('PALM gap after pass 1: %.4f m' % gap, flush=True)
    X['palm_off'] = 0.035 - (gap - 0.0015)        # move the wrist so the palm skin rests 1.5 mm off the glass
    yvonne_motion(X)
    print('PALM gap after pass 2: %.4f m (frames %d, %d, %d)' % tuple([palm_gap(X, F(TW['flat']))] + [F(t) for t in (TW['flat'], 45.0, 58.0)]), flush=True)
    husband_motion(X)
    keeper_motion(X)
    gorilla_motion(X)


def head_pt(arm):
    """a point between the eyes (world): eye bones if the rig has them, else 9 cm above/forward of the head bone"""
    pb = {b.name: b for b in arm.pose.bones}
    eyes = [pb[n] for n in ('eye.L', 'eye.R', 'CC_Base_L_Eye', 'CC_Base_R_Eye') if n in pb]
    if eyes: return sum((arm.matrix_world @ e.head for e in eyes), Vector()) / len(eyes)
    hb = next(b for b in arm.pose.bones if b.name.split(':')[-1] == 'Head')
    return arm.matrix_world @ (hb.head + (hb.tail - hb.head) * 0.45)


def gorilla_face(X):
    """the middle of Bokito's face (between the eyes) at the current frame: front-most skin of the top of the body"""
    me = X['g']['ms'][0]; dg = bpy.context.evaluated_depsgraph_get(); oe = me.evaluated_get(dg); mm = oe.to_mesh()
    pts = np.array([tuple(me.matrix_world @ v.co) for v in mm.vertices]); oe.to_mesh_clear()
    zt = pts[:, 2].max(); band = pts[(pts[:, 2] > zt - 0.32) & (np.abs(pts[:, 0] - np.median(pts[:, 0])) < 0.2)]
    fy = band[:, 1].min(); front = band[band[:, 1] < fy + 0.05]
    c = front.mean(0)
    return Vector((c[0], c[1] + 0.06, c[2] + 0.03))


def look_empty(name, keys):
    """an empty that moves between look targets: keys = [(t, Vector)] (held between, eased moves)"""
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    for t, p in keys:
        e.location = p; e.keyframe_insert('location', frame=F(t))
    for fc in e.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
    return e


def track(arm, bone, target, influence, at_frame, ramp=None, fwd=None):
    """Damped Track on a pose bone toward target; the bone axis that points at the target at `at_frame` is used.
    ramp = [(t, influence), ...] keys the influence over time"""
    sc = bpy.context.scene; sc.frame_set(at_frame); bpy.context.view_layer.update()
    pb = arm.pose.bones[bone]
    Mw = (arm.matrix_world @ pb.matrix).to_3x3()
    d = (target.matrix_world.translation - arm.matrix_world @ pb.head).normalized() if fwd is None else Vector(fwd).normalized()
    ax, sg = max(((a, g) for a in range(3) for g in (1, -1)), key=lambda q: (Mw.col[q[0]].normalized() * q[1]).dot(d))
    c = pb.constraints.new('DAMPED_TRACK'); c.target = target; c.track_axis = ('TRACK_' if sg > 0 else 'TRACK_NEGATIVE_') + 'XYZ'[ax]
    c.influence = influence; c.name = 'look'
    if ramp:
        for t, v in ramp: c.influence = v; c.keyframe_insert('influence', frame=F(t))
    return c


def level(arm, bone, tilt_keys, influence=0.9):
    """keeps the head's side tilt under control (Locked Track toward an up point above the head); tilt_keys =
    [(t, deg)] tilts it toward her right shoulder on purpose (Solo: flirty head tilt while she stares)"""
    sc = bpy.context.scene; sc.frame_set(F(40)); bpy.context.view_layer.update()
    pb = arm.pose.bones[bone]; Mw = (arm.matrix_world @ pb.matrix).to_3x3()
    tr = next(c for c in pb.constraints if c.type == 'DAMPED_TRACK').track_axis[-1]
    up_ax, up_sg = max(((a, g) for a in range(3) for g in (1, -1) if 'XYZ'[a] != tr), key=lambda q: (Mw.col[q[0]].normalized() * q[1]).z)
    e = bpy.data.objects.new(arm.name + '_up', None); sc.collection.objects.link(e)
    hd = arm.matrix_world @ pb.head
    for t, deg in tilt_keys:
        a = math.radians(deg); e.location = hd + Vector((4.0 * math.sin(a), 0, 4.0 * math.cos(a))); e.keyframe_insert('location', frame=F(t))
    c = pb.constraints.new('LOCKED_TRACK'); c.target = e; c.lock_axis = 'LOCK_' + tr
    c.track_axis = ('TRACK_' if up_sg > 0 else 'TRACK_NEGATIVE_') + 'XYZ'[up_ax]; c.influence = influence; c.name = 'level'
    return c


def looks(X):
    """eyes lead, then the head: Yvonne and her husband watch Bokito; both turn to the keeper while he warns her;
    she turns back to Bokito on 'ignored'. The keeper looks at her, then at Bokito while he points."""
    sc = X['sc']; sc.frame_set(F(40)); gf = gorilla_face(X); X['g_face'] = gf
    sc.frame_set(F(57.5)); kh = head_pt(X['kp']['arm']); yh = head_pt(X['yv']['arm'])
    tw = TW
    yl = look_empty('yv_look', [(T0 - 1, gf), (55.45, gf), (56.05, kh + Vector((0, 0, -0.03))), (59.9, kh + Vector((0, 0, -0.03))),
                                (60.55, gf)])
    hl = look_empty('hb_look', [(T0 - 1, gf + Vector((0.1, 0, 0))), (53.75, gf + Vector((0.1, 0, 0))), (53.95, gf + Vector((0.1, 0, 0.25))),
                                (55.6, gf + Vector((0.1, 0, 0.1))), (56.3, kh), (59.4, kh), (60.2, gf)])
    kl = look_empty('kp_look', [(T0 - 1, yh), (58.1, yh), (58.45, gf), (59.55, gf), (59.9, yh), (61.5, yh + Vector((1.5, -0.5, 0)))])
    Y, Hb, Kp = X['yv']['arm'], X['hb']['arm'], X['kp']['arm']
    f = F(40)
    FY = (0.0000, 1.0000, 0.0); FH = (0.2079, 0.9781, 0.0)
    track(Y, 'Head', yl, 0.85, f, fwd=FY)          # head only: on this rig the arms hang off the Neck bone
    level(Y, 'Head', [(T0 - 1, 0), (41.3, 0), (42.0, 11), (50.4, 11), (51.1, 4), (55.4, 4), (55.9, 0), (60.7, 0), (61.2, 8)])
    for e in ('eye.L', 'eye.R'): track(Y, e, yl, 0.7, f, fwd=FY)
    hn = next(b.name for b in Hb.pose.bones if b.name.endswith('NeckTwist01'))
    track(Hb, hn, hl, 0.3, f, fwd=FH); track(Hb, 'CC_Base_Head', hl, 0.7, f, fwd=FH)
    level(Hb, 'CC_Base_Head', [(T0 - 1, 0), (T1 + 1, 0)])          # no sideways head tilt
    for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'): track(Hb, e, hl, 1.0, f, fwd=FH)
    fk = F(57.0)
    track(Kp, 'mixamorig:Neck', kl, 0.25, fk, ramp=[(T0, 0.0), (55.6, 0.0), (56.0, 0.25)])
    track(Kp, 'mixamorig:Head', kl, 0.6, fk, ramp=[(T0, 0.0), (55.6, 0.0), (56.0, 0.6), (60.0, 0.6), (60.4, 0.15)])
    X['looks'] = dict(yv=yl, hb=hl, kp=kl)


# ---------------------------------------------------------------- faces (ARKit weights per frame, written like apply_face)
def expr_vec(name, k=1.0):
    import bk_cast, apply_face as AF
    v = np.zeros(len(AF.ARKIT))
    for key, val in bk_cast.expand(bk_cast.EXPR[name]).items():
        cc = key[0].lower() + key[1:]
        if cc in AF.ARKIT: v[AF.ARKIT.index(cc)] = val * k
    return v


def cap_track(clip, src_t0, src_t1, neutral=(0.0, 0.4), smooth=1.0):
    """capture weights resampled to the video rate (neutral subtracted like apply_face)"""
    import apply_face as AF
    d = json.load(open(FACECAP + '20261220_%s.json' % clip)); Fr = d['frames']
    t = np.array([f['t'] for f in Fr])
    Wc = np.array([[f['bs'].get(n, 0.0) if f['ok'] else np.nan for n in AF.ARKIT] for f in Fr], float)
    for j in range(Wc.shape[1]):
        col = Wc[:, j]; good = ~np.isnan(col)
        Wc[:, j] = np.interp(np.arange(len(col)), np.flatnonzero(good), col[good]) if good.any() else 0.0
    m = (t >= neutral[0]) & (t <= neutral[1]); base = Wc[m].mean(0)
    Wc = np.clip((Wc - base) / np.maximum(1e-3, 1 - base), 0, 1)
    if smooth: Wc = _gf1d_(Wc, smooth)
    nn = int(round((src_t1 - src_t0) * FPS)) + 1; tt = src_t0 + np.arange(nn) / FPS
    return np.stack([np.interp(tt, t, Wc[:, j]) for j in range(Wc.shape[1])], 1)


def blink_track(frames, times, dur=5):
    import apply_face as AF
    W = np.zeros((len(frames), len(AF.ARKIT))); il, ir = AF.ARKIT.index('eyeBlinkLeft'), AF.ARKIT.index('eyeBlinkRight')
    prof = np.array([0.45, 1.0, 0.85, 0.45, 0.12])[:dur]
    for t in times:
        k = F(t) - frames[0]
        for d, v in enumerate(prof):
            if 0 <= k + d < len(frames): W[k + d, il] = W[k + d, ir] = max(W[k + d, il], v)
    return W


def slow_blink(frames, t, n):
    """a long, soft blink (flirty), n frames"""
    import apply_face as AF
    W = np.zeros((len(frames), len(AF.ARKIT))); k0 = F(t) - frames[0]
    for k in range(n):
        v = math.sin(math.pi * k / (n - 1)) * 0.95
        if 0 <= k0 + k < len(frames): W[k0 + k, AF.ARKIT.index('eyeBlinkLeft')] = W[k0 + k, AF.ARKIT.index('eyeBlinkRight')] = v
    return W


def write_face(c, W, frame0):
    """key ARKit weights W[n,52] from frame0 on c (bk_cast dict) - shape keys + Rocketbox brow/smile/jaw bones /
    Jake's jaw bone, the same mapping and gains as facecap/apply_face.py"""
    import apply_face as AF, bk_cast
    gainmap = dict(AF.DEFAULT_GAIN.get(c['kind'], {}))
    tg, missing = AF.targets(c)
    arm = c['arm']; jaw = None; jdeg_per = 0.0
    if c['kind'] == 'rb' and 'Bip01 MJaw' in arm.pose.bones: jaw = arm.pose.bones['Bip01 MJaw']; jdeg_per = bk_cast.RB_JAW_DEG
    if c['kind'] == 'cc': jaw = arm.pose.bones.get('CC_Base_JawRoot')
    if jaw: jaw.rotation_mode = 'XYZ'
    for k, row in enumerate(W):
        fr = frame0 + k; acc = {}; jd = 0.0
        g_ = lambda n: float(min(1.0, row[AF.ARKIT.index(n)] * gainmap.get(n, 1.0)))
        for j, n in enumerate(AF.ARKIT):
            if n in AF.EYE: continue
            cap = 1.9 if (c['kind'] == 'teen' and n in AF.BROWS) else 1.0
            v = float(min(cap, row[j] * (1.0 if n.startswith('eyeBlink') else gainmap.get(n, 1.0))))
            for o, key, f in tg[n]:
                if o == 'JAW': jd += v * f; continue
                acc[(o.name, key)] = acc.get((o.name, key), 0.0) + v * f
        for (on, key), v in acc.items():
            kb = bpy.data.objects[on].data.shape_keys.key_blocks[key]
            if v > 1.0 and kb.slider_max < 2.0: kb.slider_max = 2.0
            kb.value = min(kb.slider_max, v); kb.keyframe_insert('value', frame=fr)
        if c['kind'] == 'rb':
            bk_cast.rb_brows(arm, g_('browInnerUp'), g_('browOuterUpLeft'), g_('browOuterUpRight'), g_('browDownLeft'), g_('browDownRight'), fr)
            bk_cast.rb_smile(arm, g_('mouthSmileLeft'), g_('mouthSmileRight'), 0.5 * (g_('mouthUpperUpLeft') + g_('mouthUpperUpRight')), fr)
            if jaw: jaw.rotation_euler = (0, 0, math.radians(jdeg_per * g_('jawOpen'))); jaw.keyframe_insert('rotation_euler', frame=fr)
        elif c['kind'] == 'cc' and jaw:
            jaw.rotation_euler = (0, 0, math.radians(min(26.0, jd))); jaw.keyframe_insert('rotation_euler', frame=fr)
    print('FACE', arm.name, 'frames', len(W), 'from', frame0, 'missing', missing, flush=True)


def face_mix(frames, layers):
    """sum of layers: (weights[n,52] or vec[52], envelope keys or None, frame offset of a clip track)"""
    import apply_face as AF
    out = np.zeros((len(frames), len(AF.ARKIT)))
    for L in layers:
        kind = L[0]
        if kind == 'expr':
            _, vec, keys = L; out += env(frames, keys)[:, None] * vec[None]
        elif kind == 'clip':
            _, Wc, t_at, keys = L; k0 = F(t_at) - frames[0]; e = env(frames, keys)
            for k in range(len(Wc)):
                if 0 <= k0 + k < len(frames): out[k0 + k] += Wc[k] * e[k0 + k]
        elif kind == 'add':
            out += L[1]
    return np.clip(out, 0, 1)


def faces(X):
    import apply_face as AF
    fr = np.arange(A0, A1 + 1)
    tw = TW
    # Yvonne: calm stare (blinks), smile on 'smile', toothy grin (Solo's capture 163413) on 'teeth', listens to the
    # keeper, smiles again on 'ignored'
    grin = cap_track('163413', 0.4, 3.7)
    bite = np.zeros(len(AF.ARKIT)); bite[AF.ARKIT.index('mouthRollLower')] = 0.7     # Solo: flirty - a short lip bite
    bite[AF.ARKIT.index('mouthSmileLeft')] = bite[AF.ARKIT.index('mouthSmileRight')] = 0.3
    yb = blink_track(fr, [32.6, 35.2, 37.6, 40.4, 44.9, 47.9, 50.2, 55.0, 57.1, 59.0, 61.0])
    Wy = face_mix(fr, [('expr', expr_vec('warm_smile'), [(0, 0), (tw['smile'] - 0.15, 0), (tw['smile'] + 0.3, 1.0), (47.3, 1.0), (47.9, 0.6),
                                                          (50.6, 0.6), (51.0, 0.0), (54.0, 0.0), (54.3, 0.5), (55.3, 0.5), (55.9, 0.0),
                                                          (tw['ignored'] - 0.05, 0.0), (tw['ignored'] + 0.35, 0.9)]),
                       ('clip', grin, tw['teeth'] - 1.37 + 0.4 - 0.4, [(0, 0), (50.7, 0), (51.0, 1), (53.75, 1), (54.15, 0)]),
                       ('expr', bite, [(0, 0), (42.25, 0), (42.45, 1), (42.85, 1), (43.1, 0)]),
                       ('add', yb), ('add', slow_blink(fr, 43.2, 14))])
    write_face(X['yv'], Wy, A0)
    # husband: calm, blinks; startled a beat after the chest beat
    hb = blink_track(fr, [33.4, 36.9, 39.8, 43.1, 46.6, 49.4, 52.6, 56.4, 59.6])
    Wh = face_mix(fr, [('expr', expr_vec('startled'), [(0, 0), (tw['challenge'] + 0.2, 0), (tw['challenge'] + 0.45, 0.8), (54.6, 0.8), (55.4, 0)]),
                       ('add', hb)])
    write_face(X['hb'], Wh, A0)
    # keeper: stern brows, mouthing the warning (Solo's capture 163839)
    kb = blink_track(fr, [54.3, 56.0, 58.2, 60.3])
    talk = cap_track('163839', 0.3, 4.0)
    Wk = face_mix(fr, [('expr', expr_vec('stern_warning'), [(0, 0), (55.8, 0), (56.2, 0.8), (59.8, 0.8), (60.3, 0)]),
                       ('clip', talk, tw['warned'] - 0.25, [(0, 0), (tw['warned'] - 0.3, 0), (tw['warned'] - 0.1, 1), (59.85, 1), (60.1, 0)]),
                       ('add', kb)])
    write_face(X['kp'], Wk, A0)


# ---------------------------------------------------------------- camera (one continuous camera; keys in video seconds)
# (t, loc, target, lens, ease)   FOCUS per framing in the comments
GF = Vector((-0.01, -9.86, 1.455))           # Bokito's face (measured); refined in build
YE = Vector((0.09, -10.59, 1.55))            # Yvonne's eyes
CAM = [
    # 1 31.2 Yvonne's face through the glass (matches B's windshield close-up) -> pull back over Bokito: his enclosure
    (31.2, (0.40, -9.97, 1.60), (0.06, -10.62, 1.53), 50, 'eio'),
    (32.0, (0.55, -9.78, 1.66), (0.04, -10.60, 1.50), 44, 'eo'),
    (33.6, (2.10, -7.30, 2.35), (-0.20, -10.20, 1.25), 26, 'eo'),   # higher and wider: the whole window, her at it, Bokito small to the side
    # 2 'husband' 34.7: slide left to the couple at the window
    (35.3, (-1.35, -8.30, 1.80), (-0.45, -10.65, 1.45), 32, 'eo'),
    # 3 'every visit she would do the same thing': through the glass to the visitors' side, round behind them
    (36.1, (-1.75, -9.75, 1.72), (-0.30, -10.75, 1.50), 30, 'eio'),
    (36.6, (-2.05, -11.55, 1.68), (0.05, -10.55, 1.45), 30, 'lin'),
    (37.9, (1.00, -11.60, 1.66), (0.18, -10.30, 1.42), 34, 'eo'),
    # 4 'press her hand flat against the glass' 38.6: macro on her palm flat ON the glass, Bokito's face behind it
    (38.55, (0.72, -10.58, 1.30), (0.20, -10.25, 1.44), 40, 'eo'),
    (40.55, (0.66, -10.52, 1.32), (0.19, -10.24, 1.44), 44, 'lin'),
    # 5 'stare' 41.3: rise to her eyes (3/4 front, from beside the glass)
    (41.45, (0.63, -10.52, 1.55), (0.06, -10.56, 1.53), 44, 'eo'),   # her profile, lined up so her own head hides the husband behind her
    # 6 'into his eyes' 42.65: round to over her shoulder, Bokito staring back through the glass
    (42.05, (0.62, -10.66, 1.85), (0.05, -10.10, 1.48), 40, 'eio'),
    (42.75, (0.36, -11.02, 1.96), (-0.02, -9.88, 1.36), 44, 'eo'),
    # 7 'smile' 43.9: push through the glass past his head, back onto her smile
    (43.30, (0.48, -10.34, 1.86), (0.02, -9.95, 1.55), 46, 'eio'),
    (43.85, (0.46, -9.96, 1.63), (0.16, -10.61, 1.54), 44, 'lin'),
    (44.25, (0.50, -9.88, 1.65), (0.15, -10.62, 1.56), 44, 'eo'),
    # 8 dream bubble 44.6-47.6: rise and pull back over his shoulder: her head + the bubble above it
    (45.35, (0.75, -9.45, 1.96), (0.0, -10.65, 1.90), 22, 'eo'),     # room for the big bubble above her head
    (47.45, (0.70, -9.40, 1.98), (0.0, -10.65, 1.88), 22, 'lin'),
    # 9 'gorilla ... staring ... teeth' 51.8: down over his shoulder, slow push to her grin
    (48.6, (0.82, -9.05, 1.80), (0.06, -10.55, 1.52), 38, 'eio'),
    (51.70, (0.50, -9.42, 1.72), (0.08, -10.60, 1.54), 48, 'eo'),
    (52.25, (0.46, -9.48, 1.70), (0.08, -10.60, 1.54), 49, 'lin'),
    # 10 'challenge' 53.6: down past his shoulder and back through the glass, low behind her: he glares, rises, beats his chest
    (52.75, (0.58, -9.62, 1.62), (0.10, -10.40, 1.30), 34, 'eio'),
    (53.25, (1.05, -11.55, 0.95), (0.0, -9.50, 1.52), 22, 'eo'),
    (54.25, (1.12, -11.65, 0.98), (0.0, -9.50, 1.56), 22, 'lin'),
    # 11 'the zookeepers saw' 54.8: back through the glass to the path, the keeper walking in
    (55.45, (-0.55, -12.95, 1.72), (0.90, -11.30, 1.45), 27, 'eo'),
    # 12 'warned her' 56.6 / 'stop looking him in the eyes' 59: slide left, keeper + her hand on the glass + Bokito
    (56.30, (-0.72, -12.88, 1.70), (0.68, -11.05, 1.25), 26, 'lin'),   # lower aim: the window sill shows, Bokito behind it
    (58.60, (-0.90, -12.78, 1.66), (0.42, -10.55, 1.25), 26, 'eio'),
    (59.70, (-1.05, -12.76, 1.62), (0.25, -10.52, 1.34), 29, 'lin'),
    # 13 'she ignored them' 60.7: settle on the end state shared with segment D
    (61.4, (-1.40, -12.775, 1.55), (0.0, -10.575, 1.45), 32, 'eio'),
]


def cam_build(keys, f0, f1, sigma=5.0, name='SegC_Cam'):
    """bk_cam path sampled every frame, then smoothed (no jerk where one move hands over to the next)"""
    import bk_cam
    fr = np.arange(f0, f1 + 1); L, Tg, Ln = [], [], []
    for f in fr:
        l, t, ln, r = bk_cam.sample(keys, (f - 1) / FPS); L.append(tuple(l)); Tg.append(tuple(t)); Ln.append(ln)
    L = _gf1d_(np.array(L), sigma); Tg = _gf1d_(np.array(Tg), sigma); Ln = _gf1d_(np.array(Ln)[:, None], sigma)[:, 0]
    cd = bpy.data.cameras.new(name); cd.sensor_width = 36.0; cd.clip_start = 0.02; cd.clip_end = 3000
    cam = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(cam); cam.rotation_mode = 'QUATERNION'
    for k, f in enumerate(fr):
        loc = Vector(L[k]); q = (Vector(Tg[k]) - loc).to_track_quat('-Z', 'Y')
        cam.location = loc; cam.rotation_quaternion = q; cd.lens = float(Ln[k])
        cam.keyframe_insert('location', frame=int(f)); cam.keyframe_insert('rotation_quaternion', frame=int(f)); cd.keyframe_insert('lens', frame=int(f))
    for fc in list(cam.animation_data.action.fcurves) + list(cd.animation_data.action.fcurves):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    bpy.context.scene.camera = cam
    return cam


def camera(X):
    import bk_cam
    sc = X['sc']
    cam = cam_build(CAM, A0 - 20, A1 + 20, sigma=8.0)
    cam.data.clip_start = 0.02
    # soft fill near the camera for face close-ups (mouths and eyes not dark), only while the camera is close
    fl = bpy.data.lights.new('segC_cam_fill', 'AREA'); fl.size = 0.6; fl.color = (1.0, 0.97, 0.93)
    fo = bpy.data.objects.new('segC_cam_fill', fl); sc.collection.objects.link(fo); fo.visible_camera = False; fo.visible_glossy = False
    fo.parent = cam; fo.location = (-0.35, 0.25, 0.1); fo.rotation_euler = (0, 0, 0)
    for t, e in ((31.0, 18), (33.0, 18), (33.6, 0), (38.3, 0), (38.6, 14), (44.3, 14), (44.8, 0), (49.5, 0), (50.5, 16), (52.4, 16), (52.9, 0)):
        fl.energy = e; fl.keyframe_insert('energy', frame=F(t))
    X['cam'] = cam
    return cam


def gorilla_light(X):
    """a soft light from the visitors' side on Bokito's face (light-linked to him only), so his eyes read through
    the glass; the sun is behind the window wall for much of his face"""
    sc = X['sc']; gf = X.get('g_face', GF)
    l = bpy.data.lights.new('segC_bokito_face', 'AREA'); l.size = 1.2; l.energy = 22; l.color = (1.0, 0.96, 0.9)
    o = bpy.data.objects.new('segC_bokito_face', l); sc.collection.objects.link(o); o.visible_camera = False; o.visible_glossy = False
    o.location = gf + Vector((0.6, -1.6, 0.7)); o.rotation_euler = (gf - o.location).to_track_quat('-Z', 'Y').to_euler()
    coll = bpy.data.collections.new('segC_bokito_only'); sc.collection.children.link(coll)
    for m in X['g']['ms'] + [X['g']['arm']]:
        coll.objects.link(m)
    try:
        o.light_linking.receiver_collection = coll
    except Exception as e:
        print('LIGHT LINKING not available:', e)
    return o


def bubble(X):
    import effects
    sc = X['sc']; sc.frame_set(F(45.0))
    yh = head_pt(X['yv']['arm'])
    img = PF + 'dream/dream_staring.png'
    parts = effects.dream_bubble(img, yh + Vector((0.14, -0.20, 0.66)), 0.42, F(44.6), F(47.55), X['cam'],   # big: readable on a phone
                                 tail_to=yh + Vector((0.07, -0.08, 0.17)))
    up = bpy.data.objects.new('segC_bubble_up', None); sc.collection.objects.link(up); up.location = yh + Vector((0, 0, 50))
    for o in parts:
        if any(c.type == 'DAMPED_TRACK' for c in o.constraints):
            c = o.constraints.new('LOCKED_TRACK'); c.target = up; c.lock_axis = 'LOCK_Y'; c.track_axis = 'TRACK_Z'   # picture stays upright
    X['bubble'] = parts


def probe(out, t, cam, tgt, lens, samples=12, pct=50):
    X = build(quick=True); sc = X['sc']
    cd = bpy.data.cameras.new('probe'); co = bpy.data.objects.new('probe', cd); sc.collection.objects.link(co); sc.camera = co
    co.location = cam; co.rotation_euler = (Vector(tgt) - Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.clip_start = 0.02
    sc.cycles.samples = samples; sc.render.resolution_percentage = pct
    sc.frame_set(F(t)); sc.render.filepath = out; bpy.ops.render.render(write_still=True)
    print('PROBE', out, flush=True)
    return X


def dream_picture(X, out=None, size=1080, samples=96):
    """the picture inside the dream bubble, rendered in this set: Yvonne at the glass, head tilted, smiling; Bokito
    behind it, his face lit and turned to her; a stream of hearts between their faces (no hand holding). Seen from the
    side along the glass so both faces read."""
    import effects
    from PIL import Image
    sc = X['sc']; f = F(37.4); sc.frame_set(f)          # before the palm goes up: both hands relaxed
    # hide the dream bubble itself, the camera fill and the keeper (not in the picture)
    for o in [o for o in bpy.data.objects if o.name.startswith('fx_bubble') or o.name.startswith('fx_dream')]:
        bpy.data.objects.remove(o, do_unlink=True)        # not the bubble itself in its own picture
    X['bubble'] = []
    fo = bpy.data.objects.get('segC_bokito_face')
    if fo: fo.data.energy = 0
    # the dream is clean: no sky reflection or smudges on the glass between them (it still bends light like glass)
    for m in bpy.data.materials:
        if not m.name.startswith(('zoo_glass', 'zr_glass')) or not m.use_nodes: continue
        for nd in m.node_tree.nodes:
            if nd.type == 'BSDF_PRINCIPLED' and nd.inputs['Transmission Weight'].default_value > 0.99:
                for lk in list(nd.inputs['Specular IOR Level'].links): m.node_tree.links.remove(lk)
                nd.inputs['Specular IOR Level'].default_value = 0.0; nd.inputs['IOR'].default_value = 1.02   # seen almost edge-on here: no mirror sheen over her
            if nd.type == 'MATH' and nd.operation == 'MULTIPLY': nd.inputs[1].default_value = 0.0
    # her dream face: a soft smile, eyes on him; head tilted toward her shoulder
    write_face(X['yv'], (expr_vec('warm_smile', 0.8) + expr_vec('loving_stare', 0.5))[None], f)
    up = bpy.data.objects.get(X['yv']['arm'].name + '_up')
    if up:
        hd = X['yv']['arm'].matrix_world @ X['yv']['arm'].pose.bones['Head'].head; a_ = math.radians(12)
        up.location = hd + Vector((4 * math.sin(a_), 0, 4 * math.cos(a_))); up.keyframe_insert('location', frame=f)
    # dream only: the two of them lean in close to the glass, so both faces fit well inside the round bubble
    X['g']['arm'].location.y -= 0.26; X['yv']['arm'].location.y += 0.14
    sc.frame_set(f); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); gmin = 9.0
    for o in X['g']['ms']:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); gmin = min(gmin, min((o.matrix_world @ v.co).y for v in me.vertices)); oe.to_mesh_clear()
    print('DREAM gorilla front y %.3f (glass back -10.175)' % gmin, flush=True)
    yh = head_pt(X['yv']['arm']); gf = gorilla_face(X)
    print('DREAM yvonne eyes', tuple(yh), 'gorilla face', tuple(gf), flush=True)
    for k in ('hb', 'kp'):                      # just the two of them in her dream
        for o in X[k]['ms']: o.hide_render = True
    try: X['cam'].children[0].data.energy = 0
    except Exception: pass
    ga = X['g']['arm'] if 'g' in X else None
    jb = ga.pose.bones.get('Jaw') if ga else None
    if jb:                                       # calm loving stare: his mouth closed
        ad = ga.animation_data
        if ad and ad.action:
            for fc in list(ad.action.fcurves):
                if fc.data_path == 'pose.bones["Jaw"].rotation_euler': ad.action.fcurves.remove(fc)
        jb.rotation_mode = 'XYZ'; jb.rotation_euler = (math.radians(-5), 0, 0)
    cd = bpy.data.cameras.new('dream'); cam = bpy.data.objects.new('dream', cd); sc.collection.objects.link(cam)
    # from his side, close to the glass and a little in front of him: both faces 3/4, the glass edge between them
    cam.location = Vector((1.45, -10.12, 1.57)); cd.lens = 42; cd.clip_start = 0.05
    aim = Vector((0.0, -10.20, 1.50))      # tight on both faces (it is seen small, inside the bubble)
    cam.rotation_euler = (aim - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    for nm, at, tgt, e, sz in (('dream_key_her', yh + Vector((0.45, 0.55, 0.30)), yh, 22, 0.5),
                               ('dream_key_him', gf + Vector((0.40, -0.40, 0.25)), gf, 7, 0.4)):
        ld = bpy.data.lights.new(nm, 'AREA'); ld.size = sz; ld.energy = e; ld.color = (1.0, 0.94, 0.88)
        lo = bpy.data.objects.new(nm, ld); sc.collection.objects.link(lo); lo.location = at; lo.visible_camera = False; lo.visible_glossy = False; lo.visible_transmission = False
        lo.rotation_euler = (tgt - at).to_track_quat('-Z', 'Y').to_euler()
        if nm.endswith('him'):
            try: lo.light_linking.receiver_collection = bpy.data.collections['segC_bokito_only']
            except Exception as ex: print('no light linking', ex)
    # hearts float from each face toward the other and fade before the glass (nothing passes through it)
    gy = GY_FRONT; bar_her = (Vector((0, gy - 0.005, 1.5)), Vector((0, -1, 0))); bar_him = (Vector((0, gy + 0.055, 1.5)), Vector((0, 1, 0)))
    effects.heart_stream(yh + Vector((0.03, 0.08, 0.02)), yh + Vector((0.02, 0.16, 0.22)), f - 40, f + 5, n=4, size=0.05, barrier=bar_her, stop_short=0.0, seed=3)   # hearts rise from her
    effects.heart_stream(gf + Vector((0.03, -0.12, 0.05)), gf + Vector((0.02, -0.18, 0.30)), f - 36, f + 5, n=4, size=0.05, barrier=bar_him, stop_short=0.0, seed=8)   # and from him
    sc.render.resolution_x = sc.render.resolution_y = size; sc.render.resolution_percentage = 100; sc.cycles.samples = samples
    out = out or PF + 'dream/dream_staring.png'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sc.render.filepath = out; t0 = time.time(); bpy.ops.render.render(write_still=True)
    Image.open(out).convert('RGB').save(WIP + 'segC_dream_picture.jpg', quality=90)
    print('DREAM saved', out, '%.0f s' % (time.time() - t0), flush=True)


def _bvh(objs):
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); vs, ps = [], []
    for o in objs:
        if o.type != 'MESH' or o.hide_render: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world; n = len(vs)
        vs += [mw @ v.co for v in me.vertices]; ps += [tuple(n + i for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return (BVHTree.FromPolygons(vs, ps) if vs else None), vs


def scan(X, out, f0=None, f1=None):
    """every frame of the segment: mocap.check per person, people / gorilla / glass touching, feet on the ground,
    the palm on the glass (0-3 mm, never through), the camera never inside anyone or the glass, jitter"""
    import mocap
    sc = X['sc']; f0 = f0 or F0 - 3; f1 = f1 or F1 + 3
    rep = {'frames': 0, 'flagged': [], 'counts': {}, 'info': {}}
    def flag(f, msg, key): rep['flagged'].append([f, msg]); rep['counts'][key] = rep['counts'].get(key, 0) + 1
    rep['mocap'] = {}
    glass = X['S']['glass']
    for nm, k, obs in (('Yvonne', 'yv', []), ('Husband', 'hb', []), ('Keeper', 'kp', [])):
        r = X[k + '_res']
        mc = mocap.check(X[k]['arm'], r, obstacles=obs, every=2, verbose=False)
        rep['mocap'][nm] = {'self': {kk: v[0] for kk, v in mc['self'].items()}, 'joints': {kk: len(v) for kk, v in mc['joints'].items()},
                            'floor': len(mc['floor']), 'slide_cm': mc['slide_cm']}
        for kk, v in mc['joints'].items():
            for f in v: flag(f, f'{nm} joint limit {kk}', 'joints')
        for kk, v in mc['self'].items():
            for f in v[2]: flag(f, f'{nm} self-intersection {kk} ({v[1]:.1f} cm)', 'self')
    gt, _ = _bvh([glass])
    people = [('Yvonne', X['yv']['ms']), ('Husband', X['hb']['ms']), ('Keeper', X['kp']['ms']), ('Bokito', X['g']['ms'][:1])]
    trk = {'cam': [], 'yv_head': [], 'yv_rhand': []}
    gap_min, gap_max = 9, -9
    for f in range(f0, f1 + 1):
        sc.frame_set(f); trees = []
        for nm, ms in people:
            t, vs = _bvh(ms)
            if t is None: continue
            zmin = min(v.z for v in vs)
            floor = X['S']['gorilla_spot'].z if nm == 'Bokito' else 0.0
            if zmin < floor - 0.03: flag(f, f'{nm} sinks {zmin - floor:.3f} m', 'feet')
            if zmin > floor + 0.03: flag(f, f'{nm} floats {zmin - floor:.3f} m', 'feet')
            trees.append((nm, t))
        for a in range(len(trees)):
            for b in range(a + 1, len(trees)):
                if trees[a][1].overlap(trees[b][1]): flag(f, f'{trees[a][0]} touches {trees[b][0]}', 'bodies_touch')
            if trees[a][1].overlap(gt):
                if trees[a][0] == 'Yvonne' and f >= X['yv_frames'][0]: pass       # her palm rests on it by design (gap checked below)
                else: flag(f, f'{trees[a][0]} goes into the glass', 'glass')
        if X['yv_frames'][0] <= f:
            g = palm_gap(X, f); gap_min = min(gap_min, g); gap_max = max(gap_max, g)
            if g < -0.0005: flag(f, f'palm {g * 1000:.1f} mm through the glass', 'palm')
            if g > 0.004: flag(f, f'palm {g * 1000:.1f} mm off the glass', 'palm')
        cl = sc.camera.matrix_world.translation
        for nm, t in trees + [('glass', gt)]:
            n = t.find_nearest(cl)
            if n[0] is not None and n[3] < (0.004 if nm == 'glass' else 0.05):
                flag(f, f'camera inside/too close to {nm} ({n[3] * 100:.1f} cm)', 'camera')
        a = X['yv']['arm']
        trk['cam'].append(np.array(cl)); trk['yv_head'].append(np.array(a.matrix_world @ a.pose.bones['Head'].head))
        trk['yv_rhand'].append(np.array(a.matrix_world @ a.pose.bones['RightHand'].head))
        rep['frames'] += 1
        if f % 60 == 0: print('SCAN', f, rep['counts'], flush=True)
    rep['info']['palm_gap_mm'] = [round(gap_min * 1000, 2), round(gap_max * 1000, 2)]
    for nm, xs in trk.items():
        Xs = np.array(xs); acc = np.linalg.norm(np.diff(Xs, 2, axis=0), axis=1) * 1000
        rep['info'][f'accel_max_mm_{nm}'] = round(float(acc.max()), 2)
        thr = 6.0 if nm == 'cam' else 2.5
        for i in np.nonzero(acc > thr)[0]: flag(f0 + 1 + int(i), f'jitter {nm} {acc[i]:.1f} mm/f2', 'jitter')
    json.dump(rep, open(out, 'w'), indent=1, default=float)
    print('SCAN DONE frames', rep['frames'], 'flagged', len(rep['flagged']), rep['counts'], rep['info'], flush=True)
    return rep


STILLS_LIST = [   # (t, what) key moments (low quality: 50 %, 16 samples; full quality only for the final, after the scans)
    (31.2, 'start_face_through_glass'), (33.5, 'his_enclosure'), (34.9, 'husband'), (39.3, 'palm_flat_on_glass'),
    (41.45, 'stare'), (42.75, 'his_eyes_staring_back'), (44.1, 'smile'), (46.0, 'dream_bubble'), (51.85, 'teeth'),
    (53.62, 'challenge_chest_beat'), (55.4, 'keeper_walks_in'), (57.7, 'warned_stop_touching'), (59.2, 'stop_looking_eyes'),
    (61.4, 'end_state')]


def render_still(X, t, what, samples=64, pct=100):
    from PIL import Image
    sc = X['sc']; sc.cycles.samples = samples; sc.render.resolution_percentage = pct
    sc.frame_set(F(t))
    name = 'segC_%05.2fs_%s' % (t, what)
    sc.render.filepath = STILLS + name + '.png'; t0 = time.time()
    bpy.ops.render.render(write_still=True)
    im = Image.open(STILLS + name + '.png').convert('RGB'); im.save(WIP + name + '.jpg', quality=90)
    print('STILL', name, 'frame', F(t), '%.0f s' % (time.time() - t0), flush=True)


def sheet(X, out, every=15, w=480, h=270, samples=6, f0=None, f1=None):
    """contact sheet of the camera/staging: every `every` frames, frame number + time on each"""
    from PIL import Image, ImageDraw
    sc = X['sc']; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    tmp = '/tmp/segC_sheet/'; os.makedirs(tmp, exist_ok=True); tiles = []
    for f in range(f0 or F0, (f1 or F1) + 1, every):
        sc.frame_set(f); sc.render.filepath = tmp + '%05d.png' % f; bpy.ops.render.render(write_still=True)
        im = Image.open(tmp + '%05d.png' % f).convert('RGB'); d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 150, 18), fill=(0, 0, 0)); d.text((4, 3), 'f%d  %.2fs' % (f, (f - 1) / FPS), fill=(255, 255, 0))
        tiles.append(im); print('SHEET', f, flush=True)
    cols = 6; rows = (len(tiles) + cols - 1) // cols
    S_ = Image.new('RGB', (cols * w, rows * h))
    for k, im in enumerate(tiles): S_.paste(im, ((k % cols) * w, (k // cols) * h))
    S_.save(out, quality=85); print('SHEET saved', out, flush=True)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    mode = args[0] if args else 'stills'
    if mode == 'test':
        X = build(quick=True, motion_only=True); sc = X['sc']
        import mocap
        for k in ('yv', 'hb', 'kp', 'g'):
            a = X[k]['arm']
            for t in (31.2, 40.0, 53.6, 56.0, 58.5, 61.4):
                sc.frame_set(F(t)); hb = next(b for b in a.pose.bones if mocap.canonical(b.name) == 'Hips')
                print('POS %s t%.1f hips %s' % (k, t, tuple(round(v, 3) for v in a.matrix_world @ hb.head)), flush=True)
        for t in (40.0, 53.6, 57.5):
            sc.frame_set(F(t)); print('FACEPT t%.1f gorilla %s yv_eyes %s kp_head %s hb_head %s' % (t, tuple(round(v, 3) for v in gorilla_face(X)),
                  tuple(round(v, 3) for v in head_pt(X['yv']['arm'])), tuple(round(v, 3) for v in head_pt(X['kp']['arm'])), tuple(round(v, 3) for v in head_pt(X['hb']['arm']))), flush=True)
    if mode == 'stills':
        X = build(); names = args[1:]
        for t, what in STILLS_LIST:
            if names and what not in names: continue
            render_still(X, t, what, samples=int(os.environ.get('SPP', 16)), pct=int(os.environ.get('PCT', 50)))   # Solo: low quality until all scans pass
    if mode == 'sheet':
        X = build(quick=os.environ.get('QUICK') == '1')
        sheet(X, args[1], every=int(args[2]) if len(args) > 2 else 15, f0=int(args[3]) if len(args) > 3 else None,
              f1=int(args[4]) if len(args) > 4 else None)
    if mode == 'frames':
        f0, f1, outd = int(args[1]), int(args[2]), args[3]; os.makedirs(outd, exist_ok=True)
        X = build(); sc = X['sc']
        for f in range(f0, f1 + 1):
            pth = os.path.join(outd, '%05d.png' % f)
            if os.path.exists(pth): continue
            sc.frame_set(f); sc.render.filepath = pth; bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
    if mode == 'scan':
        X = build(quick=os.environ.get('QUICK') == '1')
        scan(X, args[1] if len(args) > 1 else PF + 'seg_C/scan_segC.json')
    if mode == 'dream':
        X = build(); dream_picture(X, out=args[1] if len(args) > 1 else None, samples=int(os.environ.get('SPP', 96)))
    if mode == 'probe':
        out, t = args[1], float(args[2]); v = [float(a) for a in args[3:10]]
        probe(out, t, v[0:3], v[3:6], v[6])
    sys.stdout.flush(); os._exit(0)
