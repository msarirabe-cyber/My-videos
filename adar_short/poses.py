"""Poses shared by the stills and the shots of the Adar Short."""
import math
import bpy
from mathutils import Vector, Matrix, Quaternion
import kit, lib
from kit import fwd, left

def sit(a, seat, yaw, hands='thighs', lean=0.0):
    """Seated on a bench: seat = point on the seat top under the hips (world). Feet flat on the floor."""
    F, L = fwd(yaw), left(yaw)
    a.reset()
    hip_up = 0.125
    hips = seat + Vector((0, 0, hip_up)) + F * 0.02
    a.place(hips, yaw, -0.06 + lean)
    for s, sg in (('L', 1), ('R', -1)):
        th = a.P(s + 'thigh')
        tl = (a.P(s + 'shin') - a.P(s + 'thigh')).length
        knee = th + F * tl * 0.97 + L * sg * 0.03
        ank = Vector((knee.x, knee.y, 0)) + F * 0.06 + Vector((0, 0, a.ankle_h[s] + 0.012))
        a.leg(s, ank, F, knee_dir=F + Vector((0, 0, 0.3)))
    if hands == 'thighs':
        for s, sg in (('L', 1), ('R', -1)):
            knee = a.P(s + 'shin')
            w = a.P(s + 'thigh').lerp(knee, 0.62) + Vector((0, 0, 0.075)) + L * sg * 0.0
            a.arm_ik(s, w, L * sg * 0.8 - F * 0.3 + Vector((0, 0, -0.3)))
            a.hand(s, (F + Vector((0, 0, -0.35))).normalized(), Vector((0, 0, -1)))
            a.curl(s, 0.3, thumb=0.2)

def hold_book(a, yaw, book_center, book_rot, W, curl=0.0):
    """Both hands hold the open book at its outer edges: palms on the back covers, fingers under,
    thumbs over the page edges. book_rot: 3x3 rotation of the book (x across, y up the page, z out)."""
    F, L = fwd(yaw), left(yaw)
    bx = book_rot.col[0].normalized(); by = book_rot.col[1].normalized(); bz = book_rot.col[2].normalized()
    for s, sg in (('L', 1), ('R', -1)):
        # actor's left hand on the side of the book toward the actor's left
        ex = bx if bx.dot(L) * sg > 0 else -bx
        edge = book_center + ex * (W * 0.95) - bz * 0.045 - by * 0.01
        a.arm_ik(s, edge + ex * 0.03 - F * 0.0, L * sg * 0.9 + Vector((0, 0, -0.6)))
        fdir = (-ex * 0.75 + by * 0.25 - bz * 0.12).normalized()      # fingers reach in across the back cover
        palm = bz.copy()                                  # palm faces the cover (toward the reader)
        a.hand(s, fdir, palm)
        a.curl(s, curl, thumb=-0.15)                        # fingers flat on the back cover, thumb along the side edge

def shrug(a, yaw, u):
    """Hands out, palms up, shoulders lifted (u in 0..1)."""
    F, L = fwd(yaw), left(yaw)
    for s, sg in (('L', 1), ('R', -1)):
        hang = a.P('hips') + L * sg * 0.24 + Vector((0, 0, -0.12))
        out = a.P('hips') + L * sg * 0.42 + F * 0.22 + Vector((0, 0, 0.08))
        a.arm_ik(s, hang.lerp(out, u), L * sg + Vector((0, 0, -0.6)))
        if u > 0.05:
            a.hand(s, (L * sg * 0.6 + F * 0.8).normalized(), Vector((0, 0, 1)).lerp(-L * sg, 1 - u).normalized())
        a.curl(s, 0.15, thumb=0.1)
        a.move(s + 'clav', Vector((0, 0, 0.025 * u)))

def run_upper(a, f, yaw, sw):
    """Running arms: elbows bent ~90 degrees, pumping opposite to the legs, loose fists."""
    F, L = fwd(yaw), left(yaw)
    for s, sg, k in (('L', 1, -1), ('R', -1, 1)):
        ph = sw * k
        sh = a.P(s + 'arm')
        w = sh + Vector((0, 0, -0.33)) + F * (0.22 * ph + 0.12) + L * sg * 0.06 + Vector((0, 0, 0.12 * max(0, ph)))
        a.arm_ik(s, w, -F * 0.6 + L * sg * 0.5 + Vector((0, 0, -0.3)))
        a.hand(s, (F + Vector((0, 0, 0.4))).normalized(), -L * sg)
        a.curl(s, 0.75, thumb=0.5)

def run(a, start, yaw, f0, f1, speed, step=8, stance=4, phase=0, look=None, upper=None, sound=None, decel_from=None, decel_len=24, ground=None):
    """Running: one foot on the ground at a time (short stance under the hips, flight in between), planted
    feet never slide; arms pump opposite to the legs. speed in m/s; optional deceleration to a stop."""
    F, L = fwd(yaw), left(yaw)
    v = speed / 24.0
    def dist(f):
        if decel_from is None or f <= decel_from: return v * (f - f0)
        u = min(1.0, (f - decel_from) / decel_len)
        return v * (decel_from - f0) + v * decel_len * (u - u * u / 2)
    def path(f): return Vector(start) + F * dist(f)
    plants = {'L': [], 'R': []}
    k = 0; t = f0 - 2 * step + phase
    while t <= f1 + 2 * step:
        s = 'L' if k % 2 == 0 else 'R'; sg = 1 if s == 'L' else -1
        p = path(t + stance / 2) + L * sg * 0.085; p.z = ground(p.x, p.y) if ground else 0.0
        plants[s].append((t, p)); k += 1; t += step
    a.reset(); hip_above = a.hip_h - (a.P('Lthigh').z + a.P('Rthigh').z) / 2
    def foot(s, f):
        lst = plants[s]
        for i, (tk, pk) in enumerate(lst):
            if tk <= f <= tk + stance: return pk.copy(), True, 0.0
            if i + 1 < len(lst) and tk + stance < f < lst[i + 1][0]:
                t0_, t1_ = tk + stance, lst[i + 1][0]; u = (f - t0_) / (t1_ - t0_)
                q = pk.lerp(lst[i + 1][1], u * u * (3 - 2 * u))
                q.z += 0.17 * math.sin(math.pi * u) * (1.0 if (lst[i + 1][1] - pk).length > 0.3 else 0.2)
                q -= F * 0.12 * math.sin(math.pi * u) * (1 - u)
                return q, False, u
        return lst[0][1].copy(), True, 0.0
    for f in range(f0, f1 + 1):
        a.reset()
        hp = path(f)
        fl, pl_l, ul = foot('L', f); fr, pl_r, ur = foot('R', f)
        moving = (path(f + 1) - path(f)).length > 0.002
        want = a.hip_h * (0.95 if moving else 0.985) + (0.025 * (1 - math.cos(2 * math.pi * ((f - f0 - phase) % step) / step)) if moving else 0)
        lim = 9.0
        for s, fp, pl in (('L', fl, pl_l), ('R', fr, pl_r)):
            if pl:
                d = (Vector((fp.x, fp.y, 0)) - Vector((hp.x, hp.y, 0))).length
                Lg = a.leg_len[s] * 0.985
                lim = min(lim, fp.z + a.ankle_h[s] + math.sqrt(max(0.0, Lg * Lg - d * d)) + hip_above)
        hz = min(want, lim - 0.01)
        a.place(Vector((hp.x, hp.y, hz)), yaw, 0.17 if moving else 0.03)
        for s, fp in (('L', fl), ('R', fr)):
            ank = fp.copy(); ank.z += a.ankle_h[s] + getattr(a, 'sole', 0.012)
            a.leg(s, ank, F)
        ph = math.sin(2 * math.pi * ((f - f0 - phase) / (2 * step))) * (1.0 if moving else 0.0)
        if upper: upper(a, f, yaw, ph)
        else: run_upper(a, f, yaw, ph)
        a.look(look(f) if look else F + Vector((0, 0, -0.05)))
        a.commit(f)
    if sound is not None:
        for s in plants:
            for tk, pk in plants[s]:
                if f0 <= tk <= f1: sound.append(tk)
    return path

def celebrate(a, yaw, f, f0):
    """Both fists up in a V, a little bounce."""
    F, L = fwd(yaw), left(yaw)
    u = min(1.0, max(0.0, (f - f0) / 5.0)); u = u * u * (3 - 2 * u)
    for s, sg in (('L', 1), ('R', -1)):
        sh = a.P(s + 'arm')
        hang = a.P('hips') + L * sg * 0.22 + Vector((0, 0, -0.1))
        up = sh + Vector((0, 0, 0.5)) + L * sg * 0.22 + F * 0.08
        a.arm_ik(s, hang.lerp(up, u), L * sg * 0.7 - F * 0.4)
        a.hand(s, (Vector((0, 0, 1)) + L * sg * 0.3).normalized(), F)
        a.curl(s, 0.35 + 0.55 * u, thumb=0.6)

def head_scratch(a, yaw, u):
    """Confused: right hand to the side of the head (fingers at the temple), left arm hanging."""
    F, L = fwd(yaw), left(yaw)
    hang = a.P('hips') - L * 0.22 + Vector((0, 0, -0.1))
    tgt = a.P('head') - L * 0.16 + F * 0.02 + Vector((0, 0, 0.02))
    a.arm_ik('R', hang.lerp(tgt, u), -L * 0.8 - F * 0.3 + Vector((0, 0, -0.3)))
    if u > 0.1: a.hand('R', (Vector((0, 0, 1)) * 0.7 + L * 0.5).normalized(), L)
    a.curl('R', 0.25, thumb=0.2)
