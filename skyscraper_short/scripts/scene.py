"""skyscraper_short: build the whole animated scene and save it as skyscraper_short/scene.blend

    ~/bpyenv/bin/python skyscraper_short/scripts/scene.py            # build + save
Frames: 1..510 at 30 fps (0-17.00 s). Times from word_times.json (see SHOTLIST.md / ACTIONS.md).
Cameras: 'CamMain' (street + rooftop), 'CamFlash' (flashback). Markers switch cameras; the two
dissolve windows (frames 135-139 and 228-232) are rendered with both cameras and blended later.
"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector, Matrix
import sets, props, cast, mocap, fixes, grip

REPO = sets.REPO
OUT_BLEND = os.path.join(REPO, 'skyscraper_short', 'scene.blend')
FPS = 30
NF = 510
D_IN = (135, 139)       # dissolve street -> flashback
D_OUT = (228, 232)      # dissolve flashback -> rooftop


def fr(t):
    return int(round(t * FPS)) + 1


# ------------------------------------------------------------------ set
sets.reset(); sets.world()
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, NF
sets.skyscraper(); sets.city(); sets.site_patch()
L = sets.LEDGE.copy()
BUTTON_AT = Vector((L.x, -22.80, 0.0))
btn, cap = props.button(BUTTON_AT)
BTN_FACE_Y = BUTTON_AT.y - (0.30 - 0.08 + 0.16)        # front of the red pill
PLINTH_FRONT_Y = BUTTON_AT.y - 0.17 - 0.20             # front of the (shallower) concrete plinth
BACKDROP_AT = Vector((5000.0, 0.0, 0.0))
props.backdrop(BACKDROP_AT)
kl = bpy.data.lights.new('EventKey', 'AREA'); kl.energy = 350; kl.size = 2.0
ko = bpy.data.objects.new('EventKey', kl); sc.collection.objects.link(ko)
ko.location = BACKDROP_AT + Vector((1.5, -4.5, 2.8)); sets.look_at(ko, BACKDROP_AT + Vector((0, -0.6, 1.2)))
fl = bpy.data.lights.new('EventFill', 'AREA'); fl.energy = 120; fl.size = 3.0
fo = bpy.data.objects.new('EventFill', fl); sc.collection.objects.link(fo)
fo.location = BACKDROP_AT + Vector((-2.5, -4.0, 2.0)); sets.look_at(fo, BACKDROP_AT + Vector((0, -0.6, 1.2)))
PHONE_AT = L + Vector((0.85, 0.24, 0.0))
props.phone_tripod(PHONE_AT, rot_z=math.radians(180 + 20))

# ------------------------------------------------------------------ cast
man, arm, meshes = cast.make_man()
man2, arm2, meshes2 = cast.make_man()           # flashback copy (same model, other place)
man2.name = 'ManFlashback'
T = mocap.Target(arm)
T2 = mocap.Target(arm2)
B = len(T.bnames)
HEAD = 180.0                                     # facing +Y (toward the building / the button / the backdrop camera? no)


def clip_arrays(Tt, armt, items, heading, at, floor_z=0.0, plant=True, n=None):
    """items: list of Sequence.add kwargs. Returns (M, hips) numpy arrays (world)."""
    s = mocap.Sequence()
    for it in items:
        s.add(**it)
    res = mocap.apply(armt, s, start_frame=1, at=at, heading=heading, floor_z=floor_z, plant_feet=plant)
    M, hips = res.M, res.hips
    if n is not None:
        if len(M) < n:
            pad = n - len(M)
            M = np.concatenate([M, np.repeat(M[-1:], pad, 0)]); hips = np.concatenate([hips, np.repeat(hips[-1:], pad, 0)])
        M, hips = M[:n], hips[:n]
    return M.copy(), hips.copy()


def mask(Tt, Mdst, Msrc, canon):
    for c in canon:
        j = Tt.j(c)
        if j is not None:
            Mdst[:, j] = Msrc[:, j]


ARMS = ['LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand', 'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand']
ARMS_ALL = [n for n in (mocap.canonical(b) for b in T.bnames) if any(n.startswith(a) for a in ('LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand', 'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand'))]


def blend_into(GM, Gh, a, M, hips, k=6):
    """write segment (M, hips) at global frame index a (0-based), cross-fading k frames with what is there"""
    n = len(M)
    for i in range(n):
        g = a + i
        if g >= len(GM):
            break
        if i < k and a > 0:
            w = (i + 1) / (k + 1)
            w = w * w * (3 - 2 * w)
            GM[g] = mocap.slerp_mats(GM[g], M[i], w)
            Gh[g] = Gh[g] * (1 - w) + hips[i] * w
        else:
            GM[g] = M[i]; Gh[g] = hips[i]


def write_man(M, h, name='man'):
    for pb_ in arm.pose.bones:                     # unkeyed bones must not keep an earlier pass's rotation
        pb_.rotation_mode = 'QUATERNION'; pb_.rotation_quaternion = (1, 0, 0, 0); pb_.location = (0, 0, 0)
    return mocap.write_action(T, M, h, 1, name)


# ---------------- man: global arrays (frame f -> index f-1)
GM = np.tile(np.eye(3), (NF, B, 1, 1)); Gh = np.zeros((NF, 3))
legs_idle, _ = clip_arrays(T, arm, [dict(clip='idle_still', start=1.0, end=1.2, hold=20)], HEAD, (L.x, L.y - 0.3), 0.0, n=NF)

# A) opening hang 1..13 and the rooftop hang 226..420 share one hang sequence builder
def hang_seq(items, n):
    M, h = clip_arrays(T, arm, items, HEAD, (L.x, L.y - 0.3), 0.0, plant=False, n=n)
    mask(T, M, legs_idle[:n], grip.LEGS)
    return M, h

MA, hA = hang_seq([dict(clip='hang_pullup', start=3.1, end=3.6, hold=0.2)], 14)
blend_into(GM, Gh, 0, MA, hA)
# rooftop: dead hang 226-263 (7.5-8.75 s), rep1 up 8.75-9.95, down -10.70, rep2 up -11.50, down -12.0, rep3 up -12.95 (slow),
# lower -13.5, hang; slip 13.16-13.76; release 13.80
roof_items = [dict(clip='hang_pullup', start=3.1, end=4.2, hold=1.1),
              dict(clip='hang_pullup', start=4.2, end=5.4, blend=0.3),                 # up 1
              dict(clip='hang_pullup', start=5.4, end=6.4, blend=0.15, speed=1.33),    # down
              dict(clip='hang_pullup', start=4.2, end=5.4, blend=0.2, speed=1.5),      # up 2
              dict(clip='hang_pullup', start=5.4, end=6.4, blend=0.15, speed=2.0),     # down
              dict(clip='hang_pullup', start=4.2, end=5.4, blend=0.2, speed=1.26),     # up 3 (to 12.95)
              dict(clip='hang_pullup', start=5.4, end=6.4, blend=0.15, speed=1.6, hold=1.5)]
R0 = fr(7.50)
MR, hR = hang_seq(roof_items, fr(14.1) - R0 + 1)
# ledge pull-up: the CMU bar pull-up leans the torso back ~40 deg at the top (impossible against a wall);
# keep the torso/head upright from the same clip's dead-hang frame, keep the clip's rise (hips path) + arm bend
TORSO = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head']
def rel_z(M_, h_):
    P_ = mocap.target_fk(T, M_, h_)
    return h_[:, 2] - (P_[:, T.j('LeftHand'), 2] + P_[:, T.j('RightHand'), 2]) / 2
RZ_R = mocap.smooth(rel_z(MR, hR), 1.5, axis=0)       # the clip's own pull-up height (hips below the hands)
RZ_A = rel_z(MA, hA)
for c_ in TORSO:
    j_ = T.j(c_)
    if j_ is not None:
        MR[:, j_] = MR[0, j_]
for c_ in TORSO:
    j_ = T.j(c_)
    if j_ is not None:
        MA[:, j_] = MA[0, j_]
blend_into(GM, Gh, R0 - 1, MR, hR, k=1)

# B) fall 13..57: arms thrown up (cheer), spine/legs from the jump apex; root = fall trajectory
F0, F1 = fr(0.40), fr(1.88) - 1
nF = F1 - F0 + 1
# flailing in the air (reference): legs cycling from the CMU run, arms waving from the CMU quarrel (arms out / up)
MF, hF = clip_arrays(T, arm, [dict(clip='run', start=1.0, end=3.0, speed=0.8)], HEAD, (L.x, -23.6), 0.0, plant=False, n=nF)
MFa, _ = clip_arrays(T, arm, [dict(clip='quarrel', start=2.0, end=5.0, speed=1.2)], HEAD, (L.x, -23.6), 0.0, plant=False, n=nF)
mask(T, MF, MFa, ARMS_ALL)
# C) landing + gag + shock fall + lying, on the sidewalk, standing at STAND facing the button
STAND = (L.x, BTN_FACE_Y - 0.36)
G0 = fr(1.88)
nLd = fr(4.70) - G0 + 1
M1, h1 = clip_arrays(T, arm, [dict(clip='jump_up', start=1.85, end=2.30)], HEAD, STAND, 0.0, n=fr(2.30) - G0 + 1)
M2_, h2_ = clip_arrays(T, arm, [dict(clip='lambada', start=9.9, end=10.75, speed=1.15)], HEAD, STAND, 0.0, n=fr(2.80) - fr(2.05) + 1)
# dead fall onto his back: he goes rigid (standing idle pose, mocap) and topples backward about his heels
# (gravity, 0.45 s), lands flat and stays still - arms along his sides, head away from the button
nCol = fr(4.70) - fr(2.75) + 1
M3, h3 = clip_arrays(T, arm, [dict(clip='idle_still', start=1.0, end=1.2, hold=4)], HEAD, (STAND[0], STAND[1] - 0.05), 0.0, n=nCol)
P0_ = mocap.target_fk(T, M3[:1], h3[:1])[0]
heel = (P0_[T.j('LeftFoot')] + P0_[T.j('RightFoot')]) / 2; heel[2] = 0.0; heel[1] -= 0.04
TF = int(0.45 * FPS)
for i_ in range(nCol):
    u_ = min(1.0, i_ / TF)
    th = np.radians(89.0) * u_ * u_                               # accelerating topple
    Rx = mocap.rot_axis('X', th)
    M3[i_] = Rx @ M3[i_]
    h3[i_] = (h3[i_] - heel) @ Rx.T + heel
P3_ = mocap.target_fk(T, M3[-1:], h3[-1:])[0]
dv_ = P3_[T.j('Head')] - P3_[T.j('Hips')]
print('lying head direction (should be -Y, away from the button):', np.round(dv_ / np.linalg.norm(dv_), 2))
MLd = np.repeat(M1[:1], nLd, 0); hLd = np.repeat(h1[:1], nLd, 0)
blend_into(MLd, hLd, 0, M1, h1)
blend_into(MLd, hLd, fr(2.05) - G0, M2_, h2_, k=5)
blend_into(MLd, hLd, fr(2.75) - G0, M3, h3, k=6)
blend_into(GM, Gh, G0 - 1, MLd, hLd, k=0)
# gag distance: jeans at the thrust peaks 2 mm in front of the pill face, shoes clear of the plinth
GAG = range(fr(2.05), fr(2.75))
for it_ in range(3):
    write_man(GM, Gh)
    ymax, shoe = -1e9, -1e9
    for f_ in GAG:
        sc.frame_set(f_)
        for o_ in meshes:
            n_ = o_.data.materials[0].name if o_.data.materials else ''
            if n_.startswith('outfit_bottom') or n_.startswith('outfit_shoes'):
                co_ = grip._body_verts([o_], 1)
                if n_.startswith('outfit_bottom'):
                    ymax = max(ymax, co_[:, 1].max())
                else:
                    shoe = max(shoe, co_[co_[:, 2] < 0.35][:, 1].max() if (co_[:, 2] < 0.35).any() else -1e9)
    dy_ = min((BTN_FACE_Y - 0.002) - ymax, (PLINTH_FRONT_Y - 0.01) - shoe)
    print(f'gag fit {it_}: jeans to face {(BTN_FACE_Y - ymax)*1000:.0f} mm, shoe to plinth {(PLINTH_FRONT_Y - shoe)*1000:.0f} mm -> move {dy_*1000:.0f} mm')
    if abs(dy_) < 0.002:
        break
    Gh[G0 - 1:fr(4.70), 1] += dy_
# gag arms: thrown up in a goofy 'woo' (CMU cheer, arms only), blended in after the landing and out before the fall
GI = np.arange(fr(1.95) - 1, fr(2.80))
MCh, _ = clip_arrays(T, arm, [dict(clip='cheer', start=3.3, end=3.95, speed=1.0, hold=1.0)], HEAD, STAND, 0.0, n=len(GI))
fidx = GI + 1
wv = np.minimum(np.clip((fidx - fr(1.98)) / 5.0, 0, 1), np.clip((fr(2.80) - fidx) / 5.0, 0, 1))
wv = wv * wv * (3 - 2 * wv)
for c_ in ARMS_ALL:
    j_ = T.j(c_)
    if j_ is None or c_ in ('LeftShoulder', 'RightShoulder'):      # shoulders stay level (from the dance clip)
        continue
    for i_, g_ in enumerate(GI):
        GM[g_, j_] = mocap.slerp_mats(GM[g_:g_ + 1, j_], MCh[i_:i_ + 1, j_], wv[i_])[0]
for c_ in ('Neck', 'Head'):                                       # head level, looking at the button
    j_ = T.j(c_)
    for i_, g_ in enumerate(GI):
        GM[g_, j_] = mocap.slerp_mats(GM[g_:g_ + 1, j_], GM[g_:g_ + 1, T.j('Spine2')], wv[i_])[0]
# hands never over/into the button: keep them 12 cm in front of its face when they are below its top + 25 cm
Pg = mocap.target_fk(T, GM[GI], Gh[GI])
for sd in ('Left', 'Right'):
    w_ = Pg[:, T.j(sd + 'Hand')].copy()
    lim = np.where(GI + 1 < fr(2.20), BTN_FACE_Y - 0.24, BTN_FACE_Y - 0.12)   # landing: whole hand clear of the face
    near = (w_[:, 2] < 0.95 + 0.67 + 0.25) | (GI + 1 < fr(2.20))
    w_[:, 1] = np.where(near, np.minimum(w_[:, 1], lim), w_[:, 1])
    w_[:, 1] = mocap.smooth(w_[:, 1], 1.5, axis=0)
    GM[GI] = mocap.arm_ik(T, GM[GI], Gh[GI], sd, w_)

# D) man rooftop takes over from frame R0 (already written above, after the street part ends at 4.70 s)
# (frames between 4.70 s and R0: he lies still on the street - hold)
lie_end = G0 - 1 + len(MLd)
for g in range(lie_end, R0 - 1):
    GM[g] = GM[lie_end - 1]; Gh[g] = Gh[lie_end - 1]
blend_into(GM, Gh, R0 - 1, MR, hR, k=1)

# ---------------- hang IK + grip fit (frames 1..13 and R0..release)
REL = fr(13.80)
HANG_FRAMES = list(range(1, fr(0.40) + 1)) + list(range(R0, REL + 1))
side_x = {'Left': -grip.HALF_GRIP, 'Right': +grip.HALF_GRIP}
a_up = math.radians(grip.HAND_UP)
FDIR = np.array([0.0, math.cos(a_up), math.sin(a_up)]); PALM = np.array([0.0, math.sin(a_up), -math.cos(a_up)])
def _smooth_raw(M, h, sigma):
    q = mocap.mat_to_quat(M)
    for t_ in range(1, len(q)):
        fl_ = (q[t_] * q[t_ - 1]).sum(-1) < 0
        q[t_, fl_] *= -1
    q = mocap.smooth(q, sigma, axis=0); q /= np.linalg.norm(q, axis=-1, keepdims=True)
    return mocap.quat_to_mat(q), mocap.smooth(h, sigma, axis=0)
for (a_, b_) in ((0, fr(0.40)), (R0 - 1, fr(14.1))):          # hang segments: filter the mocap (no jitter)
    GM[a_:b_], Gh[a_:b_] = _smooth_raw(GM[a_:b_], Gh[a_:b_], 1.6)
GM0, Gh0 = GM.copy(), Gh.copy()
# hand slide toward the edge during the slips (wrist moves out/down 0-4 cm)
def slide(f):
    for (a, b) in ((1, fr(0.40)), (fr(13.16), REL)):
        if a <= f <= b:
            u = (f - a) / max(1, b - a)
            return u
    return 0.0

SIDE = {'Left': [0.0, 0.0], 'Right': [0.0, 0.0]}     # per-hand (dy, dz) fine fit
def solve_hang(body_dy, wr_dy, wr_dz):
    GMn, Ghn = GM0.copy(), Gh0.copy()
    idx = np.array([f - 1 for f in HANG_FRAMES])
    P = mocap.target_fk(T, GM0[idx], Gh0[idx])
    tg = {}
    for sd in side_x:
        tg[sd] = np.array([[L.x + side_x[sd], L.y - 0.035 + wr_dy + SIDE[sd][0] - 0.07 * slide(f) ** 1.5, L.z - 0.03 + wr_dz + SIDE[sd][1]] for f in HANG_FRAMES])
    mid_now = (P[:, T.j('LeftHand')] + P[:, T.j('RightHand')]) / 2
    rz = np.array([RZ_A[min(f - 1, len(RZ_A) - 1)] if f < R0 else RZ_R[min(f - R0, len(RZ_R) - 1)] for f in HANG_FRAMES])
    base = np.array([[L.x, L.y - 0.035 - 0.07 * slide(f) ** 1.5, L.z - 0.03 + wr_dz] for f in HANG_FRAMES])
    Ghn[idx] = Gh0[idx] + (base - mid_now)
    Ghn[idx, 2] = base[:, 2] + rz                       # pull-up height from the clip (torso kept upright)
    # per frame: keep chest/head/hips in front of the parapet face (a bar pull-up would put the chest inside it)
    P2 = mocap.target_fk(T, GM0[idx], Ghn[idx])
    cols = []
    for c_, r_ in (('Spine2', 0.15), ('Spine1', 0.15), ('Head', 0.13), ('Hips', 0.14), ('Neck', 0.09)):
        y_ = P2[:, T.j(c_), 1] + r_
        y_ = np.where(P2[:, T.j(c_), 2] + 0.06 < L.z, y_, -1e9)     # only what is below the top meets the wall
        cols.append(y_)
    front = np.max(np.stack(cols), 0)
    front = np.where(front < -1e8, L.y - 0.05, front)
    need = np.minimum(0.0, (L.y - 0.02) - front)
    need = mocap.smooth(need, 3.0, axis=0) - 0.003
    Ghn[idx, 1] += need + body_dy
    for rnd in range(8):
        Mh = GM0[idx]
        for sd in side_x:
            Mh = mocap.arm_ik(T, Mh, Ghn[idx], sd, tg[sd])
        P3 = mocap.target_fk(T, Mh, Ghn[idx])
        err = ((tg['Left'] - P3[:, T.j('LeftHand')]) + (tg['Right'] - P3[:, T.j('RightHand')])) / 2
        if np.abs(err).max() < 0.0005:
            break
        # arms at full stretch: the body hangs from the hands -> move it vertically only (keeps the wall clearance)
        Mh_s = mocap.target_fk(T, GM0[idx], Ghn[idx])
        lift = np.zeros(len(idx))
        for sd in side_x:                                                            # each arm on its own
            sh = Mh_s[:, T.j(sd + 'Arm')]; wr = tg[sd]
            arm_len = np.linalg.norm(T.head(sd + 'Hand') - T.head(sd + 'ForeArm')) + np.linalg.norm(T.head(sd + 'ForeArm') - T.head(sd + 'Arm'))
            horiz = np.linalg.norm((wr - sh)[:, :2], axis=1)
            dist = np.linalg.norm(wr - sh, axis=1)
            far = dist > arm_len * 0.985
            dz_need = np.sqrt(np.maximum((arm_len * 0.975) ** 2 - horiz ** 2, 0.0))
            lift = np.maximum(lift, np.where(far, (wr[:, 2] - dz_need) - sh[:, 2], 0.0))
        Ghn[idx, 2] += lift
    GMn[idx] = Mh
    P4 = mocap.target_fk(T, Mh, Ghn[idx])
    werr = max(np.linalg.norm(tg[sd] - P4[:, T.j(sd + 'Hand')], axis=1).max() for sd in side_x)
    eL = np.linalg.norm(tg['Left'] - P4[:, T.j('LeftHand')], axis=1); k_ = int(eL.argmax())
    shL = P4[k_, T.j('LeftArm')]; elL = P4[k_, T.j('LeftForeArm')]
    print(f'   wrist max error {werr*1000:.1f} mm at frame {HANG_FRAMES[k_]}: shoulder-target {np.linalg.norm(tg["Left"][k_] - shL):.3f} '
          f'upper {np.linalg.norm(elL - shL):.3f} fore {np.linalg.norm(P4[k_, T.j("LeftHand")] - elL):.3f} sh {np.round(shL - L, 2)} tgt {np.round(tg["Left"][k_] - L, 3)}')
    return GMn, Ghn

def hand_dirs(f):
    sc.frame_set(f)
    out = {}
    for sd in ('Left', 'Right'):
        e = np.array(grip._w(arm, arm.pose.bones[T.bnames[T.j(sd + 'ForeArm')]]).translation)
        w = np.array(grip._w(arm, arm.pose.bones[T.bnames[T.j(sd + 'Hand')]]).translation)
        fa = (w - e) / np.linalg.norm(w - e)
        cosang = float(np.clip(fa.dot(FDIR), -1, 1)); ang = math.acos(cosang)
        lim = math.radians(179)
        if ang <= lim:
            d = FDIR.copy()
        else:                                   # rotate the forearm direction toward FDIR by at most 40 deg off the forearm
            ax = np.cross(fa, FDIR); ax /= np.linalg.norm(ax)
            d = np.array(Matrix.Rotation(lim, 3, Vector(ax.tolist())) @ Vector(fa.tolist()))
        palm = np.array([0.0, 1.0, 0.0]); palm = palm - d * d.dot(palm); palm /= np.linalg.norm(palm)
        out[sd] = (d, palm)
    return out

def orient_frame(f):
    hd_ = hand_dirs(f)
    for sd in ('Left', 'Right'):
        grip.orient_hands(arm, T, [f], hd_[sd][0], hd_[sd][1], sides=(sd,))

body_dy, wr_dy, wr_dz = 0.0, 0.0, -0.05
FIT_F = [1, R0 + 10, fr(9.95), fr(11.5), fr(12.95)]
for it in range(30):
    GMn, Ghn = solve_hang(body_dy, wr_dy, wr_dz)
    write_man(GMn, Ghn)
    orient_frame(1)
    sc.frame_set(1)
    hv = np.concatenate([grip._hand_verts(meshes, arm, 'Left'), grip._hand_verts(meshes, arm, 'Right')])
    top = hv[hv[:, 1] > L.y + 0.003]
    dz = ((L.z + 0.0015) - top[:, 2].min()) if len(top) else 0.03
    fv = hv[hv[:, 2] < L.z - 0.004]
    dyh = ((L.y - 0.0015) - fv[:, 1].max()) if len(fv) else 0.0
    over = -1
    for f in FIT_F:
        sc.frame_set(f)
        bv = grip._body_verts(meshes, 3)
        # real facade: the parapet band face (L.y) spans 1.34 m below the top, below it the floor bands are 0.26 m further back
        band = bv[(bv[:, 2] < L.z - 0.45) & (bv[:, 2] > L.z - 1.34)]
        below = bv[bv[:, 2] <= L.z - 1.34]
        o1 = band[:, 1].max() - (L.y - 0.02) if len(band) else -1
        o2 = below[:, 1].max() - (L.y + 0.24) if len(below) else -1
        over = max(over, o1, o2)
    print(f'hang fit {it}: top {-dz*1000:.1f} mm face {dyh*1000:.1f} mm body {over*1000:.0f} mm')
    if abs(dz) < 0.001 and abs(dyh) < 0.0012 and over <= 0:
        break
    if it % 2 == 0 or abs(dyh) < 0.0012:
        wr_dz += 0.5 * dz            # alternate: height on even steps, depth on odd steps
    else:
        wr_dy += 0.5 * dyh
    if over > 0:
        body_dy -= over + 0.008
def measure(body_dy, wr_dy, wr_dz):
    GMn, Ghn = solve_hang(body_dy, wr_dy, wr_dz)
    write_man(GMn, Ghn)
    orient_frame(1)
    sc.frame_set(1)
    hv = np.concatenate([grip._hand_verts(meshes, arm, 'Left'), grip._hand_verts(meshes, arm, 'Right')])
    top = hv[hv[:, 1] > L.y + 0.003]
    dz = ((L.z + 0.0015) - top[:, 2].min()) if len(top) else 0.03
    fv = hv[hv[:, 2] < L.z - 0.004]
    dyh = ((L.y - 0.0015) - fv[:, 1].max()) if len(fv) else 0.0
    return dz, dyh, GMn, Ghn

best = None
for k in range(3):                          # depth by direct search, then re-fit the height
    for dd in np.linspace(-0.012, 0.012, 9):
        dz, dyh, _, _ = measure(body_dy, wr_dy + dd, wr_dz)
        if dyh >= -0.0005 and (best is None or abs(dyh) < abs(best[1])):
            best = (wr_dy + dd, dyh)
    wr_dy = best[0]
    for j in range(4):
        dz, dyh, GMn, Ghn = measure(body_dy, wr_dy, wr_dz)
        if abs(dz) < 0.0008:
            break
        wr_dz += 0.8 * dz
    print(f'grip search {k}: face gap {dyh*1000:.1f} mm, top {-dz*1000:.1f} mm')
    if abs(dyh) < 0.002 and abs(dz) < 0.001:
        break
    best = None
# per-hand fine fit: each hand's lowest skin over the top 1.5 mm above the stone, nothing inside the parapet
for it in range(6):
    GMn, Ghn = solve_hang(body_dy, wr_dy, wr_dz)
    write_man(GMn, Ghn)
    orient_frame(1)
    sc.frame_set(1)
    done = True
    for sd in ('Left', 'Right'):
        hv = grip._hand_verts(meshes, arm, sd)
        top = hv[hv[:, 1] > L.y + 0.003]
        gz = (top[:, 2].min() - L.z) if len(top) else -0.03
        ins = hv[(hv[:, 1] > L.y + 0.0005) & (hv[:, 2] < L.z - 0.0005)]
        fy = hv[hv[:, 2] < L.z - 0.004]
        gy = (L.y - fy[:, 1].max()) if len(fy) else 0.01
        print(f'hand fit {it} {sd}: top gap {gz*1000:.1f} mm, face gap {gy*1000:.1f} mm, inside {len(ins)}')
        if not (0.0005 <= gz <= 0.003) or len(ins) or gy < 0.0005:
            done = False
            SIDE[sd][1] += 0.0015 - gz
            if gy < 0.0015:
                SIDE[sd][0] -= 0.0015 - gy
    if done:
        break
GM, Gh = GMn, Ghn
GM_FIT, Gh_FIT = GMn.copy(), Ghn.copy()
sc.frame_set(1)
DBG = {n: (grip._w(arm, arm.pose.bones[T.bnames[T.j(n)]]).copy()) for n in ('LeftHand', 'LeftForeArm', 'LeftHandMiddle1', 'LeftHandMiddle2', 'Hips')}
# fall (reference 0-4 s): he tips back off the edge and falls ON HIS BACK, face up to the camera above,
# arms and legs flailing (mocap pose, whole body pitched back about the hips), pushed out from the facade;
# before the street he swings upright again (seen in close profile) and lands on his feet at the button.
def recline(th_deg):
    return mocap.rot_axis('X', np.radians(th_deg))
def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
OUT_Y = L.y - 1.30                                    # hips 1.3 m out from the facade while horizontal
h_top = Gh[F0 - 2].copy(); h_land = hLd[0].copy()
for i in range(nF):
    t = i / FPS; u = i / (nF - 1)
    s = u ** 1.7                                    # accelerating, cartoon-fast (305 m in 1.5 s)
    p = h_top * (1 - s) + h_land * s
    p[1] = h_top[1] + (OUT_Y - h_top[1]) * ease(t / 0.30)
    p[1] += (h_land[1] - OUT_Y) * ease((t - 0.95) / 0.45)
    hF[i] = p
    th = 80.0 * ease(t / 0.30) * (1 - ease((t - 0.85) / 0.55))
    MF[i] = recline(th) @ MF[i]
blend_into(GM, Gh, F0 - 1, MF, hF, k=0)
# the ending (14.04-17.00): THE SAME FALL - same pose and tip-back - but he never lands: still in the air on the
# last frame (about 120 m up); from 15.1 s he swings half upright for the close profile of his scream
nE = NF - REL
PP0, PPN = 8, 14                       # ping-pong over the arms-wide flail of shot 1 (arms never cross his face)
def _pp(i):
    m = i % (2 * PPN); return PP0 + (m if m < PPN else 2 * PPN - m)
ME = np.array([MF[_pp(i)] for i in range(nE)])
hE = np.zeros((nE, 3))
h_rel = Gh[REL - 1].copy()
for i in range(nE):
    t = (i + 1) / FPS
    p = h_rel.copy()
    p[1] = h_rel[1] + (OUT_Y - h_rel[1]) * ease(t / 0.30)
    p[2] = h_rel[2] - 0.5 * 9.81 * 2.8 * t * t
    hE[i] = p
    # undo the shot-1 recline baked into MF, apply the ending's own: back 80 deg, then 25 deg for the profile (as in shot 1)
    i1 = _pp(i)
    t1 = i1 / FPS
    th1 = 80.0 * ease(t1 / 0.30) * (1 - ease((t1 - 0.85) / 0.55))
    th = 80.0 * ease(t / 0.30) - 55.0 * ease((t - 1.30) / 0.50)
    ME[i] = recline(th - th1) @ ME[i]
GM[REL:NF] = ME; Gh[REL:NF] = hE
print('ending: lowest hips z', round(float(hE[:, 2].min()), 1), 'm (must stay well above the street)')

# smooth (no jitter): gaussian on hips + rotation via quaternions, skipping teleport frames
def smooth_arrays(M, h, sigma=1.2, cuts=()):
    q = mocap.mat_to_quat(M)
    for t in range(1, len(q)):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    edges = [0] + sorted(cuts) + [len(M)]
    for a, b in zip(edges[:-1], edges[1:]):
        if b - a > 6:
            q[a:b] = mocap.smooth(q[a:b], sigma, axis=0); h[a:b] = mocap.smooth(h[a:b], sigma, axis=0)
    q /= np.linalg.norm(q, axis=-1, keepdims=True)
    return mocap.quat_to_mat(q), h
CUTS = [F0 - 1, G0 - 1, R0 - 1, REL]
GM, Gh = smooth_arrays(GM, Gh, 1.0, CUTS)
_hi = np.array([f - 1 for f in HANG_FRAMES])
# street beats: joint limits + arms out of the body + legs apart (post-pass on the mocap blend)
def _ang(M, T_, a, b):
    Pq = mocap.target_fk(T_, M, Gh[SI])
    return Pq
SI = np.arange(fr(1.88) - 1, fr(4.70))
def clamp_pair(parent, child, lim_deg, base_rest_straight=True):
    for _ in range(3):
        Pq = mocap.target_fk(T, GM[SI], Gh[SI])
        cj = T.j(child); pj = T.j(parent)
        nxt = {'LeftLeg': 'LeftFoot', 'RightLeg': 'RightFoot', 'LeftHand': 'LeftHandMiddle1', 'RightHand': 'RightHandMiddle1'}[child]
        u = Pq[:, cj] - Pq[:, pj]; v = Pq[:, T.j(nxt)] - Pq[:, cj]
        cosv = (u * v).sum(1) / np.linalg.norm(u, axis=1) / np.linalg.norm(v, axis=1)
        ang = np.degrees(np.arccos(np.clip(cosv, -1, 1)))
        bad = ang > lim_deg
        if not bad.any():
            return
        for k_ in np.where(bad)[0]:
            t_ = min(1.0, (ang[k_] - lim_deg + 2.0) / max(ang[k_], 1e-3))
            GM[SI[k_], cj] = mocap.slerp_mats(GM[SI[k_]:SI[k_] + 1, cj], GM[SI[k_]:SI[k_] + 1, pj], t_)[0]
for sd in ('Left', 'Right'):
    clamp_pair(sd + 'UpLeg', sd + 'Leg', 136.0)
    clamp_pair(sd + 'ForeArm', sd + 'Hand', 65.0)
rad_ = mocap.capsule_radii(T)
GM[SI] = mocap.fix_arms(T, GM[SI], Gh[SI], rad_, max_deg=60, tol=0.02)
CI = np.arange(fr(2.80) - 1, fr(4.70))                       # collapse + lying: thighs 6 deg apart (no crossing)
Pq = mocap.target_fk(T, GM[CI], Gh[CI])
for k_, g_ in enumerate(CI):
    fwd_ = np.cross(Pq[k_, T.j('LeftUpLeg')] - Pq[k_, T.j('RightUpLeg')], [0, 0, 1.0])
    if np.linalg.norm(fwd_) < 1e-6:
        continue
    fwd_ /= np.linalg.norm(fwd_)
    for sd, sg in (('Left', 1), ('Right', -1)):
        R_ = mocap.rot_axis(fwd_, np.radians(5.0 * sg))
        for c_ in (sd + 'UpLeg', sd + 'Leg', sd + 'Foot', sd + 'ToeBase'):
            j_ = T.j(c_)
            if j_ is not None:
                GM[g_, j_] = R_ @ GM[g_, j_]
# falls (flailing): legs 8 deg apart about the body's own forward axis (run legs never cross), arms kept out of the body
FI = np.concatenate([np.arange(F0 - 1, F1), np.arange(REL, NF)])
for _ in range(2):
    PqF = mocap.target_fk(T, GM[FI], Gh[FI])
    for k_, g_ in enumerate(FI):
        side_ = PqF[k_, T.j('LeftUpLeg')] - PqF[k_, T.j('RightUpLeg')]; up_ = PqF[k_, T.j('Spine2')] - PqF[k_, T.j('Hips')]
        fwd_ = np.cross(side_, up_); fwd_ /= np.linalg.norm(fwd_)
        for sd, sg in (('Left', 1), ('Right', -1)):
            R_ = mocap.rot_axis(fwd_, np.radians(4.0 * sg))
            for c_ in (sd + 'UpLeg', sd + 'Leg', sd + 'Foot', sd + 'ToeBase'):
                j_ = T.j(c_)
                if j_ is not None:
                    GM[g_, j_] = R_ @ GM[g_, j_]
GM[FI] = mocap.fix_arms(T, GM[FI], Gh[FI], rad_, max_deg=60, tol=0.03)
# the last 0.25 s before he lands: arms settle in their arms-out pose (the quarrel arm would swing through his chest)
for g_ in range(F1 - 8, F1):
    t_ = (g_ - (F1 - 9)) / 9.0; t_ = t_ * t_ * (3 - 2 * t_)
    for c_ in ARMS_ALL:
        j_ = T.j(c_)
        if j_ is not None:
            GM[g_, j_] = mocap.slerp_mats(GM[g_:g_ + 1, j_], GM[F1 - 9:F1 - 8, j_], t_)[0]   # arms settle and stay out
_LB = np.arange(F1 - 10, F1 + 1)
GM[_LB] = mocap.fix_arms(T, GM[_LB], Gh[_LB], rad_, max_deg=60, tol=0.05)
LI = np.arange(fr(2.75) - 1, fr(4.70))
PqL = mocap.target_fk(T, GM[LI], Gh[LI])
for k_, g_ in enumerate(LI):
    side_ = PqL[k_, T.j('LeftArm')] - PqL[k_, T.j('RightArm')]; up_ = PqL[k_, T.j('Spine2')] - PqL[k_, T.j('Hips')]
    fwd_ = np.cross(side_, up_); fwd_ /= np.linalg.norm(fwd_)
    for sd, sg in (('Left', 1), ('Right', -1)):
        R_ = mocap.rot_axis(fwd_, np.radians(14.0 * sg))
        piv = PqL[k_, T.j(sd + 'Arm')]
        for c_ in [c for c in ARMS_ALL if c.startswith(sd) and c != sd + 'Shoulder']:
            j_ = T.j(c_)
            if j_ is not None:
                GM[g_, j_] = R_ @ GM[g_, j_]
GM_BASE, Gh_BASE = GM.copy(), Gh.copy()
GM_PRE_ARMS = GM.copy()
# nothing below the pavement: per-frame lift needed, then smoothed (no jitter) so it never goes under
for it_ in range(3):
    write_man(GM_BASE, Gh_BASE)
    need = np.zeros(NF)
    for f_ in range(fr(1.88), fr(4.70) + 1):
        sc.frame_set(f_)
        zmin = min(grip._body_verts([o_], 1)[:, 2].min() for o_ in meshes)
        need[f_ - 1] = max(0.0, 0.0015 - zmin)
        if fr(1.95) <= f_ <= fr(2.75) and zmin > 0.0025:          # standing gag: feet back on the pavement (no floating)
            need[f_ - 1] = 0.0015 - zmin
    if np.abs(need).max() < 0.0005:
        break
    from numpy.lib.stride_tricks import sliding_window_view as _swv
    up_ = np.maximum(need, 0); dn_ = np.minimum(need, 0)
    nm = np.pad(up_, 4, mode='edge'); nm = _swv(nm, 9).max(1)          # widen, then smooth: stays >= the need
    nm = mocap.smooth(nm, 2.0, axis=0) * 1.15 + mocap.smooth(dn_, 1.0, axis=0)
    Gh_BASE[:, 2] += nm
    print('floor lift pass', it_, 'max need', round(need.max() * 1000, 1), 'mm', 'frames', [(int(i_) + 1, round(float(need[i_]) * 1000)) for i_ in np.argsort(-need)[:6]])


def curl_for(f, side, finger):
    order = ['Pinky', 'Ring', 'Middle', 'Index']             # pinky lets go first
    for (a, b) in ((1, fr(0.40)), (fr(13.16), REL)):
        if a <= f <= b:
            u = (f - a) / max(1, b - a)
            k = order.index(finger) if finger in order else 3
            start = k / 4.0 * 0.75
            x = np.clip((u - start) / 0.25, 0, 1)
            x = x * x * (3 - 2 * x)
            return tuple(c * (1 - x) + r * x for c, r in zip(grip.CURL, (2.0, 6.0, 3.0)))
    return grip.CURL

GAG_HANDS = list(range(fr(2.15) + 4, fr(2.78) - 4))
def apply_hands():
    for f in HANG_FRAMES:
        orient_frame(f)
        if slide(f) > 0:                      # finger slip: each finger opens in turn (pinky first)
            sc.frame_set(f)
            for sd in ('Left', 'Right'):
                for fg in grip.FINGERS:
                    tgt = curl_for(f, sd, fg)
                    for k in (1, 2, 3):
                        pb = arm.pose.bones[T.bnames[T.j(f'{sd}Hand{fg}{k}')]]
                        dang = tgt[k - 1] - grip.CURL[k - 1]
                        if abs(dang) < 0.1:
                            continue
                        a = np.array(grip._w(arm, pb).translation)
                        nb = T.j(f'{sd}Hand{fg}{k + 1}')
                        b = np.array(grip._w(arm, arm.pose.bones[T.bnames[nb]]).translation) if nb is not None else a + np.array(grip._w(arm, pb).to_3x3().col[1])
                        d = (b - a) / np.linalg.norm(b - a)
                        _, cp = grip._hand_frame(arm, T, sd)
                        ax = np.cross(-cp, d); ax /= np.linalg.norm(ax)
                        grip._rotate_world(arm, pb, Matrix.Rotation(math.radians(dang), 3, Vector(ax.tolist())))
                        pb.keyframe_insert('rotation_quaternion', frame=f)

# final: hang frames from the fitted solve (hands IK-exact), one clean pass of hand/finger keys
GM, Gh = GM_BASE.copy(), Gh_BASE.copy()
GM[_hi], Gh[_hi] = GM_FIT[_hi], Gh_FIT[_hi]
write_man(GM, Gh)
apply_hands()
sc.frame_set(1)
for sd in ('Left', 'Right'):
    hv = grip._hand_verts(meshes, arm, sd); top = hv[hv[:, 1] > L.y + 0.003]
    print(f'AFTER FINAL {sd}: top gap {(top[:, 2].min() - L.z) * 1000:.1f} mm')
for n, m0 in DBG.items():
    m1 = grip._w(arm, arm.pose.bones[T.bnames[T.j(n)]])
    print('DBG', n, 'pos diff mm', round((m1.translation - m0.translation).length * 1000, 2), 'rot diff deg', round(math.degrees(m0.to_quaternion().rotation_difference(m1.to_quaternion()).angle), 2))
# after the release the open hands keep their shape for 0.3 s as he drops (no snap back)
sc.frame_set(REL)
HOLD_B = [T.bnames[T.j(f'{sd}Hand')] for sd in ('Left', 'Right')] + [T.bnames[T.j(f'{sd}Hand{fg}{k}')] for sd in ('Left', 'Right') for fg in grip.FINGERS + ('Thumb',) for k in (1, 2, 3) if T.j(f'{sd}Hand{fg}{k}') is not None]
held = {n: arm.pose.bones[n].rotation_quaternion.copy() for n in HOLD_B}
for f_ in range(REL + 1, REL + 10):
    for n, q in held.items():
        arm.pose.bones[n].rotation_quaternion = q
        arm.pose.bones[n].keyframe_insert('rotation_quaternion', frame=f_)
# keep the grip constant interpolation-safe: after the release, hands relax back over 0.2 s (mocap keys resume)

# upright posture on the standing beats (gag), not on hang/fall/lying
fixes.upright(arm, range(G0 + 4, fr(2.75)))
# hide him after he drops out of sight (shot 8+) and before the flashback copy is used? (man2 is elsewhere)
for o in meshes:                      # he stays visible to the end (still falling on the last frame)
    o.hide_render = False; o.keyframe_insert('hide_render', frame=1)

# ---------------- flashback copy: pose 1 (cheer 'ta-da'), pose 2 (point), facing the camera (-Y)
FL0, FL1 = D_IN[0], D_OUT[1]
POSE_AT = (BACKDROP_AT.x, BACKDROP_AT.y - 0.9)
M2, h2 = clip_arrays(T2, arm2, [dict(clip='wave_hello', start=0.15, end=1.70, speed=0.95),
                                dict(clip='wave', start=3.75, end=4.3, blend=0.45, speed=0.6, hold=0.6)],
                     0.0, POSE_AT, 0.0, plant=True, n=FL1 - FL0 + 1)
G2M = np.repeat(M2[:1], NF, 0); G2h = np.repeat(h2[:1], NF, 0)
G2M[FL0 - 1:FL1] = M2; G2h[FL0 - 1:FL1] = h2
G2M[FL1:] = M2[-1]; G2h[FL1:] = h2[-1]
G2M, G2h = smooth_arrays(G2M, G2h, 1.0)
Pq2 = mocap.target_fk(T2, G2M[FL0 - 1:FL1], G2h[FL0 - 1:FL1])
for k_ in range(FL1 - FL0 + 1):
    g_ = FL0 - 1 + k_
    fwd_ = np.cross(Pq2[k_, T2.j('LeftUpLeg')] - Pq2[k_, T2.j('RightUpLeg')], [0, 0, 1.0]); fwd_ /= np.linalg.norm(fwd_)
    for sd, sg in (('Left', 1), ('Right', -1)):
        R_ = mocap.rot_axis(fwd_, np.radians(3.0 * sg))
        for c_ in (sd + 'UpLeg', sd + 'Leg', sd + 'Foot', sd + 'ToeBase'):
            j_ = T2.j(c_)
            if j_ is not None:
                G2M[g_, j_] = R_ @ G2M[g_, j_]
mocap.write_action(T2, G2M, G2h, 1, 'man2')
fixes.upright(arm2, range(FL0, FL1 + 1))

# ---------------- faces (PLAN timeline) + blinks
def key_expr(ms, name, f):
    cast.key_face(ms, cast.FACES[name], f)

def face_track(ms, plan, blinks):
    prev = None
    for t, name in plan:
        f = fr(t)
        if prev is not None:
            key_expr(ms, prev, max(1, f - 6))          # hold, then ease 0.2 s into the new one
        key_expr(ms, name, f)
        prev = name
    for t in blinks:
        f = fr(t)
        for o in ms:
            sk = o.data.shape_keys
            if not sk:
                continue
            for side in ('Left', 'Right'):
                kb = sk.key_blocks.get('eyeBlink' + side)
                if kb is None:
                    continue
                fc = sk.animation_data.action.fcurves.find(f'key_blocks["eyeBlink{side}"].value')
                base = fc.evaluate(f) if fc else 0.0
                for df, v in ((-2, base), (0, 1.0), (2, base)):
                    kb.value = v; kb.keyframe_insert('value', frame=f + df)

face_track(meshes, [(0.0, 'terror_strain'), (0.40, 'scream'), (1.88, 'bliss'), (2.60, 'shock_o'), (2.90, 'dead'),
                    (7.50, 'excited'), (8.80, 'focused'), (9.40, 'effort'), (10.20, 'smug_quick'), (10.55, 'effort'),
                    (11.70, 'smug_quick'), (11.95, 'effort'), (12.35, 'struggle'), (13.02, 'worried'), (13.16, 'panic'), (13.40, 'terror_strain'), (13.80, 'scream')],   # 13.40-17.00 = shot 1's faces at the same times from the slip
           blinks=[8.3, 10.6])
face_track(meshes2, [(4.45, 'proud'), (6.10, 'smug')], blinks=[5.2, 6.75])

# ---------------- button: click at the first thrust contact, turns grey
PRESS_F = fr(2.30)
props.press(cap, PRESS_F, 4)

# ---------------- flashes in the flashback (3 frames each)
fl_l = bpy.data.lights.new('Flash', 'AREA'); fl_l.size = 0.4; fl_l.color = (1, 1, 1)
fl_o = bpy.data.objects.new('Flash', fl_l); sc.collection.objects.link(fl_o)
fl_o.location = BACKDROP_AT + Vector((0.6, -4.0, 1.7)); sets.look_at(fl_o, BACKDROP_AT + Vector((0, -0.9, 1.3)))
fl_l.energy = 0; fl_l.keyframe_insert('energy', frame=1)
for t in (4.95, 5.65, 6.40, 6.75, 7.20):
    f = fr(t)
    for df, e in ((-1, 0), (0, 2500), (2, 2500), (3, 0)):
        fl_l.energy = e; fl_l.keyframe_insert('energy', frame=f + df)
for fc in fl_l.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        k.interpolation = 'CONSTANT'

# ---------------- save the character facts the camera script needs
info = dict(L=list(L), BUTTON_AT=list(BUTTON_AT), BTN_FACE_Y=BTN_FACE_Y, PHONE_AT=list(PHONE_AT),
            BACKDROP_AT=list(BACKDROP_AT), STAND=list(STAND), REL=REL, R0=R0, PRESS_F=PRESS_F)
hips_track = []
hb = arm.pose.bones[T.bnames[T.j('Hips')]]; hd = arm.pose.bones[T.bnames[T.j('Head')]]
lh = arm.pose.bones[T.bnames[T.j('LeftHand')]]; rh = arm.pose.bones[T.bnames[T.j('RightHand')]]
for f in range(1, NF + 1):
    sc.frame_set(f)
    hips_track.append([list(arm.matrix_world @ hb.head), list(arm.matrix_world @ hd.head),
                       list((arm.matrix_world @ lh.head + arm.matrix_world @ rh.head) / 2)])
info['track'] = hips_track
json.dump(info, open(os.path.join(REPO, 'skyscraper_short', 'scene_info.json'), 'w'))

import camera_path
camera_path.build(info)

sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print('SAVED', OUT_BLEND)
