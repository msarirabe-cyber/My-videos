"""swing_short beats 11-12 (18.50-24.80 s = frames 556-745), the END of the video.
Bright morning. Two medics set him (still wedged in the cut-off bucket, soap gel on
his hair) down onto the gurney; foreground wipe (tree trunk) to the ambulance: he
sits inside on the gurney, seen through the rear-door windows; the ambulance drives
off down the road (wheels turning, lights flashing); the camera rises and pulls back
to a high wide view, the park worker + 2 firefighters stand by the empty swing frame.
  python beat_1112.py -- [--render START END] [--frames a,b] [--samples N] [--out DIR] [--check]
"""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(HERE + '/../..')
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
import chars, props, park, mocap, handpose as hp
import closeups as cu

FPS = 30
def F(t): return int(round(t * FPS)) + 1
# RE-TIME 2026-11-29 (new 20.45 s voice): the segment is 16.20-21.45 s = frames 487-644.
# The staging was built on the old 18.50-24.80 s timeline; MAPT maps old -> new seconds:
# old 18.50-21.75 (set-down, jump, back window) -> 16.20-18.70; old 21.75-24.80 (rise, wide) -> 18.70-21.45
def MAPT(t):
    if t <= 21.75:
        return 16.20 + (t - 18.50) * (18.70 - 16.20) / (21.75 - 18.50)
    return 18.70 + (t - 21.75) * (21.45 - 18.70) / (24.80 - 21.75)
def FS(t): return int(round(MAPT(t) * FPS)) + 1
F0, F1 = F(16.20), 644                 # 487 .. 644
N = F1 - F0 + 1
FWIPE = FS(20.00)                      # centre of the 7-frame dissolve (time jump: set-down -> inside the ambulance)
FDRIVE = FS(20.43)                     # ambulance starts rolling

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None, n=1):
    if k in args:
        i = args.index(k); return args[i + 1:i + 1 + n] if n > 1 else args[i + 1]
    return d

STATE = arg('--state')                 # A = before the jump on every frame, B = after (dissolve frames)
if STATE == 'A':
    FWIPE = 10 ** 6
elif STATE == 'B':
    FWIPE = FS(20.00) - 3              # after the jump on every dissolve frame
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = FPS; scn.frame_start = F0; scn.frame_end = F1
info = park.build(light='morning', ambulance=True)
SW = info['swing']; AMB = info['ambulance']
upd = lambda: bpy.context.view_layer.update()


def ease(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def key_hide(objs, f_hide=None, f_show=None):
    for o in objs:
        seq = [(F0, f_show is None)]
        if f_hide:
            seq = [(F0, True), (f_hide, False)]
        if f_show:
            seq = [(F0, False), (f_show, True)]
        for f, v in seq:
            o.hide_render = not v; o.keyframe_insert('hide_render', frame=f)
            o.hide_viewport = not v; o.keyframe_insert('hide_viewport', frame=f)
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'


def apply_clip(maker, clip, at, heading, start=0.0):
    root, arm, meshes = maker()
    root.location = (at[0], at[1], 0); upd()
    seq = mocap.Sequence(FPS)
    while True:
        seq.add(clip, start=start, blend=0.5)
        if len(seq.build()[1]) >= N:
            break
    res = mocap.apply(arm, seq, at=at, heading=heading, start_frame=F0)
    res.M = res.M[:N].copy(); res.hips = res.hips[:N].copy()
    res.M = hp.upright(res.T, res.M, res.hips)
    return root, arm, meshes, res


def tri_clear(Tx, one, side, objs, push, frame, wr1):
    """beat 4-5 recipe: triangle-level clearance - back the hand off along `push` 2 mm at a time, then open
    the fingers 4 deg at a time, until no hand/body triangle overlaps objs; then 4 mm margin"""
    from mathutils.bvhtree import BVHTree as _BT
    def _tree(objs_):
        dg_ = bpy.context.evaluated_depsgraph_get(); V_ = []; F_ = []
        for o_ in objs_:
            e_ = o_.evaluated_get(dg_); me_ = e_.to_mesh(); mw_ = e_.matrix_world; off_ = len(V_)
            V_ += [mw_ @ v.co for v in me_.vertices]; F_ += [[off_ + i for i in p_.vertices] for p_ in me_.polygons]; e_.to_mesh_clear()
        return _BT.FromPolygons(V_, F_)
    def _n():
        bpy.context.scene.frame_set(frame)
        return len(_tree(mocap.body_meshes(Tx.arm)).overlap(_tree(objs)))
    h = Tx.j(side + 'Hand'); pdir = np.asarray(push, float) / np.linalg.norm(push)
    def _move(dv):
        Ph_ = mocap.target_fk(Tx, one.M, one.hips)[0][h]
        keep = {k: one.M[0, k].copy() for k in hp._subtree(Tx, h)}
        one.M = hp.reach(Tx, one.M, one.hips, side, (Ph_ + dv)[None])
        for k, v in keep.items():
            one.M[0, k] = v
    n0 = _n()
    for it_ in range(40):
        n_ = _n()
        if n_ == 0:
            _move(pdir * 0.004); wr1(); break
        if it_ < 15:
            _move(pdir * 0.002)
        else:
            one.M = hp.curl(Tx, one.M, side, [0], (-4, -4, -4), thumb=(-3, -3, -3))
        wr1()
    return n0, _n()


def write(res, start=F0):
    return hp.write_exact(res, start)          # posed hips == res.hips (turned-rig fix)


# ============================================================ the swing frame: cut chain ends
top = SW['top'].copy()
old_chains = list(SW['chains'])
hangers = [Vector(c.matrix_world.translation) for c in old_chains]
CUT_UP = 0.72                     # upper chain ends left hanging on the beam
upper = [props.chain(h, h + Vector((0, 0, -CUT_UP)), name='CutChainTop') for h in hangers]

# ============================================================ the idiot wedged in the bucket (closeups.wedged)
a = chars.make_idiot()
a[0].location = (0, 0, 0); upd()
seq = mocap.Sequence(fps=30); seq.add('get_up_from_chair', end=0.8)
res = mocap.apply(a[1], seq, at=(0, 0), heading=0, plant_feet=False)
T = res.T
res.M = hp.upright(T, res.M, res.hips)
P = mocap.target_fk(T, res.M, res.hips)
f = int(np.argmin(res.hips[:, 2]))
Mi = np.repeat(res.M[f:f + 1], N, 0); Hi = np.repeat(res.hips[f:f + 1], N, 0)
res.M, res.hips = Mi, Hi
# beat 4-5 v2 wedged pose: he sits 8 deg forward (back clear of the back rim / back chains)
_Rl = mocap.rot_axis(np.array([1.0, 0, 0]), math.radians(8))
for _k in hp._subtree(T, T.j('Spine')):
    res.M[:, _k] = _Rl @ res.M[:, _k]
P = mocap.target_fk(T, res.M, res.hips); f = 0
write(res); scn.frame_set(F0)
hip = P[f, T.j('Hips')]
jeans = [o for o in a[2] if o.data.materials and o.data.materials[0].name == 'IdiotJeans']
jp = cu.body_pts(jeans)
near = jp[(jp[:, 2] < hip[2] + 0.02) & (jp[:, 1] > hip[1] - 0.10)]
butt_z = near[:, 2].min(); hw = near[:, 0].max() - near[:, 0].min()
# the beat 4-5 v2 bucket, exactly (swing_short/parts/bucket_v2.json) - continuity
BJ = json.load(open(os.path.join(REPO, 'swing_short/parts/bucket_v2.json')))
props.BUCKET.update(BJ['BUCKET'])
d_b = BJ['d']; w = BJ['w']
seat_bottom = butt_z - 0.014 - 0.002 - 0.008
dx, dy = top.x - hip[0], top.y - 0.02 - hip[1]
off = np.array([dx, dy, 0.42 - seat_bottom])
seat = props.bucket_seat(color=BJ['color'], w=w, d=d_b, holes=[tuple(h) for h in BJ['holes']], leg_r=BJ['leg_r'])
for o_ in seat.children:                        # bake the lugs' non-uniform scale into the mesh
    if '_lug' in o_.name:                       # (distance-to-surface fitting needs unscaled objects)
        o_.data = o_.data.copy(); o_.data.transform(Matrix.Diagonal((*o_.scale, 1.0))); o_.scale = (1, 1, 1)
old_seat = SW['seat']
for ch_ in list(old_seat.children):
    bpy.data.objects.remove(ch_, do_unlink=True)
bpy.data.objects.remove(old_seat, do_unlink=True)
seat.location = (top.x, top.y, 0.42); SW['seat'] = seat; upd()
HW = SW.get('hang_half', 0.62)
res.hips = res.hips + off
P = mocap.target_fk(T, res.M, res.hips)
eyes = [seat.matrix_world @ Vector(e) for e in seat['eyes']]
front = sorted([e for e in eyes if e.y < top.y], key=lambda e: -e.x)       # his left (+X), right (-X)
back = [e for e in eyes if e.y >= top.y]
# lower cut chain ends: front ones run from the eye up toward the beam (he holds them taut),
# back ones are 2 links left on the eye
lower = []
for e in front:
    hgt = top + Vector((-HW if e.x < top.x else HW, 0, 0))
    dv = (hgt - e).normalized()
    lower.append(props.chain(e + Vector((0, 0, 0.012)) + dv * 0.74, e + Vector((0, 0, 0.012)), name='CutChainLow'))
for e in back:
    hgt = top + Vector((-HW if e.x < top.x else HW, 0, 0))
    dv = (hgt - e).normalized()
    lower.append(props.chain(e + Vector((0, 0, 0.012)) + dv * 0.06, e + Vector((0, 0, 0.012)), name='CutChainLow'))
for o in list(SW['chains']):
    bpy.data.objects.remove(o, do_unlink=True)
SW['chains'] = []
# real fists on the two front chain ends (closeups.wedged recipe): hand on the INSIDE of the
# chain, palm facing it, fingers forward wrapping round it, elbows down and in
grips = []
# beat 4-5's final wedged pose (grip_v2.npz, frame 244): fists closed AROUND the front chains with
# 0 triangle overlaps, same bucket (bucket_v2.json) and same chain lines - used as is
import grip_v2
G2 = np.load(os.path.join(REPO, 'swing_short/parts/grip_v2.npz'), allow_pickle=True)
assert [str(b) for b in G2['bnames']] == list(T.bnames), 'bone order differs'
print('G2 arm_mw vs mine', np.abs(np.array(a[1].matrix_world) - G2['arm_mw']).max().round(4))
res.M = np.repeat(G2['M'][None], N, 0).copy(); res.hips = np.repeat(G2['hips'][None], N, 0).copy()
USE_G2 = True
# elbows OUT (forearms were inside the jacket torso in the grip_v2 pose): hands stay exactly where they
# are (same world position + rotation, so the fitted grip is unchanged), only the elbow swings outward
ELB = float(arg('--elbow', 0.55))
P2 = mocap.target_fk(T, res.M[:1], res.hips[:1])[0]
for sd, sx in (('Left', 1.0), ('Right', -1.0)):          # his left = +X
    hj = T.j(sd + 'Hand')
    keep = {k: res.M[:, k].copy() for k in hp._subtree(T, hj)}
    sh = P2[T.j(sd + 'Arm')]
    res.M = hp.reach(T, res.M, res.hips, sd, np.repeat(P2[hj][None], N, 0), pole=sh + np.array([sx * ELB, -0.10, -0.25]))
    for k, v in keep.items():
        res.M[:, k] = v
    print('ELBOW', sd, 'hand moved mm', round(float(np.linalg.norm(mocap.target_fk(T, res.M[:1], res.hips[:1])[0][hj] - P2[hj]) * 1000), 2))
for sd, ch in ([] if USE_G2 else zip(('Left', 'Right'), [c for c in lower[:2]])):
    p0 = np.array(ch.matrix_world.translation)
    d = np.array(ch.matrix_world.to_3x3() @ Vector((0, 0, -1)))
    tz = 0.95                                 # fists low on the chain ends (clear of the medics' heads)
    g = p0 + d * ((p0[2] - tz) / max(-d[2], 1e-6))
    out = np.array([np.sign(g[0] - hip[0] - off[0]), 0, 0])
    # fist AROUND the chain: hand on the inner side, palm facing the chain, fingers forward;
    # the chain lies across the base of the fingers, then the fingers curl round it
    wrist = g + np.array([0, 0.075, 0]) - out * 0.02
    sh = P[f, T.j(sd + 'Arm')]
    res.M = hp.reach(T, res.M, res.hips, sd, wrist, pole=sh - out * 0.45 + np.array([0, 0.0, -0.55]))
    res.M = hp.set_hand(T, res.M, sd, range(N), np.array([0, -1.0, 0.05]), out)
    grips.append((sd, ch, out))
# alive: slow breathing (shoulders rise/fall, 3.6 s period)
brv = np.round(np.sin(2 * np.pi * np.arange(N) / (3.6 * FPS)) * 1.2, 1)
for v in ([] if USE_G2 else np.unique(brv)):
    fr_ = list(np.nonzero(brv == v)[0])
    for sd in ('Left', 'Right'):
        res.M = hp.shrug(T, res.M, res.hips, sd, fr_, float(v))
write(res); scn.frame_set(F0)
# auto-grip on one frame, then every frame: arm reaches the fitted wrist, hand+fingers copied
one = type('R', (), {})(); one.T = T; one.M = res.M[:1].copy(); one.hips = res.hips[:1].copy(); one.action = res.action
w1 = lambda: hp.write_exact(one, F0)
w1()
for sd, ch, out in grips:
    # palm (at the finger bases) 1 cm inside the chain links' surface, then curl each finger onto the chain
    p0c = np.array(ch.matrix_world.translation); dc = np.array(ch.matrix_world.to_3x3() @ Vector((0, 0, -1)))
    hj = T.j(sd + 'Hand')
    for it in range(5):
        pp, _ = hp.palm_point(T, one.M, one.hips, sd, 0, depth=0.075)
        q = p0c + dc * ((pp - p0c) @ dc)
        want = q - out * (0.008 + 0.010)
        Ph = mocap.target_fk(T, one.M, one.hips)[0][hj]
        keep = {k: one.M[0, k].copy() for k in hp._subtree(T, hj)}
        one.M = hp.reach(T, one.M, one.hips, sd, Ph + (want - pp))
        for k, v in keep.items():
            one.M[0, k] = v
    w1()
    # fingers wrap the chain and stop on contact; any finger whose triangles still overlap the links is opened
    # 3 deg at a time (that finger only); the palm stays on the chain
    hp.grip_joints(T, one, sd, ch, F0, w1, clearance=0.004)
    from mathutils.bvhtree import BVHTree as _BT
    def _tree(objs_):
        dg_ = bpy.context.evaluated_depsgraph_get(); V_ = []; F_ = []
        for o_ in objs_:
            e_ = o_.evaluated_get(dg_); me_ = e_.to_mesh(); mw_ = e_.matrix_world; off_ = len(V_)
            V_ += [mw_ @ v.co for v in me_.vertices]; F_ += [[off_ + i for i in p_.vertices] for p_ in me_.polygons]; e_.to_mesh_clear()
        return _BT.FromPolygons(V_, F_)
    ct = _tree(lower)
    segs = hp._segment_sets(mocap.body_meshes(T.arm), sd)
    def finger_hits():
        scn.frame_set(F0)
        dg_ = bpy.context.evaluated_depsgraph_get(); hits = {}
        for o_, st in segs:
            e_ = o_.evaluated_get(dg_); me_ = e_.to_mesh(); mw_ = e_.matrix_world
            for (fg, k), idx in st.items():
                if not idx:
                    continue
                V_ = [mw_ @ me_.vertices[i].co for i in idx]
                for v_ in V_:
                    loc, nrm, _, dd = ct.find_nearest(v_)
                    if loc is not None and (dd < 0.0015 or (v_ - loc).dot(nrm) < 0):
                        hits[fg] = hits.get(fg, 0) + 1; break
            e_.to_mesh_clear()
        return hits
    n_before = len(_tree(mocap.body_meshes(T.arm)).overlap(ct))
    for it in range(30):
        hits = finger_hits()
        if not hits:
            break
        for fg in hits:
            for k in range(3):
                one.M = hp._curl_one(T, one.M, sd, 0, fg, k, -3.0)
        w1()
    n_after = len(_tree(mocap.body_meshes(T.arm)).overlap(ct))
    tc = tri_clear(T, one, sd, lower, -out, F0, w1) if n_after else (0, 0)
    print('IDIOT FIST', sd, 'tris before', n_before, 'after finger-open', n_after, 'after palm back-off', tc)
Pg = mocap.target_fk(T, one.M, one.hips)[0]
for sd, ch, out in grips:
    h = T.j(sd + 'Hand')
    res.M = hp.reach(T, res.M, res.hips, sd, np.repeat(Pg[h][None], N, 0))
    for k in hp._subtree(T, h):
        res.M[:, k] = one.M[0, k]
if USE_G2:          # exactly like beat 4-5 writes it
    mocap.write_action(T, grip_v2.fix_ctrl(T, res.M.copy()), res.hips, F0, res.action.name)
else:
    write(res)
scn.frame_set(F0)
IDI = (a, res)
# soap gel on his hair (blobs sit ON the hair)
hairm = [o for o in a[2] if o.data.materials and 'Hair' in o.data.materials[0].name]
crown = Vector(tuple(cu.crown(a[2])))
gel = cu.soap(crown + Vector((-0.02, -0.03, 0.05)), hairm)
bpy.data.objects.remove(gel[0], do_unlink=True); gel = gel[1:]

# patient carrier: everything rigid, origin = bucket bottom centre, faces -Y
car = bpy.data.objects.new('Patient', None); scn.collection.objects.link(car)
car.location = (top.x, top.y, 0.42); upd()
car_inv0 = car.matrix_world.inverted()
# his jacket hem tucked INTO the bucket + cloth kept outside the bucket / chain ends
jacket = [o for o in a[2] if o.data.materials and o.data.materials[0].name == 'IdiotJacket']
for jk in jacket:
    cu.tuck_jacket(jk, seat)
cu.keep_outside([o for o in a[2] if o.data.materials and o.data.materials[0].name in ('IdiotJacket', 'IdiotJeans')],
                [seat] + [o for o in seat.children if '_lug' in o.name] + lower)


def trim_jacket(jk, kill_fn):
    """delete jacket faces (never the gloves) whose posed centre kill_fn(c) flags"""
    import bmesh
    from mathutils.bvhtree import BVHTree as _B
    dg = bpy.context.evaluated_depsgraph_get()
    e = jk.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
    kill = [p.index for p in me.polygons if kill_fn(mw @ p.center, p, mw)]
    e.to_mesh_clear()
    gl = [i for i, m in enumerate(jk.data.materials) if m and m.name.startswith('IdiotGloves')]
    bm = bmesh.new(); bm.from_mesh(jk.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill if bm.faces[i].material_index not in gl], context='FACES')
    bm.to_mesh(jk.data); bm.free(); jk.data.update()
    return len(kill)


# (a) jacket where the chain ends run past it: the chain lies ON the cloth, never through it
from mathutils.bvhtree import BVHTree as _BV
dg_ = bpy.context.evaluated_depsgraph_get()
ch_trees = []
for c_ in lower:
    ec = c_.evaluated_get(dg_); ch_trees.append(_BV.FromObject(ec, dg_)); ch_trees[-1] = (ch_trees[-1], ec.matrix_world.inverted(), ec.matrix_world)
def near_chain(c, p, mw):
    for t_, inv_, mw_ in ch_trees:
        hit = t_.find_nearest(inv_ @ c)
        if hit[0] is not None and (mw_ @ hit[0] - c).length < 0.012:
            return True
    return False
# (b) hem flaring out over the SIDE walls / lugs (where the medics hold): tucked in
sp_ = np.array([seat.matrix_world @ v.co for v in seat.data.vertices])
rim_ = sp_[:, 2].max(); cx_, cy_ = sp_[:, 0].mean(), sp_[:, 1].mean(); hwx = (sp_[:, 0].max() - sp_[:, 0].min()) / 2
def over_side(c, p, mw):
    return c.z < rim_ + 0.07 and abs(c.x - cx_) > hwx - 0.01 and abs(c.y - cy_) < d_b / 2 + 0.04
def kill_overlap(jk, others, frames):
    """delete the jacket faces (not gloves) that BVH-overlap any of `others` on any of `frames`"""
    import bmesh
    kill = set()
    for fr_ in frames:
        scn.frame_set(fr_); upd()
        dg = bpy.context.evaluated_depsgraph_get()
        e = jk.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        tj = _BV.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear()
        for o in others:
            if o.hide_render:
                continue
            eo = o.evaluated_get(dg); mo = eo.to_mesh(); mwo = eo.matrix_world
            to = _BV.FromPolygons([mwo @ v.co for v in mo.vertices], [tuple(p.vertices) for p in mo.polygons]); eo.to_mesh_clear()
            kill |= {i for i, _ in tj.overlap(to)}
    gl = [i for i, m in enumerate(jk.data.materials) if m and m.name.startswith('IdiotGloves')]
    bm = bmesh.new(); bm.from_mesh(jk.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill if bm.faces[i].material_index not in gl], context='FACES')
    bm.to_mesh(jk.data); bm.free(); jk.data.update()
    return len(kill)


JACKET_OBJS = [o for o in a[2] if o.name == 'Object_17'] or jacket
for jk in JACKET_OBJS:
    print('TRIM jacket: chain-overlap', kill_overlap(jk, lower, [F0]), 'side flare', trim_jacket(jk, over_side))
for o in [a[0], seat] + lower + gel:
    mw = o.matrix_world.copy(); o.parent = car; o.matrix_world = mw
upd()

# confetti left by beats 4-5: grass pieces stay, pieces on him follow his bones, pieces on the
# bucket ride with the bucket (loaded while the bucket still hangs where beat 4-5 had it)
import confetti
CONF = confetti.load(os.path.join(REPO, 'swing_short/parts/confetti_810.json'), a[1], pivot=SW['pivot'])
for o in list(CONF):                      # pieces that rested on the old full chains would float here: drop them
    if o.parent is None and o.matrix_world.translation.z > 0.05:
        CONF.remove(o); bpy.data.objects.remove(o, do_unlink=True)
for o in list(CONF):                      # bucket pieces: their pivot-relative pose doesn't carry over (they float) - drop
    if o.parent == SW['pivot']:
        CONF.remove(o); bpy.data.objects.remove(o, do_unlink=True)
# beat 4-5's per-piece lift (confetti_body_fix.json) so the pieces match their segment; my own check below lifts more if needed
from mathutils import Matrix as _Mx
FIXJ = json.load(open(os.path.join(REPO, 'swing_short/parts/confetti_body_fix.json')))['pieces']
for o in CONF:
    k = str(int(o.name[8:11]))
    if o.parent == a[1] and k in FIXJ:
        o.matrix_basis = o.matrix_basis @ _Mx(FIXJ[k]['local_fix'])
upd()
print('CONFETTI', len(CONF), sum(1 for o in CONF if o.parent == car), sum(1 for o in CONF if o.parent == a[1]))

# ============================================================ gurney + where he sits on it
G = np.array([0.75, -0.75])                 # gurney centre (long axis Y, head end +Y)
gur, gobjs = props.gurney()
gur.location = (G[0], G[1], 0)
DECK = 0.81
# bucket on the flat foot section; legs must hang past the foot end (y < end - 3 cm)
car_local = lambda pts: pts - np.array([top.x, top.y, 0.42])
bodyp = car_local(cu.body_pts(a[2]))
low = bodyp[bodyp[:, 2] < -0.005]
y_end = G[1] - 0.975
by = y_end - 0.035 - low[:, 1].max() if len(low) else y_end + 0.45
by = max(by, y_end + 0.20)
END = np.array([G[0], by, DECK])
START = END + np.array([0.0, 0.0, 0.10])    # mid-lift: held up above the deck, coming over from their side
print('LOW legs y max', round(float(low[:, 1].max()), 3) if len(low) else None, 'bucket centre y', round(float(by), 3))


def car_pos(fr):
    t = (fr - F0) / (FS(19.25) - F0)
    sx = float(ease(t / 0.75)); sz = float(ease((t - 0.25) / 0.75))
    return START + (END - START) * np.array([sx, 0.0, sz])


# ============================================================ ambulance: doors' windows, wheels, lights, interior
amb_meshes = [o for o in bpy.data.objects if o.type == 'MESH' and park._under(o, AMB)]
body = [o for o in amb_meshes if o.name.startswith('amulans')][0]
doors = [o for o in amb_meshes if o.name.startswith(('Object002', 'Object006'))]
win = bpy.data.objects.new('WinSpace', None); scn.collection.objects.link(win)
win.matrix_world = Matrix.Identity(4); win.parent = AMB; win.matrix_parent_inverse = AMB.matrix_world.inverted()
WINS = [(-11.856, -11.497), (-11.28, -10.94)]; WZ = (1.58, 1.98)


def glass_mask(m):
    m = m.copy(); m.name += '_door'
    nt = m.node_tree; Nn = nt.nodes; L = nt.links
    out = [n for n in Nn if n.type == 'OUTPUT_MATERIAL'][0]
    src = out.inputs['Surface'].links[0].from_socket
    tc = Nn.new('ShaderNodeTexCoord'); tc.object = win
    sep = Nn.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    def rng(sock, lo, hi):
        a1 = Nn.new('ShaderNodeMath'); a1.operation = 'GREATER_THAN'; a1.inputs[1].default_value = lo; L.new(sock, a1.inputs[0])
        a2 = Nn.new('ShaderNodeMath'); a2.operation = 'LESS_THAN'; a2.inputs[1].default_value = hi; L.new(sock, a2.inputs[0])
        mm = Nn.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; L.new(a1.outputs[0], mm.inputs[0]); L.new(a2.outputs[0], mm.inputs[1])
        return mm.outputs[0]
    zin = rng(sep.outputs['Z'], *WZ)
    acc = None
    for y0, y1 in WINS:
        yi = rng(sep.outputs['Y'], y0, y1)
        mm = Nn.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; L.new(yi, mm.inputs[0]); L.new(zin, mm.inputs[1])
        if acc is None:
            acc = mm.outputs[0]
        else:
            ad = Nn.new('ShaderNodeMath'); ad.operation = 'MAXIMUM'; L.new(acc, ad.inputs[0]); L.new(mm.outputs[0], ad.inputs[1]); acc = ad.outputs[0]
    tr = Nn.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (0.80, 0.85, 0.86, 1)
    if arg('--maskdbg'):
        tr = Nn.new('ShaderNodeEmission'); tr.inputs[0].default_value = (1, 0, 0, 1)
    gl = Nn.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.05
    g2 = Nn.new('ShaderNodeMixShader'); g2.inputs[0].default_value = 0.05
    L.new(tr.outputs[0], g2.inputs[1]); L.new(gl.outputs[0], g2.inputs[2])
    mx = Nn.new('ShaderNodeMixShader'); L.new(acc, mx.inputs[0]); L.new(src, mx.inputs[1]); L.new(g2.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs['Surface'])
    return m


for o in doors:
    o.data = o.data.copy()
    o.data.materials[0] = glass_mask(o.data.materials[0])
# wheels: split the wheel parts out of the body so they can turn
WR = 0.36
pw = props._world_pts(body); lab = np.array(props._components(body.data))
wheels = []
for cx in (1.33, 5.49):
    for side in (-1, 1):
        sel = np.zeros(len(pw), bool)
        for c in np.unique(lab):
            idx = lab == c; q = pw[idx]
            r = np.hypot(q[:, 0] - cx, q[:, 2] - 0.355)
            ys = (q[:, 1] + 11.4) * side
            if r.max() < 0.385 and ys.min() > 0.78:
                sel |= idx
        if not sel.any():
            continue
        for o in bpy.data.objects:
            o.select_set(False)
        bpy.context.view_layer.objects.active = body; body.select_set(True)
        for v in body.data.vertices:
            v.select = bool(sel[v.index])
        for e in body.data.edges:
            e.select = all(sel[i] for i in e.vertices)
        for pg in body.data.polygons:
            pg.select = all(sel[i] for i in pg.vertices)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
        wo = [o for o in bpy.context.selected_objects if o != body][0]
        hub = bpy.data.objects.new('Hub', None); scn.collection.objects.link(hub)
        hub.location = (cx, -11.4 + side * 1.0, 0.355); upd()
        mw = wo.matrix_world.copy(); wo.parent = hub; wo.matrix_world = mw
        mw = hub.matrix_world.copy(); hub.parent = AMB; hub.matrix_parent_inverse = AMB.matrix_world.inverted()
        wheels.append(hub)
        pw = props._world_pts(body); lab = np.array(props._components(body.data))
print('WHEELS', len(wheels))
# flashing lights: lenses on the rear top lamps + the front corners, with small point lights
lens_mats = []
LAMPS = [((7.075, -12.37, 2.535), (1, 0.05, 0.03), 0), ((7.075, -11.36, 2.535), (1, 0.95, 0.85), 1),
         ((7.075, -10.43, 2.535), (1, 0.05, 0.03), 0)]
flash = []
for (x, y, z), col, ph in LAMPS:
    m = bpy.data.materials.new('Flash'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Emission Color'].default_value = (*col, 1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1, location=(x, y, z))
    s = bpy.context.object; s.scale = (0.012, 0.075, 0.045); s.data.materials.append(m); s.name = 'FlashLens'
    for pg in s.data.polygons:
        pg.use_smooth = True
    ld = bpy.data.lights.new('Flash', 'POINT'); ld.color = col; ld.shadow_soft_size = 0.05
    lo = bpy.data.objects.new('FlashL', ld); scn.collection.objects.link(lo)
    lo.location = (x + (0.15 if x > 4 else -0.15), y, z)
    for o in (s, lo):
        mw = o.matrix_world.copy(); o.parent = AMB; o.matrix_parent_inverse = AMB.matrix_world.inverted()
    flash.append((b, ld, ph))
for fr in range(F0, F1 + 1):
    for b, ld, ph in flash:
        on = ((fr // 5) + ph) % 2 == 0
        b.inputs['Emission Strength'].default_value = 25.0 if on else 0.3
        b.inputs['Emission Strength'].keyframe_insert('default_value', frame=fr)
        ld.energy = 30.0 if on else 0.0; ld.keyframe_insert('energy', frame=fr)
# interior light (patient compartment lights on)
il = bpy.data.lights.new('Cabin', 'AREA'); il.energy = 450; il.size = 1.2; il.color = (1.0, 0.97, 0.92)
ilo = bpy.data.objects.new('CabinL', il); scn.collection.objects.link(ilo); ilo.location = (5.6, -11.4, 2.45)
ilo.parent = AMB; ilo.matrix_parent_inverse = AMB.matrix_world.inverted()
fd = bpy.data.lights.new('CabinFill', 'AREA'); fd.energy = 160; fd.size = 0.8; fd.color = (1.0, 0.97, 0.92)
fdo = bpy.data.objects.new('CabinFillL', fd); scn.collection.objects.link(fdo); fdo.location = (6.85, -11.4, 2.25)
fdo.rotation_euler = (0, math.radians(60), 0)
fdo.parent = AMB; fdo.matrix_parent_inverse = AMB.matrix_world.inverted()
# interior floor height
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get()
fl = None
for o in amb_meshes:
    if o.name.startswith(('amulans', 'Object003')):
        e = o.evaluated_get(dg); tr_ = BVHTree.FromObject(e, dg); inv = e.matrix_world.inverted()
        h = tr_.ray_cast(inv @ Vector((5.0, -11.4, 1.5)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
        if h[0] is not None:
            z = (e.matrix_world @ h[0]).z
            fl = z if fl is None else max(fl, z)
FLOOR = fl if fl is not None else 0.48
print('AMB FLOOR', FLOOR)


def amb_x(fr):
    t = max(0.0, (fr - FDRIVE) / FPS)
    return 4.0 - (0.5 * 1.3 * t * t if t < 3.2 else 0.5 * 1.3 * 3.2 ** 2 + 1.3 * 3.2 * (t - 3.2))


# inside: gurney along X, foot end toward the rear doors, he faces the doors (+X)
IN_G = np.array([7.07 - 0.62 - 0.975 - 0.05, -11.4, FLOOR])
for fr in range(F0, F1 + 1):
    AMB.location.x = amb_x(fr); AMB.keyframe_insert('location', index=0, frame=fr)
    for hub in wheels:
        hub.rotation_euler.y = -(4.0 - amb_x(fr)) / WR; hub.keyframe_insert('rotation_euler', index=1, frame=fr)
    dxa = amb_x(fr) - 4.0
    if fr < FWIPE:
        p = car_pos(fr); car.location = Vector(tuple(p)); car.rotation_euler.z = 0
        gur.location = (G[0], G[1], 0); gur.rotation_euler.z = 0
    else:
        # local bucket offset on the gurney (same as outside), rotated -Y -> +X (+90 deg)
        loc_off = np.array([END[1] - G[1], 0.0])            # along the gurney axis (negative = foot end)
        gur.location = (IN_G[0] + dxa, IN_G[1], IN_G[2]); gur.rotation_euler.z = math.radians(90)
        car.location = (IN_G[0] - loc_off[0] + dxa, IN_G[1], IN_G[2] + DECK); car.rotation_euler.z = math.radians(90)
    for o in (car, gur):
        o.keyframe_insert('location', frame=fr); o.keyframe_insert('rotation_euler', index=2, frame=fr)
for o in (car, gur, AMB) + tuple(wheels):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
for fc in car.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        if int(kp.co[0]) == FWIPE - 1:
            kp.interpolation = 'CONSTANT'
for fc in gur.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        if int(kp.co[0]) == FWIPE - 1:
            kp.interpolation = 'CONSTANT'

# ============================================================ medics: hands on the bucket rim while setting him down
scn.frame_set(F0); upd()
sp = np.array([[v.co.x, v.co.y, v.co.z] for v in seat.data.vertices])
sp_w = props._world_pts(seat)               # at F0 (carrier at START)
car_mw0 = np.array(car.matrix_world)


def rim(xl, yl):
    """top of the bucket rim nearest local (x, y) of the carrier frame, world at F0"""
    loc = sp_w - car_mw0[:3, 3]
    d = np.hypot(loc[:, 0] - xl, loc[:, 1] - yl)
    k = d < 0.025
    q = sp_w[k]; return q[q[:, 2].argmax()]


hx = w / 2 + 0.002


def tri_overlap(A, B, fr_):
    scn.frame_set(fr_); upd()
    dg = bpy.context.evaluated_depsgraph_get()
    def tree(objs):
        vs = []; ps = []
        for o in objs:
            eo = o.evaluated_get(dg); me = eo.to_mesh(); mw = eo.matrix_world; n0 = len(vs)
            vs += [mw @ v.co for v in me.vertices]; ps += [tuple(i + n0 for i in p.vertices) for p in me.polygons]; eo.to_mesh_clear()
        return _BV.FromPolygons(vs, ps)
    return len(tree(A).overlap(tree(B)))
# the bucket is tight round his hips (no room for fingers inside the rim): each medic presses
# both palms flat on the OUTSIDE of his side wall and they lift it between them
# each medic lifts by the two side LUGS on his side of the bucket: palm up under the lug,
# fingers curled round it (elbows out, clear of his jacket)
lugs = [o for o in seat.children if '_lug' in o.name]
def lug_at(sx, sy):
    cur = scn.frame_current; scn.frame_set(F0); upd()           # lug positions at F0 (carrier at START)
    best = None
    for o in lugs:
        W = props._world_pts(o); c = W.mean(0) - car_mw0[:3, 3]
        if np.sign(c[0]) == sx and np.sign(c[1]) == sy:
            best = (o, W)
    scn.frame_set(cur); upd()
    return best
GRIPS = {  # medic: [(hand, lug x-side, lug y-side)]
    'A': [('Left', -1, 1), ('Right', -1, -1)],     # A on the -X side faces +X: left hand = +Y lug
    'B': [('Right', 1, 1), ('Left', 1, -1)],       # B on the +X side faces -X: right hand = +Y lug
}
MED = {}
for key, maker, at, hd in (('A', lambda: chars.make_medic(0), (END[0] - float(arg('--medA', 0.47)), START[1] + float(arg('--medY', 0.0))), 90),
                           ('B', lambda: chars.make_medic(1), (END[0] + float(arg('--medB', 0.52)), START[1] + float(arg('--medYB', 0.24))), float(arg('--hdB', -110)))):
    root, arm, meshes, mres = apply_clip(maker, 'idle_still', at, hd, start=0.5 if key == 'A' else 2.0)
    MED[key] = (root, arm, meshes, mres)
bmesh_obj = seat
fref = FS(19.0) - F0
for key, (root, arm, meshes, mres) in MED.items():
    Tm = mres.T
    # lifting a low, heavy load: lean the upper body forward from the waist (towards the bucket)
    LEAN = math.radians(float(arg('--lean' if key == 'A' else '--leanB', 10.0))) * (1.0 if key == 'A' else -1.0)
    cl, sl = math.cos(LEAN), math.sin(LEAN)
    Rl = np.array([[cl, 0, sl], [0, 1, 0], [-sl, 0, cl]])
    SIDE = math.radians(float(arg('--sideA', 0.0) if key == 'A' else arg('--sideB', 12.0)))   # lean towards the low front lug (-Y)
    Rl = np.array([[1, 0, 0], [0, math.cos(SIDE), -math.sin(SIDE)], [0, math.sin(SIDE), math.cos(SIDE)]]) @ Rl
    for k in hp._subtree(Tm, Tm.j('Spine')):
        mres.M[:, k] = Rl @ mres.M[:, k]
    P0 = mocap.target_fk(Tm, mres.M, mres.hips)
    for sd, lx, ly in GRIPS[key]:
        lo_, W = lug_at(lx, ly)
        g0 = np.array([W[:, 0].mean() + lx * 0.032, W[:, 1].mean(), W[:, 2].min()])   # under the OUTER half of the lug (clear of the wall)
        tg = np.array([g0 - START + car_pos(F0 + i) for i in range(N)])
        palm = np.array([0.0, 0.0, 1.0])                                   # palm up under the lug
        fing = np.array([0.0, -ly, 0.25]); fing /= np.linalg.norm(fing)    # fingers across the lug
        if key == 'B' and arg('--fingB'):                                  # B: fingers pointing in toward the bucket (box-carry grip, shorter reach past his fist)
            fing = np.array([-lx, -ly * float(arg('--fingB')), 0.5]); fing /= np.linalg.norm(fing)
        wr = tg - palm * 0.024 - fing * 0.075
        sh = P0[:, Tm.j(sd + 'Arm')]
        mres.M = hp.reach(Tm, mres.M, mres.hips, sd, wr, pole=sh + np.array([0.35 * lx, (float(arg('--poleYB', 0.25)) if key == 'B' else 0.25) * ly, -0.70]))
        mres.M = hp.set_hand(Tm, mres.M, sd, range(N), fing, palm)
        print('LUGPOS', key, sd, np.round(g0, 3), 'shoulder', np.round(sh[fref], 3))
        print('REACH', key, sd, 'err', round(float(np.linalg.norm(hp.hand_pos(Tm, mres.M, mres.hips, sd)[fref] - wr[fref])), 3), 'sh-dist', round(float(np.linalg.norm(sh[fref] - wr[fref])), 3))
    write(mres)
    # mesh-exact grip at the reference frame, copied to every frame
    scn.frame_set(F0 + fref)
    one = type('R', (), {})(); one.T = Tm; one.M = mres.M[fref:fref + 1].copy(); one.hips = mres.hips[fref:fref + 1].copy()
    one.action = mres.action
    wr1 = lambda one=one: hp.write_exact(one, F0 + fref)
    for sd, lx, ly in GRIPS[key]:
        lo_, _ = lug_at(lx, ly)
        dd = hp.fit_hold(Tm, one, sd, lo_, (0, 0, -1.0), F0 + fref, wr1, max_iter=30, clearance=0.004, curl_fingers=False)
        print('FIT', key, sd, round(float(dd), 4), hp.grip_joints(Tm, one, sd, [lo_, seat] + [o for o in seat.children if '_eye' in o.name], F0 + fref, wr1, clearance=0.004))
    bparts = [seat] + [o for o in seat.children if o.type == 'MESH']
    for sd, lx, ly in GRIPS[key]:
        print('MEDIC', key, sd, 'bucket tris before/after clearance', tri_clear(Tm, one, sd, bparts, (0.3 * lx, 0, -1.0), F0 + fref, wr1))

    Pone = mocap.target_fk(Tm, one.M, one.hips)[0]
    for sd, lx, ly in GRIPS[key]:
        h = Tm.j(sd + 'Hand')
        tg = np.array([Pone[h] - car_pos(F0 + fref) + car_pos(F0 + i) for i in range(N)])
        sx = 1.0 if key == 'A' else -1.0
        mres.M = hp.reach(Tm, mres.M, mres.hips, sd, tg, pole=P0[:, Tm.j(sd + 'Arm')] + np.array([0.35 * lx, (float(arg('--poleYB', 0.25)) if key == 'B' else 0.25) * ly, -0.70]))
        for k in hp._subtree(Tm, h):
            mres.M[:, k] = one.M[0, k]
    # owner rule: they look at what they handle - the bucket / his face
    look = np.array([car_pos(F0 + i) + np.array([0, -0.05, 0.55]) for i in range(N)])
    mres.M = hp.aim_head(Tm, mres.M, mres.hips, look)
    write(mres)
    key_hide(meshes + [arm], f_hide=FWIPE)
# medics' sleeves pressing on his jacket while they lift: that cloth is under their arms - remove the overlapped faces
for jk in JACKET_OBJS:
    print('TRIM jacket: medic-overlap', kill_overlap(jk, MED['A'][2] + MED['B'][2], list(range(F0, FWIPE))))
scn.frame_set(F0)

# ============================================================ worker + firefighters by the empty swing frame
WATCH = []
for maker, at, hd, st in ((chars.make_worker, (-2.20, -1.95), 30, 0.0),
                          (lambda: chars.make_firefighter(0), (-1.35, -1.95), 28, 1.2),
                          (lambda: chars.make_firefighter(1), (-0.50, -2.10), 25, 2.4)):
    X = apply_clip(maker, 'idle_still', at, hd, start=st)
    look = []
    for i in range(N):
        fr = F0 + i
        pa = car_pos(min(fr, FWIPE - 1)) + np.array([0, 0, 0.5])
        pb = np.array([amb_x(fr) + 3.0, -11.4, 1.4])
        wgt = float(ease((fr - (FWIPE - 6)) / 14.0))
        look.append(pa * (1 - wgt) + pb * wgt)
    X[3].M = hp.aim_head(X[3].T, X[3].M, X[3].hips, np.array(look))
    write(X[3]); WATCH.append(X)

# ============================================================ wipe tree + camera
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.sensor_fit = 'VERTICAL'
tgt = bpy.data.objects.new('CamTgt', None); scn.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
K = json.load(open(os.path.join(HERE, 'cams.json')))['16.20']
bucket_c = Vector(tuple(END)) + Vector((0.0, 0, 0.45))
rearwin = lambda fr: Vector((7.07 + amb_x(fr) - 4.0, -11.4, 1.78))
KEYS = [
    (F0, Vector(K['loc']), Vector(K['target']), K['lens']),
    (FS(19.05), Vector((1.35, -3.15, 1.45)), bucket_c + Vector((0.0, 0, 0.0)), 32),     # push in on the set-down (front 3/4)
    (FS(19.60), Vector((1.75, -3.65, 1.60)), bucket_c + Vector((0.1, -0.3, -0.05)), 30),
    (FS(20.45), Vector((9.70, -11.05, 1.78)), rearwin(FS(20.45)), 34),                    # glide to the rear windows (wipe on the way)
    (FS(21.20), Vector((8.90 + amb_x(FS(21.2)) - 4.0 + 0.6, -11.25, 1.85)), rearwin(FS(21.2)), 36),  # follow behind: him through the window
    (FS(21.75), Vector((8.0, -12.6, 2.6)), rearwin(FS(21.75)) + Vector((-1.0, 0, -0.2)), 32),
    (FS(23.30), Vector((11.0, -21.0, 11.0)), Vector((-4.0, -7.0, 0.5)), 24),             # rise + pull back: high wide
    (F1, Vector((12.0, -26.0, 16.0)), Vector((-4.5, -6.5, 0.0)), 22),
]
for t_, loc, tg, lens in KEYS:
    cam.location = loc; cam.keyframe_insert('location', frame=t_)
    tgt.location = tg; tgt.keyframe_insert('location', frame=t_)
    cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=t_)
for o in (cam, tgt, cam.data):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
for o in (cam, tgt, cam.data):
    for fc in o.animation_data.action.fcurves:
        fc.keyframe_points[0].interpolation = 'LINEAR'
        fc.keyframe_points[-2].interpolation = 'LINEAR'
# confetti lying on his curved body: tilt each body piece to the surface normal and lift it until its
# lowest corner is >= 1 mm off every surface (body, gel, bucket, chains) - no piece cuts into a mesh
def _conf_surf():
    import check_1112
    return check_1112.wtree([o for o in a[2] + gel + [seat] + [o for o in seat.children if o.type == 'MESH'] + lower if o.type == 'MESH'])
def lift_confetti():
    from mathutils import Matrix
    scn.frame_set(F0); upd(); tr = _conf_surf(); n_fix = 0; gaps = []
    for o in [c for c in CONF if c.parent == a[1]]:
        mw0 = o.matrix_world
        gap0 = min((mw0 @ v.co - tr.find_nearest(mw0 @ v.co)[0]).length for v in o.data.vertices)
        if not check_1112.ov(check_1112.wtree([o]), tr) and gap0 <= 0.0025:
            continue                                                         # clear and resting: leave it as beat 4-5 had it
        mw = o.matrix_world.copy(); c = mw.translation.copy()
        loc, nrm, _, _ = tr.find_nearest(c)
        if loc is None:
            continue
        if (c - loc).dot(nrm) < 0:
            nrm = -nrm
        z = (mw.to_3x3() @ Vector((0, 0, 1))).normalized()
        if z.dot(nrm) < 0:
            z = -z
        R = z.rotation_difference(nrm).to_matrix().to_4x4()
        base = Matrix.Translation(loc) @ R @ Matrix.Translation(-c) @ mw     # centre onto the surface point, aligned
        V = [v.co.copy() for v in o.data.vertices]
        for k in range(200):
            h = 0.0005 * k
            m = Matrix.Translation(nrm * h) @ base
            W = [m @ v for v in V]
            ok = all((w - tr.find_nearest(w)[0]).length >= 0.001 for w in W)
            one = check_1112.BVHTree.FromPolygons(W, [tuple(p.vertices) for p in o.data.polygons])
            if ok and not one.overlap(tr):
                break
        o.matrix_world = m; n_fix += 1; gaps.append(min((w - tr.find_nearest(w)[0]).length for w in W))
    upd()
    print('CONFETTI lifted', n_fix, 'min gap mm', round(min(gaps) * 1000, 2) if gaps else None, 'max gap mm', round(max(gaps) * 1000, 2) if gaps else None)
import check_1112
if not os.environ.get('NOCONFFIX'):
    lift_confetti()
# ============================================================ render
scn.render.engine = 'CYCLES'; scn.cycles.samples = int(arg('--samples', 12)); scn.cycles.use_denoising = True
scn.cycles.device = 'CPU'; scn.render.use_persistent_data = True
res_y = int(arg('--res', 1280)); scn.render.resolution_y = res_y; scn.render.resolution_x = res_y * 9 // 16
scn.view_settings.view_transform = 'AgX'; scn.render.use_motion_blur = False
scn.cycles.max_bounces = 4; scn.cycles.diffuse_bounces = 2; scn.cycles.glossy_bounces = 2; scn.cycles.transmission_bounces = 4
scn.cycles.transparent_max_bounces = 8
if arg('--save'):
    bpy.ops.wm.save_as_mainfile(filepath=arg('--save'))
if arg('--dbg'):
    for o in doors:
        o.hide_render = True
    scn.frame_set(int(arg('--dbg'))); upd()
    print('CAR', car.matrix_world.translation, 'GUR', gur.matrix_world.translation, 'AMB', AMB.location)
if '--grips' in args:                  # close-up stills of every grip, 3 angles
    cam.constraints.clear(); cam.animation_data_clear(); cam.data.animation_data_clear()
    os.makedirs(arg('--out', '/tmp/claude-0/grips'), exist_ok=True)
    for fr in (575,):
        scn.frame_set(fr); upd()
        c = car.matrix_world.translation + Vector((0, 0, 0.32))
        for side_, sdn in (('Left', 'L'), ('Right', 'R')):
            hpnt = Vector(tuple(mocap.target_fk(IDI[1].T, IDI[1].M[fr - F0:fr - F0 + 1], IDI[1].hips[fr - F0:fr - F0 + 1])[0][IDI[1].T.j(side_ + 'Hand')]))
            hpnt = car.matrix_world @ (car_inv0 @ hpnt)
            for k_, o_ in enumerate((Vector((0, -0.35, 0.05)), Vector((0.3 if side_ == 'Left' else -0.3, -0.15, 0.1)), Vector((0, 0.05, 0.38)))):
                cam.location = hpnt + o_; cam.data.lens = 50
                cam.rotation_euler = (hpnt - cam.location).to_track_quat('-Z', 'Y').to_euler()
                scn.render.filepath = f"{arg('--out', '/tmp/claude-0/grips')}/fist_{sdn}{k_}.png"; bpy.ops.render.render(write_still=True)
        for nm, offv in (('frontL', (-0.55, -0.75, 0.30)), ('frontR', (0.55, -0.75, 0.30)), ('top', (0.0, -0.25, 1.05)),
                         ('backL', (-0.35, 0.75, 0.55)), ('backR', (0.35, 0.75, 0.55))):
            cam.location = c + Vector(offv); cam.data.lens = 35
            cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
            scn.render.filepath = f"{arg('--out', '/tmp/claude-0/grips')}/grip_{fr}_{nm}.png"; bpy.ops.render.render(write_still=True)
if '--check' in args:
    import check_1112
    check_1112.run(globals())
if arg('--selfcheck'):
    import check_1112
    check_1112.run_self(globals(), int(arg('--selfcheck')))
if arg('--detail'):
    import check_1112
    check_1112.run_detail(globals(), int(arg('--detail')))
if '--overlap' in args:
    import check_1112
    check_1112.run_overlap(globals())
    check_1112.run_conf(globals())
if '--confcheck' in sys.argv:
    import check_1112
    check_1112.run_conf(globals()); check_1112.conf_gaps(globals())
out = arg('--out', '/tmp/claude-0/b1112')
if arg('--frames'):
    os.makedirs(out, exist_ok=True)
    for fr in map(int, arg('--frames').split(',')):
        scn.frame_set(fr); scn.render.filepath = f'{out}/t{fr:04d}.png'; bpy.ops.render.render(write_still=True)
if arg('--render'):
    s, e = map(int, arg('--render', n=2))
    os.makedirs(out, exist_ok=True)
    for fr in range(s, e + 1):
        scn.frame_set(fr)
        scn.render.filepath = f'{out}/f{fr:04d}.png'
        if not os.path.exists(scn.render.filepath):
            bpy.ops.render.render(write_still=True)
