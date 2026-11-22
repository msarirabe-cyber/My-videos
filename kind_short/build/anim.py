"""Animation helpers shared by every shot. All body movement is CMU mocap (mocap/),
combined with mocap.Sequence / common.Layered; props are keyed to the mocap contacts."""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector, Quaternion
import common
from common import *



def ease(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def joints(res):
    return mocap.target_fk(res.T, res.M, res.hips)


def jpos(res, name, P=None):
    P = joints(res) if P is None else P
    return P[:, res.T.map[name]]


def foot_contacts(res, P=None):
    """[(side, first_frame_index, last_frame_index, ankle_xyz, toe_xyz)] - indices into res.M"""
    P = joints(res) if P is None else P
    out = []
    for side in ('Left', 'Right'):
        a = jpos(res, side + 'Foot', P); t = jpos(res, side + 'ToeBase', P)
        c = mocap.contacts(a, FPS, 0.35, 4)
        for i, j in mocap._intervals(c):
            out.append((side, i, j - 1, a[i:j].mean(0), t[i:j].mean(0)))
    return sorted(out, key=lambda k: k[1])


def sip_index(n_frames, sips, up=11, hold=7, down=12, top=27):
    """frame index into the drink_coffee layer (frame 0 = carrying pose, `top` = cup at the mouth)"""
    ix = np.zeros(n_frames)
    for s in sips:
        for f in range(n_frames):
            k = f - s
            if 0 <= k < up: v = ease(k / up) * top
            elif up <= k < up + hold: v = top
            elif up + hold <= k < up + hold + down: v = (1 - ease((k - up - hold) / down)) * top
            else: continue
            ix[f] = max(ix[f], v)
    return ix


def drink_seq():
    s = mocap.Sequence(FPS); s.add('drink_coffee', start=1.5, end=2.45, hold=0.2)
    return s


def hero_apply(c, base, n_frames, at, heading, sips=(), start_frame=1, extra_layers=()):
    """the hero: `base` mocap sequence for the body, the right arm carries the thermos
    (drink_coffee clip, held frame) and sips at the given frame indices"""
    seq = Layered(base).layer(drink_seq(), RARM, 1.0, index=sip_index(n_frames + 60, sips))
    for l in extra_layers:
        seq.layer(*l)
    res = mocap.apply(c.arm, seq, start_frame=start_frame, at=at, heading=heading)
    curl_fingers(c, 'Right', 1.0, 0.85)
    return res


WCLIP, WSPEED, WCYC, WEND = 'walk_basic', 1.15, (1.2333, 2.4), 3.8     # 2 steps per second, ~1.16 m/s


def walk_seq(start=0.05, seconds=4.0, bl=0.2):
    """a steady straight walk of any length: the walk_basic clip, its middle stride cycle looped"""
    sp = WSPEED; b = mocap.Sequence(FPS); need = seconds * sp
    while start >= WCYC[1] - 0.05: start -= (WCYC[1] - WCYC[0])
    if start + need <= WEND:
        b.add(WCLIP, start=start, end=start + need, speed=sp); return b
    b.add(WCLIP, start=start, end=WCYC[1] + bl * sp, speed=sp)
    left = need - (WCYC[1] - start)
    while True:
        if left <= WEND - WCYC[0] - bl * sp:
            b.add(WCLIP, start=WCYC[0], end=min(WEND, WCYC[0] + left + bl * sp), speed=sp, blend=bl); break
        b.add(WCLIP, start=WCYC[0], end=WCYC[1] + bl * sp, speed=sp, blend=bl)
        left -= (WCYC[1] - WCYC[0])
    return b


def straighten(c, make_res, at, heading, n):
    """the clip drifts a few degrees sideways: turn the start heading so he walks dead straight"""
    res = make_res(at, heading)
    h = jpos(res, 'Hips'); n = min(n, len(h) - 1)
    d = h[n] - h[0]
    want = math.radians(heading - 90)            # heading 90 = +X
    got = math.atan2(d[1], d[0])
    return heading - math.degrees(got - want)


def plan_walk(c, target_index, side, seconds, at_y, heading=90, foot_x=0.0, sips=(), extra_layers=(), x_at=None):
    """a straight hero walk in which a `side` foot plants on output frame index `target_index`
    with its ankle at x = foot_x (or, with side=None, his hips are at x = x_at[1] on frame x_at[0]).
    Returns (res, contact)"""
    n = int(seconds * FPS) + 20
    start = 0.05
    if side is not None:
        r0 = mocap.apply(c.arm, walk_seq(0.05, 6.0), start_frame=1, at=(0, at_y), heading=heading)
        k = [q for q in foot_contacts(r0) if q[0] == side and q[1] >= target_index][0]
        start = 0.05 + (k[1] - target_index) / FPS * WSPEED
    base = walk_seq(start, seconds + 0.5)
    mk = lambda at, hd: hero_apply(c, base, n, at, hd, sips, extra_layers=extra_layers)
    hd = straighten(c, mk, (0, at_y), heading, int(seconds * FPS))
    res = mk((0, at_y), hd)
    if side is not None:
        k = min([q for q in foot_contacts(res) if q[0] == side], key=lambda q: abs(q[1] - target_index))
        dx = foot_x - k[3][0]
    else:
        dx = x_at[1] - jpos(res, 'Hips')[x_at[0], 0]; k = None
    res = mk((dx, at_y), hd)
    if side is not None:
        k = min([q for q in foot_contacts(res) if q[0] == side], key=lambda q: abs(q[1] - target_index))
    mocap.fix_floor(c.arm, res)
    return res, k


def rewrite(res):
    mocap.write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)


def head_turn(c, res, f0, yaw=0.0, pitch=0.0, t_in=8, hold=30, t_out=10):
    """small head turn / look (allowed on top of mocap): neck + head rotate about the body's
    up axis (yaw, + = to his left) and side axis (pitch, + = chin down), eased in and out.
    f0 = index into res.M. hold=None keeps it to the end."""
    T = res.T; M = res.M.copy(); P = joints(res); F = len(M)
    t = np.arange(F) - f0
    w = ease(t / t_in)
    if hold is not None:
        w = w * (1 - ease((t - t_in - hold) / t_out))
    side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        ib = T.j(bone)
        if ib is None: continue
        R = mocap.rot_axis('Z', np.radians(yaw * share) * w) @ mocap.rot_axis(side, np.radians(pitch * share) * w)
        desc = {ib}
        for i in T.order:
            if T.parent[i] in desc: desc.add(i)
        for i in desc:
            M[:, i] = R @ M[:, i]
    res.M = M; rewrite(res)


def reach(c, res, side, target, f0, f1, t_in=6, t_out=8):
    """hand on a prop: arm IK brings the wrist onto `target` ([F,3] array or one point, world)
    between frame indices f0..f1, eased in/out. The rest of the arm motion stays mocap."""
    T = res.T; P = joints(res); F = len(res.M)
    wr = P[:, T.map[side + 'Hand']]
    tg = np.broadcast_to(np.asarray(target, float), (F, 3)) if np.ndim(target) == 1 else np.asarray(target, float)
    t = np.arange(F)
    w = ease((t - (f0 - t_in)) / t_in) * (1 - ease((t - f1) / t_out))
    res.M = mocap.arm_ik(T, res.M, res.hips, side, wr + (tg - wr) * w[:, None], P)
    rewrite(res)


def key(obj, frame, loc=None, rot=None, interp='BEZIER'):
    if loc is not None:
        obj.location = loc; obj.keyframe_insert('location', frame=frame)
    if rot is not None:
        obj.rotation_euler = rot; obj.keyframe_insert('rotation_euler', frame=frame)
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                if kp.co[0] == frame: kp.interpolation = interp


def bake(obj, frames, locs=None, rots=None):
    """per-frame keys (LINEAR) from arrays"""
    for i, f in enumerate(frames):
        if locs is not None:
            obj.location = locs[i]; obj.keyframe_insert('location', frame=f)
        if rots is not None:
            obj.rotation_euler = rots[i]; obj.keyframe_insert('rotation_euler', frame=f)
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'


def drift(cam, n_frames, dx=0.0, dz=0.0, dy=0.0):
    """the slow stage drift: the camera never stops (linear slide over the whole shot)"""
    p = Vector(cam.location)
    cam.location = p - Vector((dx, dy, dz)) / 2; cam.keyframe_insert('location', frame=1)
    cam.location = p + Vector((dx, dy, dz)) / 2; cam.keyframe_insert('location', frame=n_frames)
    for fc in cam.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'


def show(obj, frame, visible):
    for o in descendants(obj):
        if o.type == 'EMPTY': continue
        o.hide_render = not visible; o.keyframe_insert('hide_render', frame=frame)
        o.hide_viewport = not visible; o.keyframe_insert('hide_viewport', frame=frame)


def held(clip, t, seconds=8.0):
    """one held mocap frame (for an arm layer: carrying, holding a tray ...)"""
    q = mocap.Sequence(FPS); q.add(clip, start=t, end=t + 0.04, hold=seconds)
    return q


BOTH_ARMS = ('LeftShoulder', 'RightShoulder')


def pb_matrix(c, canon):
    pb = c.arm.pose.bones[common._bone(c.arm, canon)]
    return c.arm.matrix_world @ pb.matrix


def follow_bone(obj, c, canon, f0, f1, offset=None, ref_frame=None):
    """prop held by a hand/chest between scene frames f0..f1: world transform baked per frame.
    offset: 4x4 in bone space; default = keep the pose it has at ref_frame (or f0)."""
    scn = bpy.context.scene
    if offset is None:
        scn.frame_set(ref_frame or f0)
        offset = pb_matrix(c, canon).inverted() @ obj.matrix_world
    for f in range(f0, f1 + 1):
        scn.frame_set(f)
        M = pb_matrix(c, canon) @ offset
        obj.matrix_world = M
        obj.keyframe_insert('location', frame=f); obj.keyframe_insert('rotation_euler', frame=f)
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    return offset


def bone_track(c, canon, frames):
    scn = bpy.context.scene; out = []
    for f in frames:
        scn.frame_set(f); out.append(pb_matrix(c, canon).copy())
    return out


def ballistic(p0, v0, n, g=9.81, floor=None, bounce=0.35, roll=0.0, rng=None):
    """n frames of a thrown/falling object; bounces on the floor and rolls to a stop"""
    p = np.array(p0, float); v = np.array(v0, float); out = []; dt = 1.0 / FPS / 4
    for i in range(n):
        out.append(p.copy())
        for _ in range(4):
            v[2] -= g * dt; p = p + v * dt
            if floor is not None and p[2] < floor:
                p[2] = floor
                if abs(v[2]) > 0.6: v[2] = -v[2] * bounce; v[:2] *= 0.8
                else:
                    v[2] = 0; v[:2] *= (1 - (1 - roll) * 0.04)
    return np.array(out)


def person_apply(c, seq, at, heading, floor_z=0.0, fix=True):
    res = mocap.apply(c.arm, seq, start_frame=1, at=at, heading=heading, floor_z=floor_z)
    if fix: mocap.fix_floor(c.arm, res)
    return res


def widen_stance(res, f0, d=0.045, t_in=10):
    """standing with the feet too close together (shins / boots overlapping): move each planted foot
    `d` metres outward with leg IK from frame index f0 on (feet stay planted, just further apart)"""
    T = res.T; P = joints(res); F = len(res.M)
    w = ease((np.arange(F) - f0) / t_in)
    side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]; side[:, 2] = 0
    side /= (np.linalg.norm(side, axis=1, keepdims=True) + 1e-9)
    s0 = side[min(f0 + t_in, F - 1)]
    for sd, sg in (('Left', 1), ('Right', -1)):
        tgt = P[:, T.map[sd + 'Foot']] + s0 * sg * d * w[:, None]
        res.M = mocap.leg_ik(T, res.M, res.hips, sd, tgt, P)
        P = joints(res)
    rewrite(res)


def hand_clear(res, side, f0, f1, out=0.09, fwd=0.03, t_in=10, t_out=10):
    """keep a hanging hand from sinking into the hip / coat: wrist held a little outward"""
    T = res.T; P = joints(res)
    sv = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]; sv[:, 2] = 0
    sv /= (np.linalg.norm(sv, axis=1, keepdims=True) + 1e-9)
    fw = np.stack([sv[:, 1], -sv[:, 0], np.zeros(len(sv))], 1) * -1
    sg = 1 if side == 'Left' else -1
    reach(None, res, side, P[:, T.map[side + 'Hand']] + sv * sg * out + fw * fwd, f0, f1, t_in=t_in, t_out=t_out)
