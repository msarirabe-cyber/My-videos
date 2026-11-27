"""Body animation (CMU mocap per shot, hard cuts) + roller-pole layout + two-hand pole grip IK
for The Fool. All arrays are per frame 1..NF (index f-1)."""
import os, sys, math, numpy as np, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
import mocap, rig, fingers
import props as PR, set as S
from mocap import target_fk, rot_axis, slerp_mats, swing, two_bone_ik
from rig import F, NF, SHOTS, ease
from mathutils import Vector

UP = np.array([0, 0, 1.0])
ISLAND = 1.0            # unpainted corner island (m from both walls) where he ends up
CORNER = np.array([S.X0, S.Y0])


def frames(i):
    a, b = SHOTS[i - 1]
    return F(a), (F(b) - 1 if i < len(SHOTS) else NF)


def hvec(h):
    h = math.radians(h); return np.array([math.sin(h), -math.cos(h), 0.0])


def norm(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


# ------------------------------------------------------------------ shot plan
# (clip, start s, speed, at xy, heading deg)   heading: facing (sin h, -cos h)
PLAN = {
    1: ('idle_still', 2.0, 0.9, (-1.05, 1.30), 0),
    2: ('mop_floor', 1.25, 1.0, (-1.60, 1.15), 180),
    3: ('walk_backward', 1.0, 1.0, (-1.55, 0.95), 180),
    4: ('idle_still', 5.0, 0.9, (S.X0 + 0.45, S.Y0 + 0.47), 168),
    5: ('careful_step', 1.5, 1.0, (S.X0 + 0.45, S.Y0 + 0.40), 168),
    6: ('wait_bus', 1.0, 0.8, None, 135),
    7: ('idle_still', 3.0, 0.9, (S.X0 + 0.62, S.Y0 + 0.62), 315),
    8: ('walk_backward_turn', 4.25, 1.0, (S.X0 + 0.55, S.Y0 + 0.55), 143),
}


def shot_motion(arm, i):
    clip, st, sp, at, hd = PLAN[i]
    f0, f1 = frames(i); n = f1 - f0 + 1
    if at is None:
        at = corner_lean_spot(hd)
    if i == 5:
        # careful step: foot goes forward over the wet paint, hesitates, comes back (clip played back reversed)
        nf = 24
        seq = mocap.Sequence(fps=30); seq.add(clip, start=st, end=st + (nf + 2) / 30.0, blend=0.0)
        res = mocap.apply(arm, seq, start_frame=1, at=at, heading=hd)
        Mf, Hf = res.M[:nf], res.hips[:nf]
        t = np.linspace(0, 1, n)
        idx = np.where(t < 0.45, ease(t / 0.45) * (nf - 1),
                       np.where(t < 0.62, (nf - 1) - 1.5 * ((t - 0.45) / 0.17), (nf - 2.5) * (1 - ease((t - 0.62) / 0.38))))
        lo = np.floor(idx).astype(int); hi = np.minimum(lo + 1, nf - 1); w = idx - lo
        M = np.stack([slerp_mats(Mf[lo[k]][None], Mf[hi[k]][None], np.array([w[k]]))[0] for k in range(n)])
        H = Hf[lo] * (1 - w[:, None]) + Hf[hi] * w[:, None]
        T = res.T
    else:
        seq = mocap.Sequence(fps=30); seq.add(clip, start=st, end=st + (n + 2) / 30.0 * sp, speed=sp, blend=0.0)
        res = mocap.apply(arm, seq, start_frame=1, at=at, heading=hd)
        M, H = res.M, res.hips
        if len(M) < n:
            k = n - len(M); M = np.concatenate([M, np.repeat(M[-1:], k, 0)]); H = np.concatenate([H, np.repeat(H[-1:], k, 0)])
        M, H = M[:n].copy(), H[:n].copy(); T = res.T
    H = H.copy(); H[:, :2] += np.array(at) - H[0, :2]
    if i == 5:
        H[:, 2] += 0.026          # the crouched careful-step clip sinks the shoes ~2 cm into the floor
    return T, M, H, at


def corner_lean_spot(hd):
    """hips xy so his upper back rests in the window/left-wall corner facing heading hd"""
    return tuple(CORNER + np.array([0.27, 0.27]))


# ------------------------------------------------------------------ body helpers
def body_axes(T, P):
    """per-frame right / fwd from the hip joints"""
    r = P[:, T.map['RightUpLeg']] - P[:, T.map['LeftUpLeg']]; r[:, 2] = 0; r = norm(r)
    return r, np.cross(UP[None], r)


def smooth(x, s):
    return mocap.smooth(x, s, axis=0) if s > 0 else x


def descendants(T, i):
    return rig.descendants(T, i)


def arm_ik_pole(T, M, hips, side, target, pole_dir, w):
    """two-bone arm IK with an explicit elbow direction (world vector per frame), blended by w"""
    P = target_fk(T, M, hips)
    ia, ie, ih = T.map[side + 'Arm'], T.map[side + 'ForeArm'], T.map[side + 'Hand']
    sh, el, wr = P[:, ia], P[:, ie], P[:, ih]
    tgt = wr * (1 - w[:, None]) + target * w[:, None]
    hint = el + pole_dir * 0.5
    hint = hint * w[:, None] + (el + (el - (sh + wr) / 2) * 2.0) * (1 - w[:, None])
    new_el, new_wr = two_bone_ik(sh, el, wr, tgt, hint)
    M = M.copy()
    R1 = swing(el - sh, new_el - sh)
    el1 = sh + np.einsum('fij,fj->fi', R1, el - sh); wr1 = el1 + np.einsum('fij,fj->fi', R1, wr - el)
    R2 = swing(wr1 - el1, new_wr - el1)
    for j in [ia] + descendants(T, ia):
        M[:, j] = R1 @ M[:, j]
    for j in [ie] + descendants(T, ie):
        M[:, j] = R2 @ M[:, j]
    return M


def spine_pitch(T, M, H, deg):
    """bend the upper body forward (+) about the body's right axis, shared over the spine"""
    P = target_fk(T, M, H)
    r = P[:, T.map['RightUpLeg']] - P[:, T.map['LeftUpLeg']]; r[:, 2] = 0; r = norm(r)
    for bone, share in (('Spine', 0.35), ('Spine1', 0.35), ('Spine2', 0.3)):
        ib = T.j(bone)
        if ib is None: continue
        R = rot_axis(r, np.radians(deg * share))
        for j in [ib] + descendants(T, ib):
            M[:, j] = R @ M[:, j]
    return M


def set_hand(T, M, side, Rnew, w):
    ih = T.map[side + 'Hand']
    R = slerp_mats(M[:, ih], Rnew, w)
    D = R @ np.swapaxes(M[:, ih], -1, -2)
    M[:, ih] = R
    for j in descendants(T, ih):
        M[:, j] = D @ M[:, j]
    return M


class HandRest:
    """rest-pose hand frame from the finger bones (the Fool's hand bone axis does not follow his
    mesh fingers): Y0 wrist->middle knuckle, TH0 pinky->index knuckle (thumb side), P0 palm side"""
    def __init__(self, arm, T, side):
        s = side[0]
        ih = T.map[side + 'Hand']
        R0 = T.R[ih]; self.R0 = R0
        Hh = T.H[ih]; m1 = T.H[T.bi['middle1.' + s]]; i1 = T.H[T.bi['index1.' + s]]; p1 = T.H[T.bi['pinky1.' + s]]
        Y0 = m1 - Hh; self.Lk = np.linalg.norm(Y0); Y0 /= self.Lk
        th = i1 - p1; th -= Y0 * (th @ Y0); th /= np.linalg.norm(th)
        pb = arm.pose.bones['middle3.' + s]
        bpy.context.view_layer.update(); t0 = np.array(arm.matrix_world @ pb.tail)
        cs = 1 if s == 'R' else -1
        fingers.curl(arm, s, {'middle': (-60 * cs, -60 * cs, -40 * cs)})
        bpy.context.view_layer.update(); t1 = np.array(arm.matrix_world @ pb.tail)
        fingers.curl(arm, s, {'middle': (0, 0, 0)}); bpy.context.view_layer.update()
        Mh = arm.matrix_world @ arm.pose.bones['hand.' + s].matrix
        dl = np.array(Mh.to_3x3().normalized().inverted() @ Vector(tuple(t1 - t0)))
        p = R0 @ dl; p -= Y0 * (p @ Y0); p -= th * (p @ th); p /= np.linalg.norm(p)
        self.Y0, self.TH0, self.P0 = Y0, th, p
        self.L = self.Lk
        self.B0 = np.stack([self.Y0, self.TH0, self.P0], 1)
        print('HandRest', side, 'knuckle dist', round(self.Lk, 3), 'orth', round(float(np.cross(Y0, th) @ p), 3))


def grip_pose(hr, f_dir, th_dir, g):
    """hand world rotation + wrist position for a power grip around the pole at g:
    fingers along f_dir (perp. to the pole), thumb side th_dir (along the pole)"""
    f_dir = norm(f_dir); th_dir = norm(th_dir)
    sgn = np.sign(np.dot(hr.P0, np.cross(hr.Y0, hr.TH0)))
    p = sgn * np.cross(f_dir, th_dir)
    B = np.stack([f_dir, th_dir, p], -1)                      # [F,3,3] columns
    R = B @ hr.B0.T @ hr.R0
    wrist = g - f_dir * (0.88 * hr.L) - p * (PR.POLE_R + 0.017)
    return R, wrist, p


GRIP_CURL = (-72, -82, -58); GRIP_THUMB = (-25, -40, -45)
RELAX = (-18, -22, -15)


# ------------------------------------------------------------------ roller layout per shot
REACH = 0.52          # shoulder -> grip centre the arm can reach comfortably (arm 0.465 + hand)


def _dirs():
    out = []
    for el in np.radians(np.arange(22, 80, 3)):
        for az in np.radians(np.arange(0, 360, 4)):
            out.append([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    return np.array(out)
DIRS = _dirs()


def pole_cost(a, U, SR, SL, chest, fwd, dR, dL):
    """cost of pole directions U[n,3] from axle a: hands must reach, pole in front of the chest"""
    GR = a + U * dR; GL = a + U * dL
    eR = np.linalg.norm(GR - SR, axis=1) - REACH; eL = np.linalg.norm(GL - SL, axis=1) - REACH
    c = 400 * (np.maximum(eR, 0) ** 2 + np.maximum(eL, 0) ** 2)
    # comfortable: hands not jammed into the shoulders
    c += 20 * (np.maximum(0.25 - np.linalg.norm(GR - SR, axis=1), 0) ** 2 + np.maximum(0.25 - np.linalg.norm(GL - SL, axis=1), 0) ** 2)
    # the pole must stay in front of the torso (grip points ahead of the chest plane)
    c += 60 * (np.maximum(0.16 - (GR - chest) @ fwd, 0) ** 2 + np.maximum(0.16 - (GL - chest) @ fwd, 0) ** 2)
    # each hand stays on its own side of the body and well in front of the chest (no arm inside the torso)
    rgt = np.cross(fwd, UP)
    c += 300 * (np.maximum(0.02 - (GR - chest) @ rgt, 0) ** 2 + np.maximum((GL - chest) @ rgt - 0.06, 0) ** 2)
    c += 200 * (np.maximum(0.24 - (GR - chest) @ fwd, 0) ** 2 + np.maximum(0.24 - (GL - chest) @ fwd, 0) ** 2)
    # grips not jammed into the chest (forearms would go into the torso)
    c += 60 * (np.maximum(0.30 - np.linalg.norm(GR - chest, axis=1), 0) ** 2 + np.maximum(0.30 - np.linalg.norm(GL - chest, axis=1), 0) ** 2)
    # the whole pole keeps clear of the torso / head (segment hips -> head top, radius ~0.2)
    if TORSO is not None:
        h0, h1 = TORSO
        ax = h1 - h0; L2 = ax @ ax
        for t in np.linspace(0.45, PR.POLE_TOP, 12):
            q = a + U * t
            s_ = np.clip(((q - h0) @ ax) / L2, 0, 1)
            dd = np.linalg.norm(q - (h0 + s_[:, None] * ax), axis=1)
            c += 40 * np.maximum(0.21 - dd, 0) ** 2
    return c


TORSO = None


def solve_pole(a, SR, SL, chest, fwd, dR=PR.GRIP_R_Z, dL=PR.GRIP_L_Z):
    c = pole_cost(a, DIRS, SR, SL, chest, fwd, dR, dL)
    k = np.argmin(c); return DIRS[k], c[k]


def roller_layout(T, M, H, out):
    """per frame: axle centre a, pole dir u, axle dir x, grip distances (dL, dR), hold weight"""
    P = target_fk(T, M, H)
    right, fwd = body_axes(T, P)
    right_s, fwd_s = norm(smooth(right, 3)), norm(smooth(fwd, 3))
    hip = smooth(P[:, T.map['Hips']], 2)
    ch = smooth(P[:, T.map['Spine2']], 2)
    a = np.zeros((NF, 3)); u = np.zeros((NF, 3)); x = np.zeros((NF, 3))
    dR = np.full(NF, PR.GRIP_R_Z); dL = np.full(NF, PR.GRIP_L_Z); hold = np.ones(NF)
    R_ = PR.ROLLER_R
    t = (np.arange(NF)) / 30.0
    for i in range(1, 9):
        f0, f1 = frames(i); sl = slice(f0 - 1, f1)
        k = (f0 + f1) // 2 - 1
        SR, SL = P[:, T.map['RightArm']], P[:, T.map['LeftArm']]
        if i in (1, 2, 3, 4, 5):
            # roller spot relative to the body: search (forward, sideways) at mid-shot for the easiest grip
            best = None
            for fd in np.arange(0.25, 1.25, 0.05):
                for lt in np.arange(-0.75, 0.35, 0.05):
                    ak = hip[k] + fwd_s[k] * fd + right_s[k] * lt; ak[2] = R_
                    globals()['TORSO'] = (hip[k], P[k, T.map['Head']] + UP * 0.12)
                    uk, ck = solve_pole(ak, SR[k], SL[k], ch[k], fwd_s[k])
                    ck += 0.15 * (fd - 0.8) ** 2 + 0.1 * (lt + 0.25) ** 2
                    if best is None or ck < best[0]: best = (ck, fd, lt)
            _, fd, lt = best
            print('shot', i, 'roller at fwd %.2f side %.2f cost %.4f' % (fd, lt, best[0]))
            tt = t[sl] - t[f0 - 1]
            if i in (1, 4, 5):          # planted
                ak = hip[k] + fwd_s[k] * fd + right_s[k] * lt; ak[2] = R_
                a[sl] = ak
            else:                       # strokes: push/pull along the rolling direction, fanning sideways
                if i == 2:
                    ang = np.radians(np.interp(tt, [0, tt[-1]], [-14, 14])); push = 0.13 * np.sin(2 * math.pi * tt / 0.85 - 1.2)
                else:
                    ang = np.radians(24 * np.sin(2 * math.pi * tt / 1.25)); push = 0.07 * np.sin(2 * math.pi * tt / 0.62)
                rel = fwd_s[sl] * fd + right_s[sl] * lt
                ca, sa = np.cos(ang)[:, None], np.sin(ang)[:, None]
                # rotate the spot about the body (fan) and push along its direction
                rf = (rel * fwd_s[sl]).sum(1, keepdims=True); rr = (rel * right_s[sl]).sum(1, keepdims=True)
                rot = fwd_s[sl] * (rf * ca - rr * sa) + right_s[sl] * (rf * sa + rr * ca)
                rdir = norm(rot * np.array([1, 1, 0]))
                a[sl] = hip[sl] + rot + rdir * push[:, None]; a[sl, 2] = R_
            global TORSO
            for kk in range(f0 - 1, f1):
                TORSO = (hip[kk], P[kk, T.map['Head']] + UP * 0.12)
                u[kk], _ = solve_pole(a[kk], SR[kk], SL[kk], ch[kk], fwd_s[kk])
            TORSO = None
            u[sl] = norm(smooth(u[sl], 2.0))
            if i in (2, 3):
                x[sl] = norm(np.cross(norm((a[sl] - hip[sl]) * np.array([1, 1, 0])), u[sl]))
            else:
                x[sl] = norm(np.cross(UP[None], u[sl]))
        elif i in (6, 8):             # leaned against the left wall, hands free
            ax = np.array([S.X0 + 0.34, S.Y0 + 1.30, R_])
            top_x = S.X0 + PR.POLE_R + 0.003
            hz = math.sqrt(PR.POLE_TOP ** 2 - (ax[0] - top_x) ** 2)
            uu = norm(np.array([top_x - ax[0], 0.0, hz]))
            a[sl] = ax; u[sl] = uu; x[sl] = [0, 1.0, 0]
            hold[sl] = 0
        elif i == 7:                  # back-scrubber: roller on the seat, pole up behind his back
            dL[sl] = 0.40; dR[sl] = 0.80
            seat = out['seat'][sl]                       # world seat surface point per frame (from the mesh)
            back = -fwd_s[sl]
            tt = t[sl] - t[f0 - 1]
            roll = np.where((tt > 0.55) & (tt < 1.65), 0.07 * np.sin(2 * math.pi * (tt - 0.55) / 0.55), 0.0)
            a[sl] = seat + back * (R_ + 0.003) + UP * roll[:, None]
            u[sl] = norm(UP * 0.93 + back[:] * 0.30 + right_s[sl] * 0.10)
            x[sl] = right_s[sl]
    # x must be perpendicular to u
    x = norm(x - u * np.sum(x * u, 1, keepdims=True))
    return dict(a=a, u=u, x=x, dL=dL, dR=dR, hold=hold, right=right_s, fwd=fwd_s)


def seat_points(T, M, H, seat_rest):
    """seat surface point per frame: the rest-pose seat vertex carried by the pelvis"""
    P = target_fk(T, M, H)
    ih = T.map['Hips']
    Rh = M[:, ih] @ T.R[ih].T
    off = seat_rest - T.H[ih]
    return P[:, ih] + np.einsum('fij,j->fi', Rh, off)


def animate(o):
    arm = o['fool']['arm']
    Ms, Hs, Tt = [], [], None
    ats = {}
    for i in range(1, 9):
        T, M, H, at = shot_motion(arm, i)
        Ms.append(M); Hs.append(H); Tt = T; ats[i] = at
    T = Tt
    M = np.concatenate(Ms); H = np.concatenate(Hs)
    assert len(M) == NF, len(M)
    M = rig.limit_neck(T, M, 16.0)
    fr = np.arange(1, NF + 1)
    ins = lambda i: ((fr >= frames(i)[0]) & (fr <= frames(i)[1])).astype(float)

    # ---------------- head / torso acting layers (allowed on top of mocap)
    tt = (fr - 1) / 30.0
    yaw = np.zeros(NF); pitch = np.zeros(NF)
    # 1: proud chin up
    pitch += -9 * ins(1)
    # 2/3: looks down at the roller
    pitch += 22 * ins(2) + 18 * ins(3)
    # 4: looks at the far door, realises: head pulls back at 6.55 s
    k4 = ease((tt - 6.50) / 0.18) * (1 - 0.4 * ease((tt - 6.9) / 0.4))
    pitch += ins(4) * (-4 - 10 * k4)
    # 5: looks down at the wet floor ahead of his foot
    pitch += 24 * ins(5)
    # 6: bored: head tilts back against the wall on the sigh (9.65-10.3), then rolls aside
    s6 = ease((tt - 9.55) / 0.35) * (1 - 0.5 * ease((tt - 10.15) / 0.4))
    pitch += ins(6) * (-16 * s6 + 4)
    # 7: looks back over the shoulder at the seat; nod pleased at 12.3-12.7
    nod = np.where((tt > 12.25) & (tt < 12.75), 9 * np.sin(2 * math.pi * (tt - 12.25) / 0.25) ** 2, 0)
    yaw += ins(7) * 38; pitch += ins(7) * (14 + nod)
    # 8: proud look back over the shoulder after the turn (from 13.9 s)
    k8 = ease((tt - 13.75) / 0.4)
    yaw += ins(8) * (-55 * k8); pitch += ins(8) * (-8 * k8)
    M = rig.head_layer(T, M, H, smooth(yaw, 2), smooth(pitch, 2))
    tw = ins(7) * 22 + ins(8) * (-20 * k8)
    M = rig.spine_twist(T, M, H, smooth(tw, 2))

    # ---------------- leaning into the pole while holding it (shots 1-5)
    lean = smooth(ins(1) * 18 + ins(2) * 28 + ins(3) * 26 + ins(4) * 16 + ins(5) * 12, 1.0)
    M = spine_pitch(T, M, H, lean)
    # ---------------- roller + grips
    o['seat'] = seat_points(T, M, H, o['fool']['seat_rest'])
    lay = roller_layout(T, M, H, o)
    a, u, hold = lay['a'], lay['u'], lay['hold']
    gR = a + u * lay['dR'][:, None]; gL = a + u * lay['dL'][:, None]
    hrs = {s: HandRest(arm, T, s) for s in ('Right', 'Left')}
    P = target_fk(T, M, H)
    right, fwd = lay['right'], lay['fwd']
    for side, g in (('Right', gR), ('Left', gL)):
        hr = hrs[side]
        ie, ih = T.map[side + 'ForeArm'], T.map[side + 'Hand']
        # elbow direction: out to the side and down (normal); up/forward for the over-shoulder hand in shot 7
        sgn = 1 if side == 'Right' else -1
        pole = norm(right * sgn * 0.8 - UP * 0.6 - fwd * 0.2)
        if side == 'Right':
            pole[ins(7) > 0] = norm(UP * 0.9 + fwd[ins(7) > 0] * 0.3 + right[ins(7) > 0] * 0.2)
        else:
            pole[ins(7) > 0] = norm(-right[ins(7) > 0] * 0.9 - UP * 0.2 + fwd[ins(7) > 0] * 0.1)
        # first pass: put the wrist near the grip so the forearm direction is right
        M = arm_ik_pole(T, M, H, side, g - (g - P[:, ih]) * 0.0, pole, hold)
        for it in range(3):
            P = target_fk(T, M, H)
            fa = P[:, ih] - P[:, ie]
            f_dir = fa - u * np.sum(fa * u, 1, keepdims=True)
            # thumb toward the roller for the lower (left) hand, toward the pole end for the upper hand
            th = -u if side == 'Left' else u
            Rn, wrist, p = grip_pose(hr, smooth(f_dir, 1.5), th, g)
            M = arm_ik_pole(T, M, H, side, wrist, pole, hold)
            M = set_hand(T, M, side, Rn, hold)
    # ---------------- shot 6: arms crossed over the chest (right forearm in front, left tucked under it)
    w6 = smooth(ins(6), 0.0)
    if w6.any():
        P = target_fk(T, M, H)
        chest = P[:, T.map['Spine2']]
        for side in ('Left', 'Right'):
            sgn = 1 if side == 'Right' else -1
            # wrist rests on the other forearm, near the other elbow
            spot = chest - right * sgn * 0.07 + fwd * (0.19 if side == 'Right' else 0.15) - UP * (0.13 if side == 'Right' else 0.10)
            pole = norm(right * sgn * 0.75 - UP * 0.6 + fwd * 0.1)
            M = arm_ik_pole(T, M, H, side, spot, pole, w6)
            P = target_fk(T, M, H)
            f_dir = norm(-right * sgn * 0.85 - fwd * 0.25)
            th_dir = UP[None] - f_dir * np.sum(UP[None] * f_dir, 1, keepdims=True)
            Rn, _, _ = grip_pose(hrs[side], f_dir, th_dir, P[:, T.map[side + 'Hand']])
            M = set_hand(T, M, side, Rn, w6)
    M = rig.limit_neck(T, M, 40.0)
    # write action
    class R_: pass
    res = R_(); res.T = T; res.M = M; res.hips = H; res.frames = (1, NF)
    res.action = arm.animation_data.action if arm.animation_data else None
    mocap.write_action(T, M, H, 1, 'fool_paint')
    # fingers: grip while holding, relaxed otherwise (crossed arms: hands lightly curled on the arm)
    for f in range(1, NF + 1):
        for s, cs in (('R', 1), ('L', -1)):
            if hold[f - 1] > 0.5:
                fc = {k: tuple(c * cs for c in GRIP_CURL) for k in ('index', 'middle', 'ring', 'pinky')}
                fc['thumb'] = tuple(c * cs for c in GRIP_THUMB)
            else:
                fc = {k: tuple(c * cs * (1 + 0.15 * j) for c in RELAX) for j, k in enumerate(('index', 'middle', 'ring', 'pinky'))}
                fc['thumb'] = tuple(c * cs * 0.5 for c in RELAX)
            fingers.curl(arm, s, fc, frame=f)
    res.lay = lay; res.ats = ats
    return res
