"""Seating characters in car A from the CMU 'drive' clip (79_76, seated driving):
place, push the pelvis onto the cushion, legs to the floor/pedals, hands to the
wheel / gear knob with real grips."""
import math, numpy as np
from mathutils import Vector
import mocap, anim, setbuild as sb

K = sb.K
# car-local seat points (hips joint), facing local -Y
SEATS = {'driver': (0.40 * K, -0.20 * K), 'front_pass': (-0.40 * K, -0.20 * K),
         'rear_left': (0.42 * K, 0.62 * K), 'rear_right': (-0.42 * K, 0.62 * K)}


def L2W(car, p):
    return np.array(car['root'].matrix_world @ Vector(p))


def W2Ldir(car, d):
    return np.array(car['root'].matrix_world.to_3x3().inverted() @ Vector(d))


def L2Wdir(car, d):
    return np.array(car['root'].matrix_world.to_3x3() @ Vector(d))


def seated(root, arm, car, seat, start_frame, n_frames, clip=('drive', 1.0), rear=False):
    """seated clip in the car; returns res with pelvis on the cushion and feet on the floor"""
    sx, sy = SEATS[seat]
    hw = L2W(car, (sx, sy, 0))
    head = math.degrees(car['root'].rotation_euler.z)     # car front = local -Y -> heading == car heading
    seq = mocap.Sequence()
    name, st = clip
    seq.add(name, start=st, end=st + n_frames / 30.0 + 0.1)
    res = anim.apply_seq(root, arm, seq, start_frame, at=(hw[0], hw[1]), heading=head,
                         floor_z=sb.FLOOR_Z if not rear else sb.FLOOR_Z, plant_feet=False)
    res.M = res.M[:n_frames]; res.hips = res.hips[:n_frames]
    T = res.T
    # pelvis: hips joint 0.095 m above the cushion, at the seat point, small breathing bob kept
    seat_z = sb.SEAT_Z + 0.035 + {'driver': -0.065, 'front_pass': -0.02}.get(seat, -0.09)
    tgt = L2W(car, (sx, sy, seat_z))
    off = tgt - res.hips.mean(0)
    res.hips = res.hips + off[None]
    # damp the clip's root drift to +-1.5 cm
    d = res.hips - res.hips.mean(0)
    res.hips = res.hips.mean(0) + np.clip(d, -0.015, 0.015)
    # recline the back ~11 deg against the backrest (keeps heads under the roof)
    ax = L2Wdir(car, (1, 0, 0)); ax = ax / np.linalg.norm(ax)
    R = mocap.rot_axis(ax, np.full(len(res.M), np.radians({'driver': -17, 'front_pass': -12}.get(seat, -17))))
    for j in anim.descendants(T, T.map['Spine']):
        res.M[:, j] = R @ res.M[:, j]
    # feet flat on the floor, forward of the knees
    for side, dx in (('Left', 0.12), ('Right', -0.12)):
        fx = sx + dx * (1 if seat in ('driver', 'rear_left') else 1)
        fy = sy - (0.66 if not rear else 0.50) * K
        foot = L2W(car, (fx, fy, sb.FLOOR_Z + 0.075))
        anim.leg_to(res, side, foot, np.ones(n_frames))
    anim.rewrite(res)
    return res


def grip_curls(kind):
    if kind == 'rim':        # wrapped around a ~3 cm rim
        return {'Index': (55, 70, 40), 'Middle': (60, 72, 42), 'Ring': (62, 72, 42), 'Pinky': (65, 70, 40), 'Thumb': (25, 35, 20)}
    if kind == 'knob':       # over a 5 cm ball, fingers wrapped down around it
        return {'Index': (40, 50, 30), 'Middle': (42, 52, 30), 'Ring': (45, 50, 30), 'Pinky': (48, 48, 28), 'Thumb': (15, 25, 15)}
    if kind == 'cupped':     # open palm, fingers slightly cupped
        return {'Index': (12, 14, 8), 'Middle': (12, 14, 8), 'Ring': (14, 14, 8), 'Pinky': (16, 14, 8), 'Thumb': (5, 8, 5)}
    if kind == 'closed':     # closed over a small key ring
        return {'Index': (70, 85, 50), 'Middle': (72, 85, 50), 'Ring': (75, 85, 50), 'Pinky': (78, 85, 50), 'Thumb': (30, 40, 30)}
    if kind == 'relaxed':
        return {'Index': (15, 20, 12), 'Middle': (18, 22, 12), 'Ring': (22, 24, 14), 'Pinky': (26, 26, 14), 'Thumb': (8, 10, 6)}
    raise KeyError(kind)


def blend_curls(res, side, a, b, w):
    """per-frame blend between two curl dicts (w[F] 0..1)"""
    A, B = grip_curls(a) if isinstance(a, str) else a, grip_curls(b) if isinstance(b, str) else b
    T = res.T
    for fn in A:
        for j in range(3):
            nm = f'{side}Hand{fn}{j + 1}'
            i = T.bi.get(nm)
            if i is None: continue
            p = T.parent[i]
            ang = np.radians(A[fn][j] * (1 - w) + B[fn][j] * w)
            Q = mocap.rot_axis('X', ang)
            newMi = res.M[:, p] @ T.R[p].T @ T.R[i] @ Q
            delta = newMi @ np.swapaxes(res.M[:, i], -1, -2)
            for k in anim.descendants(T, i):
                res.M[:, k] = delta @ res.M[:, k]


def palm_local(res, side):
    """Fool: (finger dir, palm normal) in the hand bone's local frame"""
    T = res.T; arm = T.arm
    Rw = np.array(arm.matrix_world.to_3x3().normalized())
    n = Rw @ np.array(arm[side + '_palm']); d = Rw @ np.array(arm[side + '_fdir'])
    i = T.map[side + 'Hand']
    return T.R[i].T @ d, T.R[i].T @ n


def hand_on(res, side, wrist_target, fdir, palm, w):
    """put the wrist at wrist_target[F,3] (blend w[F]) and turn the hand so the fingers
    point along fdir and the palm faces along palm (world, [F,3] or [3])"""
    anim.arm_to(res, side, wrist_target, w)
    dl, nl = palm_local(res, side)
    anim.set_world_dir(res, side + 'Hand', w, fdir, palm, dl, nl)
    # the wrist moved slightly when the hand turned? re-solve the arm once more
    anim.arm_to(res, side, wrist_target, w)
    anim.set_world_dir(res, side + 'Hand', w, fdir, palm, dl, nl)


def hand_len(res, side):
    T = res.T; arm = T.arm
    i = T.map[side + 'Hand']
    b = arm.data.bones[T.bnames[i]]
    tips = [c for c in arm.data.bones if c.name.startswith(side + 'HandMiddle3')]
    s = arm.matrix_world.to_scale()[0]
    if tips:
        return (tips[0].tail_local - b.head_local).length * s
    return b.length * s * 2.2
