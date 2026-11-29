"""swing_short beat 10 (14.00-16.20 s = frames 421-487, re-timed voice): firefighters cut the swing free.
Bright morning. The idiot sits wedged in the bucket (closeups.wedged build) with soap gel
on his hair. Firefighter A (beside the swing, +X side) holds the bucket's side rim with
both gloved hands. Firefighter B stands on the step stool behind the swing and cuts the
+X chains (one squeeze, the two chains of that side meet just under the hanger), re-aims
and cuts the -X chains. The cut lower chains drop and drape onto the mulch, the upper
stubs swing a little from the bar; A then lowers the bucket (idiot inside) gently onto
the ground. The park worker watches from ~2 m.
  python beat_10.py -- [--render S E] [--frames a,b,c] [--samples N] [--res H] [--out DIR] [--check]
Frame = round(t*30)+1."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(HERE + '/../..')
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
import chars, props, park, mocap, handpose as hp
import closeups as cu

_rest_palm0 = hp.rest_palm
def _rest_palm(T, side):
    """firefighter gloves have only thumb + index bones: palm normal from the thumb side"""
    if T.j(side + 'HandPinky1') is not None:
        return _rest_palm0(T, side)
    h = T.j(side + 'Hand'); i1 = T.j(side + 'HandIndex1'); t1 = T.j(side + 'HandThumb1')
    d = T.H[i1] - T.H[h]; d /= np.linalg.norm(d)
    lat = T.H[t1] - T.H[h]; lat -= d * (lat @ d); lat /= np.linalg.norm(lat)
    n = (1 if side == 'Left' else -1) * np.cross(d, lat)
    return d, n / np.linalg.norm(n)
hp.rest_palm = _rest_palm

FPS = 30
def F(t): return int(round(t * FPS)) + 1
F0, F1 = F(14.00), F(16.20)          # 421 .. 487 (re-timed voice)
N = F1 - F0 + 1
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None, n=1):
    if k in args:
        i = args.index(k); return args[i + 1:i + 1 + n] if n > 1 else args[i + 1]
    return d

# ------------------------------------------------------------------ timing (frames)
SQ1 = (F(14.12), F(14.55))     # squeeze 1 (A's side, -X), snap at the end - 'firefighters' 14.10
AIM = (F(14.62), F(15.00))     # re-aim to the second (+X) chains
SQ2 = (F(15.05), F(15.48))     # squeeze 2 (+X), snap just before 'chains' 15.64
LOW = (F(15.52), F1)           # A lowers the bucket onto the ground by 16.20
REL = (F(14.02), F(14.40))     # (legacy)
FALL = 14                      # frames for a cut chain to drop

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = FPS; scn.frame_start = F0; scn.frame_end = F1
info = park.build(light='morning', ambulance=False)
SW = info['swing']
GROUND = 0.004                 # mulch disc top


def ease(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def ramp(f, a, b):
    return float(ease((f - a) / max(1, b - a)))


def write(res):
    return hp.write_exact(res, F0)          # posed hips == res.hips (turned-rig fix)


def subtree(T, b):
    return hp._subtree(T, T.j(b))


# ================================================================== the idiot, wedged (closeups.wedged)
a_root, a_arm, a_meshes = chars.make_idiot()
a_root.location = (0, 0, 0); bpy.context.view_layer.update()
seq = mocap.Sequence(fps=30); seq.add('get_up_from_chair', end=0.8)
res = mocap.apply(a_arm, seq, at=(0, 0), heading=0, plant_feet=False, start_frame=F0)
T = res.T
res.M = hp.upright(T, res.M, res.hips); write(res)
P = mocap.target_fk(T, res.M, res.hips)
f = int(np.argmin(res.hips[:, 2]))
scn.frame_set(F0 + f)
hip = P[f, T.j('Hips')]
jeans = [o for o in a_meshes if o.data.materials and o.data.materials[0].name == 'IdiotJeans']
jp = cu.body_pts(jeans)
near = jp[(jp[:, 2] < hip[2] + 0.02) & (jp[:, 1] > hip[1] - 0.10)]
butt_z = near[:, 2].min(); hw = near[:, 0].max() - near[:, 0].min()
w_b, d_b = hw + 2 * 0.014 + 0.064, 0.44          # beat45 v2 bucket (continuity)
seat_bottom = butt_z - 0.014 - 0.002 - 0.008
top = SW['top']
off = np.array([top.x - hip[0], top.y - 0.02 - hip[1], 0.42 - seat_bottom])
hl = []
for sd in ('Left', 'Right'):
    h0 = P[f, T.j(sd + 'UpLeg')] + off; k0 = P[f, T.j(sd + 'Leg')] + off
    y_wall = top.y - d_b * 0.42
    t = (y_wall - h0[1]) / (k0[1] - h0[1]); p = h0 + t * (k0 - h0)
    v = k0 - h0; hl.append((p[0] - top.x, p[2] - 0.42, math.degrees(math.atan2(-v[1], -v[2]))))
props.BUCKET['h_back'] = 0.32; props.BUCKET['h_front'] = 0.15          # beat45 v2: low rims, leg holes open into the front
seat = props.bucket_seat(color=SW['color'], w=w_b, d=d_b, holes=hl, leg_r=0.13)
props.hang_seat(SW, seat, 0.42)
bpy.context.view_layer.update()
# hold the seated frame for the whole beat
res.M = np.repeat(res.M[f:f + 1], N, 0); res.hips = np.repeat(res.hips[f:f + 1] + off, N, 0)
_Rl = mocap.rot_axis(np.array([1.0, 0, 0]), math.radians(8))      # beat45 v2: sits a little forward (back clears the rim/back chains)
for _k in subtree(T, 'Spine'):
    res.M[:, _k] = _Rl @ res.M[:, _k]
P = mocap.target_fk(T, res.M, res.hips)
Fr = range(N)
chains0 = list(SW['chains'])
jmesh = jeans[0]
# (hands: he grips the front chains until each is cut, then the bucket's side rim - set up below, after the chains)

# ------------------------------------------------------------------ chain / cut geometry
HW = SW.get('hang_half', 0.62)
HANG = {+1: np.array(top) + np.array([HW, 0, 0]), -1: np.array(top) + np.array([-HW, 0, 0])}
EYES = []                                   # (side, eye world at rest, hanger)
for o in chains0:
    tipd = np.array(o.matrix_world.to_3x3() @ Vector((0, 0, -1)))
    e = np.array(o.matrix_world.translation) + tipd * o.dimensions.z
    s = 1 if e[0] > 0 else -1
    EYES.append((s, e + np.array([s * float(arg('--hook', 0.0)), -float(arg('--hookb', 0.0)) if e[1] > 0 else 0.0, 0]), HANG[s]))     # chain hooks stand out from the rim; back ones forward of his jacket hem
ZC = 2.03                                    # cut height (B's chin height on the stool)
def cut_pt(s):
    pts = []
    for ss, e, h in EYES:
        if ss == s:
            t = (h[2] - ZC) / (h[2] - e[2]); pts.append(h + t * (e - h))
    return np.mean(pts, 0)
C = {+1: cut_pt(+1), -1: cut_pt(-1)}
FIRST, SECOND = -1, +1       # B cuts A's side (-X) first, so A can take hold once those chains are gone
SNAP = {FIRST: SQ1[1], SECOND: SQ2[1]}
print('CUT points', {k: np.round(v, 3) for k, v in C.items()}); print('EYES', [(s_, np.round(e_, 3)) for s_, e_, h_ in EYES]); print('SEATBB', np.round(props._world_pts(seat).min(0), 3), np.round(props._world_pts(seat).max(0), 3))


def drop(fr):
    """bucket offset (z, <=0) at frame fr: lowered onto the mulch over LOW"""
    return -(0.42 - GROUND - 0.001) * ramp(fr, *LOW)


TILT, PIVY = float(arg('--tilt', 2)), float(arg('--pivy', 0.19))
def seat_W(fr):
    """bucket world matrix: lowered over LOW; while it lands it tips back a little about
    its back-bottom edge (his legs go out in front, knees up, heels on the mulch)"""
    tl = math.radians(TILT) * ramp(fr, LOW[0] + int(0.45 * (LOW[1] - LOW[0])), LOW[1])
    return (Matrix.Translation((top.x, top.y, 0.42 + drop(fr))) @ Matrix.Translation((0, PIVY, 0))
            @ Matrix.Rotation(-tl, 4, 'X') @ Matrix.Translation((0, -PIVY, 0)))
def seat_D(fr):
    return np.array(seat_W(fr) @ seat_W(F0).inverted())


for o in chains0:
    bpy.data.objects.remove(o, do_unlink=True)
SW['chains'] = []
seat.parent = None; seat.location = (top.x, top.y, 0.42)
for fr in range(F0, F1 + 1):
    seat.matrix_world = seat_W(fr); seat.keyframe_insert('location', frame=fr); seat.keyframe_insert('rotation_euler', frame=fr)
for fc in seat.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'LINEAR'

# ------------------------------------------------------------------ idiot moves with the bucket; legs stretch out on the ground
for i in Fr:
    Dm = seat_D(F0 + i)
    res.hips[i] = Dm[:3, :3] @ res.hips[i] + Dm[:3, 3]
    res.M[i] = Dm[:3, :3] @ res.M[i]
P = mocap.target_fk(T, res.M, res.hips)
ank0 = {sd: P[0, T.j(sd + 'Foot')][2] for sd in ('Left', 'Right')}
for i in Fr:
    _thr = math.radians(float(arg('--thigh', 10))) * ramp(F0 + i, LOW[0] + 6, LOW[1])     # thighs lift a little as he lands (room in the wide leg holes)
    if _thr > 0:
        Pq = mocap.target_fk(T, res.M[i:i + 1], res.hips[i:i + 1])[0]
        for sd in ('Left', 'Right'):
            Rk = mocap.rot_axis(seat_D(F0 + i)[:3, :3] @ np.array([1.0, 0, 0]), -_thr)
            for k in subtree(T, sd + 'UpLeg'):
                res.M[i, k] = Rk @ res.M[i, k]
    Pi = mocap.target_fk(T, res.M[i:i + 1], res.hips[i:i + 1])[0]
    for sd in ('Left', 'Right'):
        K = Pi[T.j(sd + 'Leg')]; A_ = Pi[T.j(sd + 'Foot')]; H_ = Pi[T.j(sd + 'UpLeg')]
        s = A_ - K; ax = np.cross(s, [0, -1.0, 0]); ax /= np.linalg.norm(ax)
        best = 0.0
        for deg in np.arange(0, 100, 0.5):
            Rk = mocap.rot_axis(ax, math.radians(deg)); s2 = Rk @ s
            th = (K - H_) / np.linalg.norm(K - H_)
            if math.degrees(math.acos(np.clip(th @ (s2 / np.linalg.norm(s2)), -1, 1))) < 16:   # knee nearly straight: stop
                break
            best = deg
            if K[2] + s2[2] >= ank0[sd] + 0.022:     # soles just clear the mulch
                break
        Rk = mocap.rot_axis(ax, math.radians(best))
        for k in subtree(T, sd + 'Leg'):
            res.M[i, k] = Rk @ res.M[i, k]


# head: looks up at the cutter (first the +X chains, then the -X chains), down at the end
def head_yaw(res, i, ang):
    for b, share in (('Neck', 0.4), ('Head', 0.6)):
        Rk = mocap.rot_axis(np.array([0, 0, 1.0]), ang * share)
        for k in subtree(res.T, b):
            res.M[i, k] = Rk @ res.M[i, k]
for i in Fr:
    fr = F0 + i
    yaw = -32 * ramp(fr, F0 + 1, F(16.05)) + 64 * ramp(fr, AIM[0] + 2, AIM[1] + 2) - 32 * ramp(fr, LOW[0], LOW[0] + 12)
    tilt = 26 * ramp(fr, F0 + 1, F(16.05)) - 30 * ramp(fr, LOW[0] - 2, LOW[0] + 14)
    pass                                       # head aim: see aim_head below (eyes on the cutter)
write(res)
I_res = res
a_root.location = (0, 0, 0)

# soap gel on his hair (blobs ride on the head bone)
scn.frame_set(F0)
hairm = [o for o in a_meshes if o.data.materials and 'Hair' in o.data.materials[0].name]
crown = Vector(tuple(cu.crown(hairm)))
gel = cu.soap(crown + Vector((-0.02, -0.03, 0.10)), hairm)
bpy.data.objects.remove(gel[0], do_unlink=True); gel = gel[1:]
hb = T.bnames[T.j('Head')]
for o in gel:
    mw = o.matrix_world.copy(); o.parent = a_arm; o.parent_type = 'BONE'; o.parent_bone = hb
    bpy.context.view_layer.update(); o.matrix_world = mw

# ================================================================== bolt cutter (split into jaws / handles / head)
bc_root, bc_ms = props.bolt_cutter()
bc = bc_ms[0]; bpy.context.view_layer.update()
comp = np.array(props._components(bc.data)); co = np.array([v.co for v in bc.data.vertices])
groups = {}
for c in set(comp.tolist()):
    p = co[comp == c]; mn, mx = p.min(0), p.max(0); cx = p[:, 0].mean()
    if mn[2] < -0.05:
        g = 'hR' if cx > 0 else 'hL'             # handles (local +X / -X)
    elif mn[2] > 0.11 and mx[2] > 0.28:
        g = 'jR' if cx > 0.002 else 'jL'         # jaws
    else:
        g = 'head'
    groups.setdefault(g, []).append(c)
import bmesh
PIV = {'hR': Vector((0.028, 0, 0.11)), 'hL': Vector((-0.032, 0, 0.11)), 'jR': Vector((0.03, 0, 0.13)), 'jL': Vector((-0.03, 0, 0.13)), 'head': Vector((0, 0, 0))}
CUT = bpy.data.objects.new('BoltCutter', None); scn.collection.objects.link(CUT)
parts = {}
for g, cs in groups.items():
    me = bc.data.copy(); ob = bpy.data.objects.new('BC_' + g, me); scn.collection.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    keep = set(np.nonzero(np.isin(comp, cs))[0].tolist())
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context='VERTS')
    bm.to_mesh(me); bm.free()
    me.transform(Matrix.Translation(-PIV[g]))
    ob.parent = CUT; ob.location = PIV[g]
    parts[g] = ob
bpy.data.objects.remove(bc, do_unlink=True); bpy.data.objects.remove(bc_root, do_unlink=True)
J_LOC = np.array([0.002, -0.004, 0.285])            # where the chain sits in the jaws (cutter local)
G_LOC = {'hR': np.array([0.050, -0.003, -0.43]), 'hL': np.array([-0.065, -0.003, -0.43])}   # near the handle ends


def open_amt(fr):
    """0 = closed, 1 = fully open (handles wide, jaws open)"""
    def sq(a, b):
        return 1 - 0.55 * ramp(fr, a, b - 1)          # squeeze closes the jaws onto the link
    if fr < SQ1[0]:
        return 1.0
    if fr < SQ1[1]:
        return sq(*SQ1)
    if fr < AIM[0]:
        return 0.0 + 0.05 * ramp(fr, SQ1[1], AIM[0])   # snapped shut, relax a touch
    if fr < SQ2[0]:
        return 0.05 + 0.95 * ramp(fr, AIM[1] - 8, AIM[1])        # handles stay shut while carried across, open just before the next bite
    if fr < SQ2[1]:
        return sq(*SQ2)
    return 0.0


B_AT = np.array([0.0, float(arg('--by', 0.72))])
STOOL_TOP = 0.442


def cutter_pose(fr):
    """world matrix of the cutter: jaws on the cut point, handles toward B's chest"""
    if fr < AIM[0]:
        s = 1.0; Jw = C[FIRST]
    elif fr < AIM[1]:
        u = ramp(fr, *AIM); Jw = C[FIRST] * (1 - u) + C[SECOND] * u
        Jw = Jw + np.array([0, 0.06, -float(arg('--carry', 0.40))]) * math.sin(math.pi * u)      # carried across low and level (jaws forward), clear of the chains
    else:
        Jw = C[SECOND]
    hc = HC.get(fr, np.array([B_AT[0], B_AT[1] - 0.42, STOOL_TOP + 1.26]))      # hands in front of his (turned) chest
    D = Jw - hc; D /= np.linalg.norm(D)
    X = np.cross(D, [0, 0, 1.0]); X /= np.linalg.norm(X)
    Y = np.cross(D, X)
    R = np.stack([X, Y, D], 1)
    if True:
        squeeze = 0.0
        for k, (a, b) in ((1, SQ1), (2, SQ2)):
            if a <= fr <= b + 3:
                squeeze = math.sin(math.pi * min(1, (fr - a) / (b - a + 3))) * 0.012      # body leans in: cutter pushed forward a touch
    o = Jw - R @ J_LOC + D * squeeze * 0
    return Matrix(((R[0, 0], R[0, 1], R[0, 2], o[0]), (R[1, 0], R[1, 1], R[1, 2], o[1]), (R[2, 0], R[2, 1], R[2, 2], o[2]), (0, 0, 0, 1)))


HC = {}                      # per-frame hand centre from B's posed chest (filled once B is posed)
H_OPEN, J_OPEN = 9.0, 4.5             # degrees per side when fully open
def part_angles(fr):
    u = open_amt(fr)
    return {'hR': -H_OPEN * u, 'hL': H_OPEN * u, 'jR': -J_OPEN * u * 0 + J_OPEN * u, 'jL': -J_OPEN * u, 'head': 0.0}


def set_cutter(fr):
    CUT.matrix_world = cutter_pose(fr)
    for g, ang in part_angles(fr).items():
        parts[g].rotation_euler = (0, math.radians(ang), 0)
    bpy.context.view_layer.update()


def key_cutter():
    for fr in range(F0, F1 + 1):
        set_cutter(fr)
        CUT.keyframe_insert('location', frame=fr); CUT.keyframe_insert('rotation_euler', frame=fr)
        for g, ob in parts.items():
            ob.keyframe_insert('rotation_euler', frame=fr)
    for ob in [CUT] + list(parts.values()):
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
key_cutter()


def JAW(fr):
    set_cutter(fr); return (np.array(CUT.matrix_world) @ np.r_[J_LOC, 1])[:3]
RIM_MID = np.array([-0.12, -0.20, 0.62])           # A's eyes: the bucket's -X bottom edge he supports (moves with it)
def RIM(fr):
    Dm = seat_D(fr); return Dm[:3, :3] @ RIM_MID + Dm[:3, 3]
def TGT_WORK(fr):                               # the firefighters' work: the jaws, then the bucket going down
    u = ramp(fr, LOW[0], LOW[1]); return JAW(fr) * (1 - u) + RIM(fr) * u
def TGT_IDIOT(fr):                              # the cutter above him, then firefighter A easing him down
    u = ramp(fr, LOW[0], LOW[0] + 12); return JAW(fr) * (1 - u) + np.array([-0.48, -0.70, 1.0]) * u
I_res.M = hp.aim_head(T, I_res.M, I_res.hips, np.array([TGT_IDIOT(F0 + i) for i in Fr]))
write(I_res)


def handle_world(g, fr):
    set_cutter(fr)
    return np.array(parts[g].matrix_world)


# check jaw orientation: the jaw's open gap must straddle the chain at the cut height
set_cutter(F0)
print('JAW world', np.round(np.array(CUT.matrix_world) @ np.r_[J_LOC, 1], 3)[:3], 'C first', np.round(C[FIRST], 3))

# ================================================================== firefighter B on the stool
stool, stool_ms = props.step_stool()
stool.location = (B_AT[0], B_AT[1], 0); bpy.context.view_layer.update()
b_root, b_arm, b_meshes = chars.make_firefighter(1)
b_root.location = (B_AT[0], B_AT[1], STOOL_TOP); bpy.context.view_layer.update()
seqb = mocap.Sequence(FPS); seqb.add('idle_still', start=0.5, end=None)
rb = mocap.apply(b_arm, seqb, at=tuple(B_AT), heading=0, floor_z=STOOL_TOP, start_frame=F0)
rb.M = rb.M[:N].copy(); rb.hips = rb.hips[:N].copy()
if len(rb.M) < N:
    rb.M = np.concatenate([rb.M, np.repeat(rb.M[-1:], N - len(rb.M), 0)]); rb.hips = np.concatenate([rb.hips, np.repeat(rb.hips[-1:], N - len(rb.hips), 0)])
rb.M = hp.upright(rb.T, rb.M, rb.hips)
TB = rb.T
# body leans into each squeeze (from the hips: spine pitches forward ~8 deg), eyes on the jaws
def lean(res, i, deg):
    Pp = mocap.target_fk(res.T, res.M[i:i + 1], res.hips[i:i + 1])[0]
    l = Pp[res.T.j('LeftUpLeg')] - Pp[res.T.j('RightUpLeg')]; l[2] = 0; l /= np.linalg.norm(l)
    Rk = mocap.rot_axis(l, math.radians(deg))
    for k in subtree(res.T, 'Spine'):
        res.M[i, k] = Rk @ res.M[i, k]
for i in Fr:
    fr = F0 + i
    lv = 0
    for a, b in (SQ1, SQ2):
        lv += 7 * (ramp(fr, a - 3, a + 4) - ramp(fr, b + 1, b + 9))
    lean(rb, i, lv)
    Pq = mocap.target_fk(TB, rb.M[i:i + 1], rb.hips[i:i + 1])[0]
    _l = Pq[TB.j('LeftUpLeg')] - Pq[TB.j('RightUpLeg')]; _f = np.cross(_l, [0, 0, 1.0]); _f[2] = 0; _f /= np.linalg.norm(_f)
    _d = JAW(fr) - Pq[TB.j('Spine2')]; _d[2] = 0; _d /= np.linalg.norm(_d)
    tw = float(np.clip(math.atan2(np.cross(_f, _d)[2], _f @ _d) * float(arg('--btwk', 0.85)), -math.radians(38), math.radians(38)))   # upper body turns toward the chain being cut
    if i % 20 == 0: print('  B twist deg', fr, round(math.degrees(tw), 1))
    for b_, sh_ in (('Spine', 0.35), ('Spine1', 0.35), ('Spine2', 0.30)):
        Rk = mocap.rot_axis(np.array([0, 0, 1.0]), tw * sh_)
        for k in subtree(TB, b_):
            rb.M[i, k] = Rk @ rb.M[i, k]
_PB = mocap.target_fk(TB, rb.M, rb.hips)
for i in Fr:                                  # the cutter's handles sit in front of his chest as he turns
    ch = _PB[i, TB.j('Spine2')]; l_ = _PB[i, TB.j('LeftArm')] - _PB[i, TB.j('RightArm')]
    f_ = np.cross(l_, [0, 0, 1.0]); f_[2] = 0; f_ /= np.linalg.norm(f_)
    _u = ramp(F0 + i, *AIM)
    HC[F0 + i] = ch + f_ * (float(arg('--hcf', 0.30)) - 0.12 * ramp(F0 + i, AIM[0], AIM[1]) - 0.06 * math.sin(math.pi * _u)) + np.array([0, 0, float(arg('--hcz', -0.10))])   # pulled in a little while carried across
_hc = np.array([HC[F0 + i] for i in Fr]); _hc = np.array([_hc[max(0, i - 3):i + 4].mean(0) for i in Fr])   # smooth
for i in Fr:
    HC[F0 + i] = _hc[i]
key_cutter()
rb.M = hp.aim_head(TB, rb.M, rb.hips, np.array([JAW(F0 + i) for i in Fr]))     # eyes on the jaws
write(rb)


GRIPS = []      # (character key, side, held object) for the per-frame mesh gap check
GRIP_CLR = 0.003
def refine_grips(res, passes=3, target=0.002):
    """closed loop on the POSED mesh: per frame, measure the hand's real gap to the
    held object and move the wrist along the push normal until it is ~1.5 mm"""
    T_ = res.T
    for ps in range(passes):
        write(res)
        for G in [g for g in GRIPS if g['res'] is res]:
            sd = G['side']; sets = hp._finger_vertex_sets(mocap.body_meshes(T_.arm), sd)
            idx = [(o, sum(v.values(), [])) for o, v in sets]
            gaps = []
            for i in range(G['start'], G['end']):
                scn.frame_set(F0 + i); tr = hp._bvh(G['obj'])
                gp = min(hp._depth(*tr, hp._eval_verts(o, ix)) for o, ix in idx if ix)
                n = G['push'][i] / np.linalg.norm(G['push'][i])
                if abs(gp) < 0.015:
                    G['tg'][i] = G['tg'][i] - n * float(np.clip(gp - target, -0.01, 0.01))
                gaps.append(gp)
            keep = res.M[:G['start']].copy(); keep_end = res.M[G['end']:].copy()
            _h0 = hp.hand_pos(T_, res.M, res.hips, sd)
            res.M = hp.reach(T_, res.M, res.hips, sd, G['tg'], pole=G['pole'])
            _h1 = hp.hand_pos(T_, res.M, res.hips, sd)
            print('   dbg moved mm', np.round(np.linalg.norm(_h1 - _h0, axis=1)[::10] * 1000, 1), 'miss mm', np.round(np.linalg.norm(_h1 - G['tg'], axis=1)[::10] * 1000, 1))
            res.M[:G['start']] = keep; res.M[G['end']:] = keep_end
            print('  refine', T_.arm.name, sd, 'pass', ps, 'gap mm min/max', round(min(gaps) * 1000, 1), round(max(gaps) * 1000, 1))
    write(res)


def hold_rigid(res, side, frames_world, ref_i, obj_for_fit, push, pole_off, fwd, palm, wrist0, start_i=0, end_i=None, open_deg=0.0):
    """start_i > 0: the hand reaches in over the 10 frames before start_i (base mocap arm before that)"""
    M0 = res.M.copy()
    """fit the hand on the object at ref frame, then carry it rigidly with the
    object's per-frame world matrix (frames_world[i] = 4x4)."""
    T_ = res.T
    Pp = mocap.target_fk(T_, res.M, res.hips)
    sh = Pp[:, T_.j(side + 'Arm')]
    pole = sh + pole_off
    tg = np.repeat(np.asarray(wrist0, float)[None], len(res.M), 0)
    res.M = hp.reach(T_, res.M, res.hips, side, tg, pole=pole)
    res.M = hp.set_hand(T_, res.M, side, range(len(res.M)), fwd, palm)
    _hp = hp.hand_pos(T_, res.M, res.hips, side)[ref_i]
    print('  reach miss', side, round(float(np.linalg.norm(_hp - wrist0)), 3), 'shoulder->target', round(float(np.linalg.norm(Pp[ref_i, T_.j(side + 'Arm')] - wrist0)), 3))
    one = type('R', (), {})(); one.T = T_; one.M = res.M[ref_i:ref_i + 1].copy(); one.hips = res.hips[ref_i:ref_i + 1].copy(); one.action = res.action
    w1 = lambda: hp.write_exact(one, F0 + ref_i)
    w1()
    _sets0 = hp._finger_vertex_sets(mocap.body_meshes(T_.arm), side); _tr0 = hp._bvh(obj_for_fit)
    def _gap0():
        bpy.context.scene.frame_set(F0 + ref_i)
        return min(hp._depth(*_tr0, hp._eval_verts(o, sum(v.values(), []))) for o, v in _sets0 if sum(v.values(), []))
    base = one.M.copy(); best = None
    for k_try, mt in enumerate((0.0, 0.004, -0.004, 0.008)):
        one.M = base.copy()
        if mt:
            Pq = mocap.target_fk(T_, one.M, one.hips)[0]
            one.M = hp.reach(T_, one.M, one.hips, side, Pq[T_.j(side + 'Hand')] - np.asarray(push, float) / np.linalg.norm(push) * mt, pole=pole[ref_i:ref_i + 1])
        w1()
        d = hp.fit_hold(T_, one, side, obj_for_fit, push, F0 + ref_i, w1, clearance=0.0035, curl_fingers=False)
        hp.grip_joints(T_, one, side, obj_for_fit, F0 + ref_i, w1, clearance=GRIP_CLR)
        d = _gap0()
        print('   try', k_try, side, round(float(d), 4))
        if best is None or abs(d - 0.002) < abs(best[0] - 0.002):
            best = (d, one.M.copy())
        if -0.0005 <= d <= 0.006:
            break
    d = best[0]; one.M = best[1]; w1()
    sets = hp._finger_vertex_sets(mocap.body_meshes(T_.arm), side); tr = hp._bvh(obj_for_fit)
    def _gap():
        bpy.context.scene.frame_set(F0 + ref_i)
        return min(hp._depth(*tr, hp._eval_verts(o, sum(v.values(), []))) for o, v in sets if sum(v.values(), []))
    if d > 0.02 or d < -0.002:                     # solver flipped the elbow: slide the hand onto the surface ourselves
        one.M = base.copy(); w1(); pdir = np.asarray(push, float) / np.linalg.norm(push)
        for _ in range(14):
            g_ = _gap()
            if abs(g_ - 0.002) < 0.0008:
                break
            Pq = mocap.target_fk(T_, one.M, one.hips)[0]
            one.M = hp.reach(T_, one.M, one.hips, side, Pq[T_.j(side + 'Hand')] - pdir * (g_ - 0.002), pole=pole[ref_i:ref_i + 1]); w1()
        hp.grip_joints(T_, one, side, obj_for_fit, F0 + ref_i, w1, clearance=GRIP_CLR); d = _gap()
        print('   fallback fit', side, round(float(d), 4))
    # fingers that ended inside the object: open them a few degrees at a time until they only touch
    for _ in range(12):
        if d >= 0.0005:
            break
        for fg in hp.FINGERS:
            for k in range(3):
                one.M = hp._curl_one(T_, one.M, side, 0, fg, k, -3.0)
        w1(); d = _gap()
    if open_deg:                                  # a resting (steadying) hand: fingers only lightly curled
        for fg in hp.FINGERS:
            for k in range(3):
                one.M = hp._curl_one(T_, one.M, side, 0, fg, k, -open_deg / 3)
        w1(); d = _gap()
    print('   uncurl ->', side, round(float(d), 4))
    P1 = mocap.target_fk(T_, one.M, one.hips)[0]
    h = T_.j(side + 'Hand')
    Wr = np.linalg.inv(frames_world[ref_i])
    loc = Wr[:3, :3] @ P1[h] + Wr[:3, 3]
    tg = np.array([fw[:3, :3] @ loc + fw[:3, 3] for fw in frames_world])
    _arm = np.linalg.norm(T_.H[T_.j(side + 'ForeArm')] - T_.H[T_.j(side + 'Arm')]) + np.linalg.norm(T_.H[T_.j(side + 'Hand')] - T_.H[T_.j(side + 'ForeArm')])
    print('   reachdist', side, 'arm', round(float(_arm), 3), 'shoulder->target @', [(F0 + i, round(float(np.linalg.norm(tg[i] - Pp[i, T_.j(side + 'Arm')])), 3)) for i in range(6, N, 14)])
    res.M = hp.reach(T_, res.M, res.hips, side, tg, pole=pole)
    for i in range(len(res.M)):
        Rd = frames_world[i][:3, :3] @ frames_world[ref_i][:3, :3].T
        for k in hp._subtree(T_, h):
            res.M[i, k] = Rd @ one.M[0, k]
    end_i = N if end_i is None else end_i
    GRIPS.append(dict(res=res, side=side, obj=obj_for_fit, start=start_i, end=end_i, tg=tg, pole=pole,
                      push=np.array([fw[:3, :3] @ frames_world[ref_i][:3, :3].T @ np.asarray(push, float) for fw in frames_world]),
                      M0=M0))
    if start_i > 0:
        for i in range(start_i):
            w = float(ease((i - (start_i - 10)) / 10.0))
            for k in hp._subtree(T_, T_.j(side + 'Shoulder')):
                res.M[i, k] = M0[i, k] if w <= 0 else mocap.slerp_mats(M0[i:i + 1, k], res.M[i:i + 1, k], np.array([[w]]))[0]
    if end_i < N:                                # lets go: the arm eases back to his own pose
        for i in range(end_i, N):
            w = float(ease((i - end_i) / 10.0))
            for k in hp._subtree(T_, T_.j(side + 'Shoulder')):
                res.M[i, k] = mocap.slerp_mats(res.M[i:i + 1, k], M0[i:i + 1, k], np.array([[w]]))[0]
    return float(d)


REF_B = SQ1[0] - F0
for g in ('hR', 'hL'):
    Wf = [handle_world(g, F0 + i) for i in Fr]
    Pp = mocap.target_fk(TB, rb.M, rb.hips)[REF_B]
    gw = Wf[REF_B][:3, :3] @ (G_LOC[g] - np.array(PIV[g])) + Wf[REF_B][:3, 3]     # part mesh is stored relative to its pivot
    side = 'Right' if g == 'hR' else 'Left'          # B faces -Y; cutter local +X points to world -X (his right)
    print('  B', g, side, 'grip', np.round(gw, 2), 'shoulders R/L', np.round(Pp[TB.j('RightArm')], 2), np.round(Pp[TB.j('LeftArm')], 2), 'hips', np.round(rb.hips[REF_B], 2))
    X = Wf[REF_B][:3, 0]; Y = Wf[REF_B][:3, 1]; Z = Wf[REF_B][:3, 2]
    out = X if g == 'hR' else -X                      # outward from the cutter centre line
    # OVERHAND grip (how bolt cutters are held): knuckles up, the handle runs ACROSS the palm,
    # fingers wrap under it; the forearm comes from the elbow (out/down/back) in line with the hand
    elbow = Pp[TB.j(side + 'Arm')] + np.array([0, 0, -0.27]) + out * 0.10
    fwd = gw - elbow; fwd -= Z * (fwd @ Z); fwd /= np.linalg.norm(fwd)
    palm = np.cross(fwd, Z); palm = palm if palm @ Y < 0 else -palm          # palm faces down onto the handle
    wrist0 = gw - palm * 0.028 - fwd * 0.055
    d = hold_rigid(rb, side, Wf, REF_B, parts[g], -palm, out * 0.5 + np.array([0, 0.25, -0.35]), fwd, palm, wrist0)
    print('B grip', g, side, round(d, 4))
refine_grips(rb)

# ================================================================== firefighter A holds the bucket's +X side rim
seat_w = []
for fr in range(F0, F1 + 1):
    seat_w.append(np.array(seat_W(fr)))
scn.frame_set(F0); bpy.context.view_layer.update()
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get(); st = BVHTree.FromObject(seat.evaluated_get(dg), dg)
smw = seat.matrix_world.copy(); smi = smw.inverted()
def ray(p, d):
    h = st.ray_cast(smi @ Vector(p), (smi.to_3x3() @ Vector(d)).normalized())
    return None if h[0] is None else np.array(smw @ h[0])
rims = []
for y in (float(arg('--ry', -0.005)),):          # mid side wall, ~11 cm from each chain hook
    hits = [(z, ray((-0.8, y, z), (1, 0, 0))) for z in np.arange(0.45, 1.0, 0.005)]
    hits = [(z, h) for z, h in hits if h is not None]
    zt = max(z for z, h in hits); hx = [h for z, h in hits if z <= zt - 0.02][-1]
    hz = np.array([hx[0] + 0.007, y, zt])
    rims.append((y, hz, hx))
    print('RIM', y, np.round(hz, 3), np.round(hx, 3))
A_AT = np.array([float(arg('--ax', -0.54)), float(arg('--ay', -0.76))])        # kneels at the FRONT-LEFT corner, outside the chains
A_DIR = np.array([0.0, -0.10]) - A_AT; A_DIR /= np.linalg.norm(A_DIR)
f_root, f_arm, f_meshes = chars.make_firefighter(0)
f_root.location = (A_AT[0], A_AT[1], 0); bpy.context.view_layer.update()
seqa = mocap.Sequence(FPS)
seqa.add('kneel', start=1.9, end=3.9, speed=0.72)        # A kneels on one knee at the bucket's front corner
ra = mocap.apply(f_arm, seqa, at=tuple(A_AT), heading=math.degrees(math.atan2(A_DIR[0], -A_DIR[1])), start_frame=F0)
_P = mocap.target_fk(ra.T, ra.M, ra.hips); _l = _P[:, ra.T.j('LeftUpLeg')] - _P[:, ra.T.j('RightUpLeg')]
print('A facing deg (0=+X)', np.round(np.degrees(np.arctan2(*(np.cross(_l, [0, 0, 1.0])[:, [1, 0]].T)))[::10], 0))
if len(ra.M) < N:
    ra.M = np.concatenate([ra.M, np.repeat(ra.M[-1:], N - len(ra.M), 0)]); ra.hips = np.concatenate([ra.hips, np.repeat(ra.hips[-1:], N - len(ra.hips), 0)])
ra.M = ra.M[:N].copy(); ra.hips = ra.hips[:N].copy()
ra.M = hp.upright(ra.T, ra.M, ra.hips)
TA = ra.T
for i in Fr:                               # bends forward from the hips as he eases the bucket down
    lean(ra, i, float(arg('--abase', 8)) + float(arg('--alean', 0)) * ramp(F0 + i, LOW[0], LOW[1] - 1))   # leans further in while lowering
_PA = mocap.target_fk(TA, ra.M, ra.hips)
_ank = {sd: _PA[:, TA.j(sd + 'Foot')].copy() for sd in ('Left', 'Right')}
_sh = np.array([[*(A_DIR * float(arg('--afwd', 0.0)) * ramp(F0 + i, LOW[0], LOW[1])), 0] for i in Fr])
ra.hips = ra.hips + _sh
for sd in ('Left', 'Right'):
    ra.M = mocap.leg_ik(TA, ra.M, ra.hips, sd, _ank[sd])
ra.M = hp.aim_head(TA, ra.M, ra.hips, np.array([RIM(F0 + i) for i in Fr]))     # eyes on the bucket he holds
ra.frames = (F0, F1); write(ra)
print('A fix_floor lift', round(mocap.fix_floor(f_arm, ra), 4)); print('A write_exact err', write(ra))
# A steadies the swing from the front-left corner: left hand flat on the outside of the front wall at
# the corner (just under the rim), right hand on top of the idiot's right knee (intended touch)
A_END = F(float(arg('--arel', 15.75))) - F0
jeans_o = jeans[0]
_AK = int(arg('--akst', 6))                      # A's knee hold settles at this frame (after the beat 8-9 end-pose blend)
scn.frame_set(F0 + _AK); bpy.context.view_layer.update()
_dg = bpy.context.evaluated_depsgraph_get(); _je = jeans_o.evaluated_get(_dg); _jt = BVHTree.FromObject(_je, _dg); _jm = _je.matrix_world.copy(); _ji = _jm.inverted()
_P0 = mocap.target_fk(I_res.T, I_res.M[_AK:_AK + 1], I_res.hips[_AK:_AK + 1])[0]
kn = _P0[I_res.T.j('RightLeg')] * 0.8 + _P0[I_res.T.j('RightUpLeg')] * 0.2
hh = _jt.ray_cast(_ji @ Vector(tuple(kn + np.array([0, 0, 0.3]))), (_ji.to_3x3() @ Vector((0, 0, -1))).normalized())
ktop = np.array(_jm @ hh[0]); print('KNEE top', np.round(ktop, 3))
palm = np.array([0, 0, -1.0]); fwd = np.array([0.35, 0.25, -0.2]); fwd /= np.linalg.norm(fwd)
d = hold_rigid(ra, 'Right', seat_w, int(arg('--akst', 6)), jeans_o, (0, 0, 1), np.array([0.25, -0.35, -0.3]), fwd, palm, ktop + np.array([0, 0, 0.03]) - fwd * 0.06, start_i=int(arg('--akst', 6)), end_i=A_END)   # reaches in onto his knee as the beat starts
print('A grip (knee)', round(d, 4))
refine_grips(ra)

IDT = {}
# ================================================================== the idiot's hands
# he grips the two FRONT chains (closeups.wedged recipe: hand inside the chain, palm on it, fingers
# wrapping round it) until that chain is cut, then lets go and holds the bucket's side rim
I_ID = np.eye(4)
Pi0 = mocap.target_fk(T, I_res.M[:1], I_res.hips[:1])[0]
hipc = Pi0[T.j('Hips')]
for sd, s_ in (('Right', -1), ('Left', +1)):                 # he faces -Y: his right hand is on the -X side
    e0, h0 = [(e, h) for ss, e, h in EYES if ss == s_ and e[1] < 0][0]
    g = h0 + (e0 - h0) * ((h0[2] - 1.02) / (h0[2] - e0[2]))
    tmp = props.chain(Vector(tuple(h0)), Vector(tuple(e0)), name='TmpGripChain')
    out = np.array([float(s_), 0, 0]); fwd_h = np.array([0.0, -1.0, 0.0])
    wrist = g - out * 0.022 - fwd_h * 0.085
    sh = Pi0[T.j(sd + 'Arm')]
    rel = F(float(arg('--let', 14.05))) - F0               # lets go early (beat 8-9 ends with his fists on the chains)
    if '--thighonly' in args:
        rel = -12                                   # variant: hands on his thighs the whole beat (no chain grip)
    else:
      d = hold_rigid(I_res, sd, [I_ID] * N, 0, tmp, -out, out * float(arg('--epoL', 0.65) if sd == 'Left' else arg('--epo', 0.40)) + np.array([0, -float(arg('--epf', 0.05)), -0.55]), fwd_h, out, wrist, end_i=rel + 1)   # elbows out: forearms clear of his jacket
      print('IDIOT chain grip', sd, round(d, 4))
    tmp.hide_render = True                                     # fitting helper only - never rendered (kept for the grip check)
    if '--thighonly' not in args:
        GRIPS[-1]['obj_line'] = (h0, e0); GRIPS[-1]['obj'] = tmp
    # after he lets go: that hand rests flat on top of his thigh (the v2 bucket's rim lies under his jacket hem)
    _ul = T.j(sd + 'UpLeg'); _lg = T.j(sd + 'Leg')
    _PI = mocap.target_fk(T, I_res.M, I_res.hips)
    THW = []
    for i in range(N):                                   # thigh frame per frame (moves with the bucket and the landing lift)
        m4 = np.eye(4); m4[:3, :3] = I_res.M[i, _ul] @ T.R[_ul].T; m4[:3, 3] = _PI[i, _ul]; THW.append(m4)
    ri_ = rel + 12
    q = _PI[ri_, _ul] + float(arg('--thp', 0.75)) * (_PI[ri_, _lg] - _PI[ri_, _ul])
    scn.frame_set(F0 + ri_); bpy.context.view_layer.update()
    _dg2 = bpy.context.evaluated_depsgraph_get(); _je2 = jmesh.evaluated_get(_dg2); _jt2 = BVHTree.FromObject(_je2, _dg2); _jm2 = _je2.matrix_world.copy(); _ji2 = _jm2.inverted()
    hh2 = _jt2.ray_cast(_ji2 @ Vector(tuple(q + np.array([0, 0, 0.3]))), (_ji2.to_3x3() @ Vector((0, 0, -1))).normalized())
    rim = np.array(_jm2 @ hh2[0])
    dirn = (_PI[ri_, _lg] - _PI[ri_, _ul]); dirn /= np.linalg.norm(dirn)
    fwd_r = dirn + np.array([0, 0, -0.25]); fwd_r /= np.linalg.norm(fwd_r)
    d = hold_rigid(I_res, sd, THW, ri_, jmesh, (0, 0, 1), np.array([s_ * float(arg('--eprL', 0.70) if sd == 'Left' else arg('--epr', 0.50)), float(arg('--epy', -0.25)), -0.35]), fwd_r, np.array([0, 0, -1.0]),
                   rim + np.array([0, 0, 0.03]) - fwd_r * 0.07, start_i=ri_)
    print('IDIOT thigh rest', sd, round(d, 4), 'at', np.round(rim, 3))
    if '--thighonly' not in args:
        IDT[sd] = (rel, out, GRIPS[-2], GRIPS[-1])
refine_grips(I_res)
# let-go: (A) fingers open in place, (B) the hand slides INWARD off the chain, (C) down onto the thigh,
# turning palm-down only in (C) - nothing is dragged or rotated through the chain
for sd, (rel, out, gc, gr) in IDT.items():
    a_, b_ = rel, min(N, rel + 13)
    h_ = T.j(sd + 'Hand'); sub = hp._subtree(T, h_); fing = [k for k in sub if k != h_]
    p0 = np.array(gc['tg'][max(0, rel - 1)]); pin = p0 - out * float(arg('--pin', 0.10)) + np.array([0, -0.04, -float(arg('--pdn', 0.16))])
    Rc = I_res.M[max(0, rel - 1)].copy(); Rr = I_res.M[min(N - 1, rel + 13)].copy()
    tg = hp.hand_pos(T, I_res.M, I_res.hips, sd).copy(); _pl = []
    W = [(i, float(ease((i - a_ + 1) / (b_ - a_ + 1)))) for i in range(a_, b_)]
    for i, w in W:
        if w < 0.5:                            # palm moves away from the chain while the fingers open
            tg[i] = p0 + (pin - p0) * float(ease(w / 0.5))
        else:
            tg[i] = pin + (np.array(gr['tg'][i]) - pin) * float(ease((w - 0.5) / 0.5))
        _shp = mocap.target_fk(T, I_res.M[i:i + 1], I_res.hips[i:i + 1])[0][T.j(sd + 'Arm')]
        fpole = _shp + out * (float(arg('--tfoL', 0.8)) if sd == 'Left' else 0.5) + np.array([0, -float(arg('--tfw', 0.40)), -0.45])     # elbow swings FORWARD first (away from the back chain)
        a1 = float(ease(min(1.0, w / 0.3))); wp = float(ease(max(0.0, (w - 0.5) / 0.5)))
        p1_ = np.array(gc['pole'][i]) * (1 - a1) + fpole * a1
        _pl.append(p1_ * (1 - wp) + np.array(gr['pole'][i]) * wp)
    _sk = T.j(sd + 'Shoulder')
    if _sk is not None:                       # collarbone eases from the grip pose to the rest pose (no snap back)
        for i, w in W:
            Rs = mocap.slerp_mats(Rc[_sk:_sk + 1], Rr[_sk:_sk + 1], np.array([[w]]))[0]
            dR = Rs @ I_res.M[i, _sk].T
            for k in hp._subtree(T, _sk):
                I_res.M[i, k] = dR @ I_res.M[i, k]
    I_res.M[a_:b_] = hp.reach(T, I_res.M[a_:b_], I_res.hips[a_:b_], sd, tg[a_:b_], pole=np.array(_pl))
    for i, w in W:
        wf = float(ease(w / 0.25)); wr = float(ease(max(0.0, (w - 0.5) / 0.5)))
        Rh = mocap.slerp_mats(Rc[h_:h_ + 1], Rr[h_:h_ + 1], np.array([[wr]]))[0]
        I_res.M[i, h_] = Rh
        for k in fing:                       # finger pose in hand space: curled (grip) -> open (rest)
            lc = Rc[h_].T @ Rc[k]; lr = Rr[h_].T @ Rr[k]
            I_res.M[i, k] = Rh @ mocap.slerp_mats(lc[None], lr[None], np.array([[wf]]))[0]
# continuity: frame 421 = beat 8-9's exact last pose (their npz), blended into this beat's pose over 6 frames
_EP = os.path.join(REPO, 'swing_short/parts/beat89_end_pose.npz')
if os.path.exists(_EP) and '--noendpose' not in args:
    _z = np.load(_EP, allow_pickle=True); _bn = list(_z['bone_names'])
    _map = [(_bn.index(n), T.bnames.index(n)) for n in _bn if n in T.bnames]
    M89 = I_res.M[0].copy()
    for a_i, b_i in _map:
        M89[b_i] = _z['M'][a_i]
    H89 = np.asarray(_z['hips'], float).reshape(3)
    NB = int(arg('--eblend', 6))
    for i in range(min(NB, N)):
        w = float(ease(i / NB))
        I_res.M[i] = np.array([mocap.slerp_mats(M89[k:k + 1], I_res.M[i, k:k + 1], np.array([[w]]))[0] for k in range(len(M89))]).reshape(I_res.M[i].shape)
        I_res.hips[i] = H89 * (1 - w) + I_res.hips[i] * w
    _P = mocap.target_fk(T, I_res.M[:1], I_res.hips[:1])[0]
    print('ENDPOSE 421 matched: wrists', np.round(_P[T.j('LeftHand')], 4).tolist(), np.round(_P[T.j('RightHand')], 4).tolist(), 'head', np.round(_P[T.j('Head')], 4).tolist())
write(I_res)


# ================================================================== park worker, ~2 m back, watching
k_root, k_arm, k_meshes = chars.make_worker()
W_AT = (-1.55, 1.35)
k_root.location = (W_AT[0], W_AT[1], 0); bpy.context.view_layer.update()
seqw = mocap.Sequence(FPS); seqw.add('idle_still', start=2.0)
rw = mocap.apply(k_arm, seqw, at=W_AT, heading=math.degrees(math.atan2(-W_AT[0], W_AT[1])), start_frame=F0)
rw.M = rw.M[:N].copy(); rw.hips = rw.hips[:N].copy()
if len(rw.M) < N:
    rw.M = np.concatenate([rw.M, np.repeat(rw.M[-1:], N - len(rw.M), 0)]); rw.hips = np.concatenate([rw.hips, np.repeat(rw.hips[-1:], N - len(rw.hips), 0)])
rw.M = hp.upright(rw.T, rw.M, rw.hips)
def look_at(res, i, target, share=(('Neck', 0.4), ('Head', 0.6))):
    """turn neck+head so the face points at a world point (eyes on the action)"""
    T_ = res.T; h = T_.j('Head')
    for b_, w_ in share:
        Pp = mocap.target_fk(T_, res.M[i:i + 1], res.hips[i:i + 1])[0]
        fwd = (res.M[i, h] @ T_.R[h].T) @ np.array([0, -1.0, 0])
        d = np.asarray(target, float) - Pp[h]; d /= np.linalg.norm(d)
        ax = np.cross(fwd, d); sn = np.linalg.norm(ax)
        if sn < 1e-6:
            continue
        ang = math.atan2(sn, fwd @ d) * (w_ / (1.0 if b_ == 'Head' else 1.0))
        Rk = mocap.rot_axis(ax / sn, ang if b_ == 'Head' else ang * 0.4)
        for k in subtree(T_, b_):
            res.M[i, k] = Rk @ res.M[i, k]
rw.M = hp.aim_head(rw.T, rw.M, rw.hips, np.array([TGT_WORK(F0 + i) for i in Fr]))
write(rw)

# ================================================================== chains: whole -> cut (stub swings, lower part drops and drapes)
CH_MAT = props._mat('ChainSteel', (0.55, 0.56, 0.58), 0.35, metal=1.0)
LINK = 0.030
def poly_len(pts):
    return sum(np.linalg.norm(pts[i + 1] - pts[i]) for i in range(len(pts) - 1))


def chain_pieces(idx, fr):
    s, e0, h = EYES[idx]
    Dm = seat_D(fr); e = Dm[:3, :3] @ e0 + Dm[:3, 3]
    if fr < SNAP[s]:
        return [(h, e)]
    tc = (h[2] - ZC) / (h[2] - e0[2]); c = h + tc * (e0 - h)
    out = []
    # upper stub hangs from the bar and swings a little (damped)
    u = (fr - SNAP[s]) / FPS
    ang = 0.16 * math.exp(-2.2 * u) * math.sin(2 * math.pi * 1.0 * u + 0.4)
    L_up = np.linalg.norm(c - h)
    side_dir = np.array([s * 0.35, -0.94 if e0[1] < 0 else 0.94, 0]); side_dir /= np.linalg.norm(side_dir)
    tip = h + L_up * (np.array([0, 0, -1.0]) * math.cos(ang) + side_dir * math.sin(ang))
    tip = h + (tip - h) / np.linalg.norm(tip - h) * (L_up - LINK)          # one link gone at the cut
    out.append((h, tip))
    # lower part: its top end falls toward the eye; the rest hangs over the rim and lies on the mulch
    L_lo = np.linalg.norm(e0 - c) - LINK
    v = min(1.0, (fr - SNAP[s]) / FALL); v = v * v
    up_len = (1 - v) * L_lo
    if up_len > 0.02:
        upd = (c - e0) / np.linalg.norm(c - e0)
        out.append((e + upd * up_len, e))
    rest = L_lo - up_len
    if rest > 0.03:
        fy = -1.0 if e0[1] < 0 else 1.0
        # every cut chain drops off the side of the bucket (clear of his jacket hem) and lies out sideways
        outv = np.array([s * 1.0, 0, 0]); gdir = np.array([s * 1.0, 0.45 * fy, 0])
        gdir /= np.linalg.norm(gdir)
        p1 = e + outv * 0.09 + np.array([0, 0, -0.03])
        zg = GROUND + 0.009
        hang = max(0.0, p1[2] - zg)
        seg1 = min(rest, 0.04)
        pts = [e, e + (p1 - e) / np.linalg.norm(p1 - e) * seg1]
        r = rest - seg1
        if r > 0.01:
            dn = min(r, hang); p2 = pts[-1] + np.array([0, 0, -dn]); pts.append(p2); r -= dn
        if r > 0.01:
            p3 = pts[-1] + gdir * r; pts.append(p3)
        for a_, b_ in zip(pts[:-1], pts[1:]):
            if np.linalg.norm(b_ - a_) > 0.01:
                out.append((a_, b_))
    return out


BENDP = {}                                   # (chain idx, piece idx, frame) -> (t of the kink, offset vector)
def _bend(pieces, idx, fr):
    out = []
    for pj, (a_, b_) in enumerate(pieces):
        bp = BENDP.get((idx, pj, fr))
        if bp is None:
            out.append((a_, b_)); continue
        t, off = bp; k = a_ + (b_ - a_) * t + off
        out += [(a_, k), (k, b_)]
    return out


def plan_bends():
    """where his sleeve/hand presses a chain, the chain is pushed aside: a kink at the contact point
    (hanger/lug fixed) moved outward until 2 mm clear of him; eases back straight over 6 frames"""
    from mathutils.bvhtree import BVHTree as _B
    R_CH = 0.0105                                  # chain envelope radius (link half width + wire)
    hits = {}
    for fr in range(F0, F1 + 1):
        scn.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get(); V = []; Fc = []
        for o in mocap.body_meshes(a_arm):
            e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world; off = len(V)
            V += [mw @ v.co for v in me.vertices]; Fc += [[off + i for i in p_.vertices] for p_ in me.polygons]; e.to_mesh_clear()
        bt = _B.FromPolygons(V, Fc)
        hc = mocap.target_fk(T, I_res.M[fr - F0:fr - F0 + 1], I_res.hips[fr - F0:fr - F0 + 1])[0][T.j('Spine1')]
        for idx in range(len(EYES)):
            for pj, (a_, b_) in enumerate(chain_pieces(idx, fr)):
                L = np.linalg.norm(b_ - a_); n = max(2, int(L / 0.004))
                ts = np.linspace(0, 1, n); pts = a_[None] + ts[:, None] * (b_ - a_)[None]
                dd = np.array([bt.find_nearest(Vector(tuple(p)))[3] for p in pts])
                if dd.min() >= R_CH + 0.002:
                    continue
                k = int(np.argmin(dd)); t = float(np.clip(ts[k], 0.05, 0.95)); cp = pts[k]
                outw = cp - hc; outw[2] = 0; outw /= np.linalg.norm(outw) + 1e-9
                d = 0.0
                for _ in range(80):
                    d += 0.002
                    kk = a_ + (b_ - a_) * t + outw * d
                    poly = np.concatenate([a_[None] + np.linspace(0, 1, 40)[:, None] * (kk - a_)[None], kk[None] + np.linspace(0, 1, 40)[:, None] * (b_ - kk)[None]])
                    if min(bt.find_nearest(Vector(tuple(p)))[3] for p in poly) >= R_CH + 0.002:
                        break
                hits[(idx, pj, fr)] = (t, outw * (d + 0.002))
    BENDP.update(hits)
    # ease back straight over 6 frames after the last contact of each chain piece
    last = {}
    for (idx, pj, fr) in hits:
        last[(idx, pj)] = max(last.get((idx, pj), F0), fr)
    for (idx, pj), lf in last.items():
        t, off = hits[(idx, pj, lf)]
        for j in range(1, 7):
            if lf + j <= F1 and (idx, pj, lf + j) not in BENDP:
                BENDP[(idx, pj, lf + j)] = (t, off * (1 - float(ease(j / 6))))
    print('CHAIN BENDS', len(hits), 'contact piece-frames;', sorted({(i, f) for (i, p_, f) in hits})[:40])


CH_OBJS = []
def update_chains(fr):
    global CH_OBJS
    for o in CH_OBJS:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
    CH_OBJS = []
    for i in range(len(EYES)):
        for a_, b_ in _bend(chain_pieces(i, fr), i, fr):
            o = props.chain(Vector(tuple(a_)), Vector(tuple(b_)), name=f'Chain{i}', mat=CH_MAT)
            CH_OBJS.append(o)


if '--nobend' not in args:
    plan_bends()

# ================================================================== confetti from beats 4-5 (continuity)
import confetti
scn.frame_set(F0); bpy.context.view_layer.update()
CONF = confetti.load(os.path.join(REPO, 'swing_short/parts/confetti_810.json'), a_arm, pivot=SW['pivot'])
_fix = json.load(open(os.path.join(REPO, 'swing_short/parts/confetti_body_fix.json')))
for o in CONF:                                   # beat45's per-piece lift (body pieces off the jacket, swing pieces onto the bucket)
    pid = str(int(o.name[len('Confetti'):]))
    lf = (_fix['pieces'].get(pid) or _fix.get('swing_pieces', {}).get(pid) or {}).get('local_fix')
    if lf:
        o.matrix_world = o.matrix_world @ Matrix(lf)
bpy.context.view_layer.update()
for o in CONF:
    if o.parent is SW['pivot']:                  # pieces on the bucket ride down with it (the seat is animated here)
        mw = o.matrix_world.copy(); o.parent = seat; o.matrix_parent_inverse = seat.matrix_world.inverted(); o.matrix_world = mw
def fix_confetti():
    """0 overlap: pieces stuck on him lift along their own normal until clear on every frame; grass pieces
    under firefighter A slide out from under him; a piece under A's glove on the idiot's knee is brushed off"""
    from mathutils.bvhtree import BVHTree as _B
    def wt(o):
        dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        t = _B.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p_.vertices) for p_ in me.polygons]); e.to_mesh_clear(); return t
    frs = list(range(F0, F1 + 1))
    trees = {}
    for fr in frs:
        scn.frame_set(fr)
        trees[fr] = {nm: [wt(bo) for bo in mocap.body_meshes(ar)] for nm, ar in (('idiot', a_arm), ('ffA', f_arm), ('ffB', b_arm), ('worker', k_arm))}
    def hits(o):
        out = set()
        for fr in frs:
            scn.frame_set(fr); ct = wt(o)
            for nm, ts in trees[fr].items():
                if any(t.overlap(ct) for t in ts):
                    out.add(nm)
        return out
    nl = nm_ = nh = 0
    for o in CONF:
        h = hits(o)
        if not h:
            continue
        if h & {'ffA', 'ffB', 'worker'}:
            if o.parent is None:                       # on the grass: slide out from under the firefighter
                for _ in range(12):
                    d = Vector((o.matrix_world.translation.x - A_AT[0], o.matrix_world.translation.y - A_AT[1], 0)).normalized() * 0.03
                    o.matrix_world = Matrix.Translation(d) @ o.matrix_world; bpy.context.view_layer.update()
                    if not hits(o):
                        break
                nm_ += 1
            else:                                      # on him, under a glove: brushed off
                o.hide_render = True; o.hide_viewport = True; nh += 1
            continue
        mb0 = o.matrix_basis.copy(); ok = False
        for sgn in (1, -1):                            # on him: move along its own normal (either side) until clear
            o.matrix_basis = mb0.copy()
            for _ in range(25):
                o.matrix_basis = o.matrix_basis @ Matrix.Translation((0, 0, 0.001 * sgn)); bpy.context.view_layer.update()
                if not hits(o):
                    ok = True; break
            if ok:
                break
        if not ok:                                     # wedged in a fold of his jacket: brushed off
            o.matrix_basis = mb0; o.hide_render = True; o.hide_viewport = True; nh += 1
        else:
            nl += 1
    print('CONFETTI FIX lifted', nl, 'moved', nm_, 'brushed off', nh)
if '--noconffix' not in args:
    fix_confetti()
print('CONFETTI pieces', len(CONF), 'on him', sum(o.parent_type == 'BONE' for o in CONF), 'on bucket', sum(o.parent is seat for o in CONF))

# ================================================================== camera (one continuous move)
K = json.load(open(os.path.join(HERE, 'cams.json')))
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.sensor_fit = 'VERTICAL'
tgt = bpy.data.objects.new('CamTgt', None); scn.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
C1, C2 = Vector(tuple(C[FIRST])), Vector(tuple(C[SECOND]))
KEYS = [
    (14.00, Vector(K['14.00']['loc']), Vector(K['14.00']['target']), K['14.00']['lens']),
    (14.55, Vector((1.55, -2.40, 1.58)), Vector((0.08, 0.10, 1.38)), 30),     # pull back/up: both firefighters + cut 1
    (15.05, Vector((1.85, -2.30, 1.60)), Vector((0.06, 0.10, 1.45)), 31),    # slide right with the cutter's move
    (15.64, Vector((1.10, -1.55, 1.72)), Vector((0.28, 0.05, 1.70)), 38),    # push in on the cutter ("chains")
    (16.20, Vector(K['16.20']['loc']), Vector(K['16.20']['target']), K['16.20']['lens']),
]
for t, loc, tg, lens in KEYS:
    f_ = F(t)
    cam.location = loc; cam.keyframe_insert('location', frame=f_)
    tgt.location = tg; tgt.keyframe_insert('location', frame=f_)
    cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f_)
for o in (cam, tgt, cam.data):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
for o in (cam, tgt, cam.data):          # first and last keys keep moving (segments join moving)
    for fc in o.animation_data.action.fcurves:
        fc.keyframe_points[0].interpolation = 'LINEAR'
        kl = fc.keyframe_points[-1]; kp = fc.keyframe_points[-2]
        kl.handle_left_type = 'FREE'; kl.handle_left = (kl.co[0] - 3, kl.co[1] - (kl.co[1] - kp.co[1]) * 3 / (kl.co[0] - kp.co[0]) * 0.6)

# ------------------------------------------------------------------ render settings
scn.render.engine = 'CYCLES'; scn.cycles.samples = int(arg('--samples', 8)); scn.cycles.use_denoising = True
scn.cycles.device = 'CPU'; scn.render.use_persistent_data = False
res_y = int(arg('--res', 960)); scn.render.resolution_y = res_y; scn.render.resolution_x = res_y * 9 // 16
scn.view_settings.view_transform = 'AgX'; scn.render.use_motion_blur = False
scn.cycles.max_bounces = 4; scn.cycles.diffuse_bounces = 2; scn.cycles.glossy_bounces = 2; scn.cycles.transmission_bounces = 4

for _r in (I_res, ra, rb, rw):
    _r.frames = (F0, F1)
CHARS = {'idiot': (a_arm, I_res), 'ffA': (f_arm, ra), 'ffB': (b_arm, rb), 'worker': (k_arm, rw)}
if arg('--save'):
    update_chains(F0); bpy.ops.wm.save_as_mainfile(filepath=arg('--save'))

out = arg('--out', '/tmp/claude-0/b10/frames'); os.makedirs(out, exist_ok=True)
frames = []
if arg('--frames'):
    frames = list(map(int, arg('--frames').split(',')))
if arg('--render'):
    s_, e_ = map(int, arg('--render', n=2)); frames += list(range(s_, e_ + 1))
if arg('--dbg'):
    v = list(map(float, arg('--dbg').split(',')))
    cam.constraints.clear(); cam.animation_data_clear(); tgt.animation_data_clear()
    cam.location = v[:3]; cam.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = v[6]
for fr in frames:
    path = f'{out}/f{fr:04d}.png'
    if os.path.exists(path) and '--force' not in args:
        continue
    scn.frame_set(fr); update_chains(fr); bpy.context.view_layer.update()
    scn.render.filepath = path; bpy.ops.render.render(write_still=True)

if '--gripcheck' in args:
    exec(open(os.path.join(HERE, 'beat_10_gripcheck.py')).read())
if '--selfcheck' in args:
    exec(open(os.path.join(HERE, 'beat_10_selfcheck.py')).read())
if '--chaincheck' in args:
    exec(open(os.path.join(HERE, 'beat_10_chaincheck.py')).read())
if '--check' in args:
    exec(open(os.path.join(HERE, 'beat_10_check.py')).read())
