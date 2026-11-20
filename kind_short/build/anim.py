"""Animation helpers shared by every shot. All body movement is CMU mocap (mocap/),
combined with mocap.Sequence / common.Layered; props are keyed to the mocap contacts."""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector, Quaternion
from common import *

WALK_SPEED = 0.85          # playback rate of the 'walk' clip -> ~1.35 m/s, ~1.9 steps per second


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


def walk_base(start=0.2, seconds=5.0, speed=WALK_SPEED):
    b = mocap.Sequence(FPS); b.add('walk', start=start, end=min(6.4, start + seconds * speed), speed=speed)
    return b


def plan_walk(c, target_index, side, seconds, at_y, heading=90, speed=WALK_SPEED, foot_x=0.0, sips=(), min_start=0.1):
    """a straight hero walk in which a `side` foot plants on output frame index `target_index`
    with its ankle at x = foot_x. Returns (res, contact)"""
    probe = mocap.Sequence(FPS); probe.add('walk', start=min_start, end=6.4, speed=speed)
    r0 = mocap.apply(c.arm, probe, start_frame=1, at=(0, at_y), heading=heading)
    cs = [k for k in foot_contacts(r0) if k[0] == side and k[1] >= target_index]
    k = cs[0]
    start = min_start + (k[1] - target_index) / FPS * speed
    base = walk_base(start, seconds + 0.5, speed)
    res = hero_apply(c, base, int(seconds * FPS) + 20, (0, at_y), heading, sips)
    cs = [q for q in foot_contacts(res) if q[0] == side]
    k = min(cs, key=lambda q: abs(q[1] - target_index))
    dx = foot_x - k[3][0]
    res = hero_apply(c, base, int(seconds * FPS) + 20, (dx, at_y), heading, sips)
    cs = [q for q in foot_contacts(res) if q[0] == side]
    k = min(cs, key=lambda q: abs(q[1] - target_index))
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
        o.hide_render = not visible; o.keyframe_insert('hide_render', frame=frame)
        o.hide_viewport = not visible; o.keyframe_insert('hide_viewport', frame=frame)
