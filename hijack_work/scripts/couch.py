"""seat mocap characters on a Poly Haven sofa: fit seat height + back to the motion"""
import bpy, numpy as np, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from hj import *


def _seated_all(T, P, H):
    return np.nonzero(P[:, T.map['Hips'], 2] < 0.45 * H)[0]


mocap._seated_frames = _seated_all      # clips that START seated (no standing part to compare with)


def ray(objs, origin, direction):
    best = None
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        mw = o.matrix_world; mwi = mw.inverted()
        t = BVHTree.FromObject(o, dg)
        h = t.ray_cast(mwi @ Vector(origin), (mwi.to_3x3() @ Vector(direction)).normalized())
        if h[0] is not None:
            p = mw @ h[0]; d = (p - Vector(origin)).length
            if best is None or d < best[1]:
                best = (p, d)
    return best[0] if best else None


def body_extents(arm, res, fwd, every=4):
    """lowest buttock point (seat height) and the back-most torso point along -fwd"""
    meshes = mocap.body_meshes(arm)
    labels = mocap.vertex_parts(meshes, step=2)
    grp = np.array([mocap._part_group(l) for l in labels])
    butt = np.isin(grp, ('hips', 'thigh'))
    tor = np.isin(grp, ('torso', 'hips'))
    T = res.T
    seat, back = np.inf, -np.inf
    f2 = np.array(fwd[:2]) / np.linalg.norm(fwd[:2])
    for f in range(0, len(res.M), every):
        bpy.context.scene.frame_set(res.frames[0] + f)
        pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=2)
        h = res.hips[f]
        d = pts[:, :2] - h[:2]
        near = butt & (np.linalg.norm(d, axis=1) < 0.22)
        seat = min(seat, pts[near, 2].min())
        torso = tor & (pts[:, 2] > h[2] + 0.05) & (pts[:, 2] < h[2] + 0.55) & (np.abs(d @ np.array([-f2[1], f2[0]])) < 0.18)
        back = max(back, (-(d[torso] @ f2)).max())
    return seat, back


def seat_chars(sofa, seats, fwd=(0, 1, 0)):
    """seats: list of (arm, res). Scale the sofa so its cushion top is exactly
    under the buttocks and slide it so the backrest touches the back.
    Returns the sofa meshes (obstacles) and the seat height."""
    fwd = np.array(fwd, float)
    ext = [body_extents(a, r, fwd) for a, r in seats]
    seat_top = min(e[0] for e in ext) - 0.003
    meshes = ph_meshes(sofa)
    x0 = seats[0][1].hips[0][0]
    cy = sofa.location.y
    p = ray(meshes, (x0, cy + 0.15 * fwd[1], 3), (0, 0, -1))
    sofa.scale.z *= seat_top / p.z
    bpy.context.view_layer.update()
    # back-most point of the backs (world y), backrest front must be just behind it
    sg = 1.0 if fwd[1] > 0 else -1.0          # sofa faces +Y (sg=1) or -Y (sg=-1)
    back_y = np.inf
    for a, r in seats:
        P = mocap.target_fk(r.T, r.M, r.hips)
        rad = (r.rad or {}).get('torso', 0.13)
        for b in ('Spine', 'Spine1', 'Spine2'):
            j = r.T.j(b)
            if j is not None:
                back_y = min(back_y, (sg * P[:, j, 1]).min() - rad)
    p2 = ray(meshes, (x0, cy + 2.0 * sg, seat_top + 0.18), (0, -sg, 0))
    sofa.location.y += sg * ((back_y - 0.01) - sg * p2.y)
    bpy.context.view_layer.update()
    return meshes, seat_top


def ease(n):
    t = np.linspace(0, 1, n)
    return t * t * (3 - 2 * t)


def blend_track(F, segments, base):
    """segments: list of (f0, f1, ramp, targets[F,3]) -> weight-blended target track
    over `base` (F,3); f0/f1 are indices into the motion"""
    out = base.copy(); w = np.zeros(F)
    for f0, f1, ramp, tgt in segments:
        ww = np.zeros(F)
        ww[f0:f1] = 1
        if ramp:
            a = ease(ramp); ww[f0:f0 + ramp] = a[:max(0, min(ramp, F - f0))] if f0 + ramp <= F else a[:F - f0]
            e0 = max(f1 - ramp, 0); ww[e0:f1] = a[::-1][:f1 - e0]
        out = out * (1 - ww[:, None]) + tgt * ww[:, None]
    return out


def thigh_point(P, T, side, along=0.62, up=0.075, out=0.02):
    hip = P[:, T.map[side + 'UpLeg']]; knee = P[:, T.map[side + 'Leg']]
    p = hip + (knee - hip) * along
    lat = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
    lat /= np.linalg.norm(lat, axis=1)[:, None]
    p = p + np.array([0, 0, up]) + lat * (out if side == 'Left' else -out)
    return p


def set_wrists(arm, res, tracks):
    """tracks: {'Left': (F,3) or None, ...} -> arm IK, rewrite the action"""
    T = res.T
    for side, tgt in tracks.items():
        if tgt is None:
            continue
        P = mocap.target_fk(T, res.M, res.hips)
        res.M = mocap.arm_ik(T, res.M, res.hips, side, tgt, P)
    mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name)


def ground_feet(arm, res, floor_z=0.0):
    """lower the body on frames where neither foot touches the floor (no floating)"""
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    h0 = min(T.head('LeftFoot')[2], T.head('RightFoot')[2]) - T.head('LeftToeBase')[2] * 0 - 0.0
    # rest: feet on the floor at import; ankle height above the floor
    ank0 = min(T.head('LeftFoot')[2], T.head('RightFoot')[2]) - floor_z
    low = np.minimum(P[:, T.map['LeftFoot'], 2], P[:, T.map['RightFoot'], 2]) - floor_z
    toe = np.minimum(P[:, T.map['LeftToeBase'], 2], P[:, T.map['RightToeBase'], 2]) - floor_z
    toe0 = T.head('LeftToeBase')[2] - floor_z
    off = np.minimum(low - ank0, toe - toe0)
    off = np.where(off > 0.005, off, 0.0)
    off = mocap.smooth(off[:, None], 2.0)[:, 0]
    res.hips = res.hips.copy(); res.hips[:, 2] -= off
    mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name)
    return float(off.max())
