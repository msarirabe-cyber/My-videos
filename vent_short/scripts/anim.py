"""mocap helpers for the vent Short (all body motion is CMU mocap via mocap.py)"""
import bpy, math, numpy as np
import mocap


def lift_to(arm, floor_z):
    top = arm
    while top.parent: top = top.parent
    if '_z0' not in top: top['_z0'] = top.location.z
    top.location.z = top['_z0'] + floor_z; bpy.context.view_layer.update()
    return top


def apply_edit(arm, seq, at, heading, floor_z=0.0, start_frame=1, edit=None):
    """mocap.apply, but lets `edit(T, M, hips)` change the hips path before the feet are planted"""
    lift_to(arm, floor_z)
    res = mocap.apply(arm, seq, start_frame=start_frame, at=at, heading=heading, floor_z=floor_z, plant_feet=False)
    T, M, hips = res.T, res.M, res.hips.copy()
    if edit: hips = edit(T, M, hips)
    M, hips, finfo = mocap.foot_plant(T, M, hips, seq.fps, floor_z)
    res.info.update(finfo)
    res.M, res.hips = M, hips
    res.action = mocap.write_action(T, M, hips, start_frame, res.action.name + '_e')
    return res


def straighten(f0, f1, normal, ramp=8):
    """keep the hips at a constant distance along `normal` (xy) between frames f0..f1
    (turns a leaning step-ladder climb into a climb on a vertical wall ladder)"""
    n = np.array([normal[0], normal[1], 0.0]); n /= np.linalg.norm(n)
    def edit(T, M, hips):
        h = hips.copy()
        d0 = h[f0] @ n
        for f in range(f0, len(h)):
            w = min(1.0, (f - f0) / ramp) if f < f1 else 1.0
            w = w * w * (3 - 2 * w)
            h[f] -= n * ((h[f] @ n) - d0) * w
        return h
    return edit


def hips_path(res):
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    return P, T


def elevated_contacts(res, after=0):
    """foot contacts above the floor (rung steps) found by the foot-planting pass"""
    T = res.T; P = mocap.target_fk(T, res.M, res.hips)
    flags = res.info['contacts']
    rest_ank = T.head('LeftFoot')[2] - res.floor_z
    out = []
    for s in ('Left', 'Right'):
        ib = T.map[s + 'ToeBase'] if T.j(s + 'ToeBase') is not None else T.map[s + 'Foot']
        for a, b in mocap._intervals(flags[s]):
            if b < after: continue
            ank = P[a:b, T.map[s + 'Foot']].mean(0)
            if ank[2] - res.floor_z > rest_ank + 0.08:
                out.append((P[a:b, ib].mean(0), float(ank[2] - rest_ank), a, b, s))
    return sorted(out, key=lambda c: c[2])


def climb_on_wall(arm, seq, at, heading, floor_z, climb_mark, wall_normal):
    """retarget a ladder clip onto a vertical wall ladder: straighten the hips once the
    first foot is on a rung, re-plant, then measure the rungs (heights, line, spacing)"""
    lift_to(arm, floor_z)
    res = mocap.apply(arm, seq, at=at, heading=heading, floor_z=floor_z)
    ec = elevated_contacts(res, climb_mark)
    fe = ec[0][2] if ec else climb_mark
    res = apply_edit(arm, seq, at, heading, floor_z, edit=straighten(max(climb_mark, fe - 4), 10 ** 6, wall_normal))
    ec = elevated_contacts(res, climb_mark)
    n = np.array([wall_normal[0], wall_normal[1], 0.0]); n /= np.linalg.norm(n)
    hs = sorted(c[1] for c in ec)
    rungs = []
    for h in hs:
        if not rungs or h - rungs[-1][-1] > 0.06: rungs.append([h])
        else: rungs[-1].append(h)
    rz = [float(np.mean(r)) for r in rungs]
    sp = float(np.median(np.diff([floor_z] + rz))) if len(rz) > 1 else 0.3
    balls = np.array([c[0] for c in ec])
    line = balls.mean(0)                       # rung line point (xy)
    side = np.cross([0, 0, 1.0], n)
    return res, {'rung_z': rz, 'spacing': sp, 'line': line, 'normal': n, 'side': side, 'contacts': ec,
                 'u_spread': float(np.ptp(balls @ n)) if len(balls) else 0.0}
