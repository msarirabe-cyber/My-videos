"""CLAUDE.md 10.2 joint limits for the New Fool's MakeHuman 'default' rig.
install(rig): adds a 'Limit Rotation' constraint (LOCAL space) to every body joint. For each bone the local axis that
            matches the anatomical motion (flexion / sideways / twist) and its sign are found from the REST pose
            (so the MakeHuman A-pose with slightly bent elbows is handled), then the anatomical range is converted to
            local Euler limits. Hinges (elbow, knee, finger joints) only bend one way; they can't over-straighten > 5 deg.
            Ball joints (shoulder) only get their twist limited - an Euler box can't describe a 180 deg cone without
            cutting off real poses.
angles(rig): anatomical angles of the evaluated pose (deg) for the scripted checks:
            elbow/knee bend (negative = bent backwards), wrist flex/extension/deviation, ankle, head roll vs shoulders."""
import math
import numpy as np
from mathutils import Vector, Matrix

D = math.radians
LAT = Vector((1, 0, 0))      # character's left (he faces -Y)
FWD = Vector((0, -1, 0))
UP = Vector((0, 0, 1))


def _rest(rig, name):
    b = rig.data.bones[name]
    m = b.matrix_local.to_3x3()
    return b, m, (b.tail_local - b.head_local).normalized()


def _tail_move(m, d, k, ang=5.0):
    """direction the bone's tail moves for +ang about local axis k"""
    ax = m.col[k].normalized()
    return (Matrix.Rotation(D(ang), 3, ax) @ d) - d


def _axis_for(m, d, want):
    """local axis (0 or 2) whose + rotation moves the tail most along `want`; returns (k, sign)"""
    best = None
    for k in (0, 2):
        mv = _tail_move(m, d, k)
        s = mv.normalized().dot(want.normalized()) if mv.length > 1e-9 else 0
        if best is None or abs(s) > abs(best[1]):
            best = (k, s)
    return best[0], (1 if best[1] > 0 else -1)


STRICT = set()          # (bone, axis) hinge axes that are never widened


def _set(con, k, lo, hi):
    lo, hi = D(lo), D(hi)
    if k == 0:
        con.use_limit_x = True; con.min_x, con.max_x = lo, hi
    elif k == 1:
        con.use_limit_y = True; con.min_y, con.max_y = lo, hi
    else:
        con.use_limit_z = True; con.min_z, con.max_z = lo, hi


def _signed(k_sign, lo, hi):
    """range [lo, hi] along + anatomical direction -> local range on an axis with sign s"""
    k, s = k_sign
    return (k, lo, hi) if s > 0 else (k, -hi, -lo)


def _con(rig, bn):
    pb = rig.pose.bones[bn]
    for c in list(pb.constraints):
        if c.type == 'LIMIT_ROTATION':
            pb.constraints.remove(c)
    c = pb.constraints.new('LIMIT_ROTATION')
    c.name = "Limit 10.2"; c.owner_space = 'LOCAL'
    try:
        c.use_legacy_behavior = False
    except Exception:
        pass
    return c


def _bend(a, b):
    return math.degrees(a.angle(b)) if a.length > 1e-9 and b.length > 1e-9 else 0.0


def _palm_normal(rig, side):
    """unit vector out of the palm (rest)"""
    B = rig.data.bones
    h = B[f"{side}Hand"].head_local; i = B[f"{side}HandIndex1"].head_local; p = B[f"{side}HandPinky1"].head_local
    n = (i - h).cross(p - h).normalized()
    return n if side == "Left" else -n


def widen(rig, observed, pad=3.0):
    """never cut clean library motion: each non-hinge limit is widened to the observed range (+pad);
    hinge flexion axes (elbow, knee, fingers) stay strictly anatomical. Returns the widened axes."""
    out = {}
    for pb in rig.pose.bones:
        ob = observed.get(pb.name)
        if not ob:
            continue
        for c in pb.constraints:
            if c.type != 'LIMIT_ROTATION':
                continue
            for k, ax in enumerate("xyz"):
                if not getattr(c, f"use_limit_{ax}") or (pb.name, k) in STRICT:
                    continue
                lo, hi = math.degrees(getattr(c, f"min_{ax}")), math.degrees(getattr(c, f"max_{ax}"))
                olo, ohi = ob["lo"][k] - pad, ob["hi"][k] + pad
                nlo, nhi = min(lo, olo), max(hi, ohi)
                if nhi - nlo > 330:
                    setattr(c, f"use_limit_{ax}", False)          # the clean motion uses the whole circle here:
                    out[f"{pb.name}.{ax}"] = "free"               # an Euler box would only flip at +-180
                    continue
                if nlo < lo - 0.01 or nhi > hi + 0.01:
                    setattr(c, f"min_{ax}", D(max(nlo, -180))); setattr(c, f"max_{ax}", D(min(nhi, 180)))
                    out[f"{pb.name}.{ax}"] = (round(lo), round(hi), round(nlo), round(nhi))
    return out


def install(rig, margin=5.0, observed=None):
    log = {}
    STRICT.clear()
    B = rig.data.bones
    # ---- spine (5 bones share 80 fwd / 25 back / 30 side / 40 twist; each bone may take up to ~60 %)
    for bn in ("Spine", "spine04", "Spine1", "spine02", "Spine2"):
        b, m, d = _rest(rig, bn)
        c = _con(rig, bn)
        _set(c, *_signed(_axis_for(m, d, FWD), -18 - margin, 45 + margin))
        k2, _ = _axis_for(m, d, LAT); _set(c, k2, -20 - margin, 20 + margin)
        _set(c, 1, -25 - margin, 25 + margin)
        log[bn] = "spine"
    # ---- neck + head (4 bones share 45 fwd / 60 back / 45 side / 80 twist)
    for bn in ("Neck", "neck02", "neck03", "Head"):
        b, m, d = _rest(rig, bn)
        c = _con(rig, bn)
        _set(c, *_signed(_axis_for(m, d, FWD), -30 - margin, 25 + margin))
        k2, _ = _axis_for(m, d, LAT); _set(c, k2, -22 - margin, 22 + margin)
        _set(c, 1, -40 - margin, 40 + margin)
        log[bn] = "neck"
    for side, sg in (("Left", 1), ("Right", -1)):
        out = LAT * sg
        # clavicle + shoulder01 twin: small
        for bn in (f"{side}Shoulder", "shoulder01." + side[0]):
            if bn in B:
                c = _con(rig, bn)
                for k in (0, 1, 2):
                    _set(c, k, -35, 35)
        # shoulder (ball joint): twist only (70 in / 90 out)
        c = _con(rig, f"{side}Arm"); _set(c, 1, -95 - margin, 95 + margin)
        c = _con(rig, "upperarm02." + side[0]); _set(c, 1, -60, 60)
        # elbow: hinge
        bp, mp, dp = _rest(rig, "upperarm02." + side[0])
        b, m, d = _rest(rig, f"{side}ForeArm")
        th0 = _bend(dp, d)
        best = None
        for k in (0, 2):
            ax = m.col[k].normalized()
            d2 = Matrix.Rotation(D(5), 3, ax) @ d
            gain = _bend(dp, d2) - th0
            if best is None or abs(gain) > abs(best[1]):
                best = (k, gain)
        k, s = best[0], (1 if best[1] > 0 else -1)
        c = _con(rig, f"{side}ForeArm")
        _set(c, *_signed((k, s), -5 - th0, 145 - th0)); STRICT.add((f"{side}ForeArm", k))
        _set(c, 2 - k, -10, 10)
        _set(c, 1, -90, 90)
        c = _con(rig, "lowerarm02." + side[0]); _set(c, 1, -90, 90); _set(c, 0, -5, 5); _set(c, 2, -5, 5)
        log[f"{side}Elbow"] = dict(axis="XYZ"[k], sign=s, rest_bend=round(th0, 1))
        # wrist: 80 flex (toward the palm) / 70 extension, 20 thumb-side / 30 pinky-side
        b, m, d = _rest(rig, f"{side}Hand")
        palm = -_palm_normal(rig, side)                     # flexion moves the fingers toward the palm side
        thumb = (B[f"{side}HandThumb1"].head_local - B[f"{side}HandPinky1"].head_local)
        thumb = (thumb - thumb.project(d)).normalized()
        c = _con(rig, f"{side}Hand")
        _set(c, *_signed(_axis_for(m, d, palm), -70 - margin, 80 + margin))
        _set(c, *_signed(_axis_for(m, d, thumb), -30 - margin, 20 + margin))
        _set(c, 1, -15, 15)
        # fingers: curl toward the palm 0..100 (thumb 0..70), max 15 backward, barely spread
        for F in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
            for j in (1, 2, 3):
                bn = f"{side}Hand{F}{j}"
                if bn not in B:
                    continue
                b, m, d = _rest(rig, bn)
                c = _con(rig, bn)
                if F == "Thumb":
                    for kk in (0, 1, 2):
                        _set(c, kk, -45, 70)
                    continue
                k, s = _axis_for(m, d, palm)
                _set(c, *_signed((k, s), -15, 105)); STRICT.add((bn, k))
                _set(c, 2 - k, -15 if j == 1 else -5, 15 if j == 1 else 5)
                _set(c, 1, -8, 8)
        # hip: 120 flex / 20 ext, 45 out / 25 across, 40 twist
        b, m, d = _rest(rig, f"{side}UpLeg")
        c = _con(rig, f"{side}UpLeg")
        _set(c, *_signed(_axis_for(m, d, FWD), -20 - margin, 125 + margin))
        _set(c, *_signed(_axis_for(m, d, out), -25 - margin, 45 + margin))
        _set(c, 1, -40 - margin, 40 + margin)
        c = _con(rig, "upperleg02." + side[0]); _set(c, 1, -30, 30); _set(c, 0, -5, 5); _set(c, 2, -5, 5)
        # knee: hinge 0..140, never backward
        bp, mp, dp = _rest(rig, "upperleg02." + side[0])
        b, m, d = _rest(rig, f"{side}Leg")
        th0 = _bend(dp, d)
        best = None
        for k in (0, 2):
            ax = m.col[k].normalized()
            d2 = Matrix.Rotation(D(5), 3, ax) @ d
            # knee bends the shin BACKWARD (toward +Y)
            mv = d2 - d
            if best is None or abs(mv.normalized().dot(-FWD)) > abs(best[1]):
                best = (k, mv.normalized().dot(-FWD))
        k, s = best[0], (1 if best[1] > 0 else -1)
        c = _con(rig, f"{side}Leg")
        _set(c, *_signed((k, s), -5, 140)); STRICT.add((f"{side}Leg", k))
        _set(c, 2 - k, -8, 8)
        _set(c, 1, -20, 20)
        c = _con(rig, "lowerleg02." + side[0]); _set(c, 1, -20, 20); _set(c, 0, -5, 5); _set(c, 2, -5, 5)
        log[f"{side}Knee"] = dict(axis="XYZ"[k], sign=s, rest_bend=round(th0, 1))
        # ankle: toes up 20 / down 50, roll in 30 / out 15
        b, m, d = _rest(rig, f"{side}Foot")
        c = _con(rig, f"{side}Foot")
        _set(c, *_signed(_axis_for(m, d, UP), -50 - margin, 20 + 2 * margin))
        _set(c, 1, -30 - margin, 30 + margin)
        k2 = 2 - _axis_for(m, d, UP)[0]; _set(c, k2, -25, 25)
    if observed:
        log["widened"] = widen(rig, observed)
    return log


# ------------------------------------------------------------------ anatomical angles of the evaluated pose
def _w(rig, bn):
    pb = rig.pose.bones[bn]
    mw = rig.matrix_world
    return mw @ pb.head, mw @ pb.tail, (rig.matrix_world.to_3x3() @ pb.matrix.to_3x3())


def angles(rig):
    out = {}
    for side in ("Left", "Right"):
        s0 = side[0]
        a = _w(rig, "upperarm02." + s0); f = _w(rig, "lowerarm02." + s0); fa = _w(rig, f"{side}ForeArm")
        ua = a[1] - _w(rig, f"{side}Arm")[0]
        fo = f[1] - fa[0]
        out[side + "Elbow"] = _bend(ua, fo)
        th = _w(rig, f"{side}UpLeg"); sh = _w(rig, f"{side}Leg"); ft = _w(rig, f"{side}Foot")
        thigh = sh[0] - th[0]; shin = ft[0] - sh[0]
        bend = _bend(thigh, shin)
        # backward knee: shin swings forward of the thigh line relative to the knee's forward (foot direction)
        footdir = ft[1] - ft[0]
        leg = ft[0] - th[0]
        kp = (sh[0] - th[0]); kp = kp - kp.project(leg)           # knee offset from the hip-ankle line
        hl = rig.matrix_world @ rig.pose.bones["LeftUpLeg"].head; hr = rig.matrix_world @ rig.pose.bones["RightUpLeg"].head
        pf = (hl - hr).cross(UP)                                   # pelvis forward
        fd = pf - pf.project(leg)
        sgn = 1.0 if kp.dot(fd) >= 0 else -1.0                     # knee must point toward the toes
        out[side + "Knee"] = bend * sgn if bend > 4 else bend
        # wrist: angle of the hand relative to the forearm, split in flexion and deviation using the palm normal
        hand = _w(rig, f"{side}Hand"); mid = rig.matrix_world @ rig.pose.bones[f"{side}HandMiddle1"].head
        hd = (mid - hand[0])
        i1 = rig.matrix_world @ rig.pose.bones[f"{side}HandIndex1"].head
        p1 = rig.matrix_world @ rig.pose.bones[f"{side}HandPinky1"].head
        n = (i1 - hand[0]).cross(p1 - hand[0]).normalized()
        palm = (n if side == "Left" else -n)               # out of the back of the hand -> flip below
        palm = -palm
        fo_n = fo.normalized()
        hp = hd - hd.project(palm.cross(fo_n).normalized()) if palm.cross(fo_n).length > 1e-6 else hd
        flex = math.degrees(math.atan2(hd.normalized().dot(palm), hd.normalized().dot(fo_n)))
        lat = palm.cross(fo_n).normalized()
        dev = math.degrees(math.atan2(hd.normalized().dot(lat), hd.normalized().dot(fo_n)))
        out[side + "WristFlex"] = flex          # + toward the palm (limit 80), - extension (limit 70)
        out[side + "WristDev"] = dev
        ank = _bend(shin, footdir)
        out[side + "Ankle"] = ank
    # head roll relative to the shoulder line
    hl = rig.matrix_world @ rig.pose.bones["LeftArm"].head; hr = rig.matrix_world @ rig.pose.bones["RightArm"].head
    hm = rig.matrix_world.to_3x3() @ rig.pose.bones["Head"].matrix.to_3x3()
    head_x = hm.col[0].normalized(); sh = (hl - hr).normalized()
    up_s = UP
    out["HeadRoll"] = math.degrees(math.asin(max(-1, min(1, head_x.dot(UP))))) - math.degrees(math.asin(max(-1, min(1, sh.dot(UP)))))
    out["HeadRollWorld"] = math.degrees(math.asin(max(-1, min(1, head_x.dot(UP)))))
    return out


LIMITS = {"Elbow": (-5, 145), "Knee": (-5, 140), "WristFlex": (-70, 80), "WristDev": (-30, 30)}


def violations(ang, tol=2.0):
    bad = []
    for k, v in ang.items():
        for j, (lo, hi) in LIMITS.items():
            if k.endswith(j) and (v < lo - tol or v > hi + tol):
                bad.append((k, round(v, 1)))
    return bad
