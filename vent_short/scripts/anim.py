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
    if edit:
        out = edit(T, M, hips)
        if isinstance(out, tuple): M, hips = out
        else: hips = out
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


def keep_heading(T, M, hips, heading_deg, win=1.0, fps=30):
    """remove the slow yaw drift of a clip (low-pass part only) so the body keeps facing heading_deg;
    bones above the hips are left alone (see mocap.apply)"""
    import math as _m
    hi = T.map['Hips']
    yaw = np.unwrap(mocap.yaw_of(M[:, hi] @ T.R[hi].T))
    k = max(1, int(win * fps))
    pad = np.pad(yaw, (k, k), mode='edge'); sm = np.convolve(pad, np.ones(2 * k + 1) / (2 * k + 1), mode='same')[k:-k]
    corr = _m.radians(heading_deg) - sm
    anc = []
    i = T.parent[hi]
    while i is not None and i >= 0: anc.append(i); i = T.parent[i]
    keep = [b for b in range(M.shape[1]) if b not in anc]
    M = M.copy(); h = hips.copy()
    for f in range(len(M)):
        R = mocap.rot_axis('Z', corr[f])
        M[f, keep] = R @ M[f, keep]
    return M


def look_up(res, f_from, f_to, deg=-28.0, ramp=8):
    """head layer (allowed on top of mocap): tilt neck+head back to look up between scene frames f_from..f_to"""
    import math as _m
    T = res.T; M = res.M.copy(); P = mocap.target_fk(T, M, res.hips)
    t = np.arange(len(M)) + res.frames[0]
    w = np.clip(np.minimum((t - f_from) / ramp, (f_to - t) / ramp), 0, 1); w = w * w * (3 - 2 * w)
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        ib = T.j(bone)
        if ib is None: continue
        side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
        R = mocap.rot_axis(side, np.radians(deg * share) * w)
        desc = {ib}
        for i in T.order:
            if T.parent[i] in desc: desc.add(i)
        for i in desc: M[:, i] = R @ M[:, i]
    res.M = M
    mocap.write_action(T, M, res.hips, res.frames[0], res.action.name)
    return res


def pair_at(clipA, clipB, t_clip, atA, headA, scale):
    """where to put B so a two-person CMU capture (A pulls B ...) keeps its real spacing and facing"""
    import math as _m
    a = mocap.load_clip(clipA); b = mocap.load_clip(clipB)
    i = int(round(t_clip / a.frame_time)) + 1
    ha, hb = a.idx['Hips'], b.idx['Hips']
    ya = mocap.yaw_of(a.local[i, ha]); yb = mocap.yaw_of(b.local[i, hb])
    d = (b.root_pos[i] - a.root_pos[i]) * scale; d[2] = 0
    R = mocap.rot_axis('Z', _m.radians(headA) - ya)
    off = R @ d
    return (atA[0] + off[0], atA[1] + off[1]), headA + _m.degrees(yb - ya)


def add_joint_limits(arm, res, back_deg=5.0, max_deg=145.0):
    """Limit Rotation constraints on knees and elbows (hinges): the flex axis and its sign are
    measured from this rig's own most-bent frame, then the hinge may only bend that way
    (max 5 deg past straight, max 145 deg flexion). Other axes stay free."""
    import bpy, math as _m
    from mathutils import Quaternion
    T = res.T; P = mocap.target_fk(T, res.M, res.hips)
    made = []
    for side in ('Left', 'Right'):
        for upper, lower, end in (('UpLeg', 'Leg', 'Foot'), ('Arm', 'ForeArm', 'Hand')):
            a, b, c = P[:, T.map[side + upper]], P[:, T.map[side + lower]], P[:, T.map[side + end]]
            u, v = b - a, c - b
            ang = np.degrees(np.arccos(np.clip((u * v).sum(-1) / (np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1) + 1e-9), -1, 1)))
            f = int(np.argmax(ang))
            if ang[f] < 25: continue
            pb = arm.pose.bones[T.bnames[T.map[side + lower]]]
            fc = [arm.animation_data.action.fcurves.find(f'pose.bones["{pb.name}"].rotation_quaternion', index=k) for k in range(4)]
            if any(x is None for x in fc): continue
            q = Quaternion([x.evaluate(res.frames[0] + f) for x in fc])
            e = q.to_euler('XYZ')
            k = int(np.argmax(np.abs(e[:])))
            sgn = 1 if e[k] > 0 else -1
            con = pb.constraints.new('LIMIT_ROTATION'); con.owner_space = 'LOCAL'; con.name = 'hinge_limit'
            lo, hi = (-_m.radians(back_deg), _m.radians(max_deg)) if sgn > 0 else (-_m.radians(max_deg), _m.radians(back_deg))
            setattr(con, 'use_limit_' + 'xyz'[k], True); setattr(con, 'min_' + 'xyz'[k], lo); setattr(con, 'max_' + 'xyz'[k], hi)
            pb.rotation_mode = 'QUATERNION'
            made.append((pb.name, 'xyz'[k], sgn))
    return made
