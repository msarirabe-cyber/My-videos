"""Shared helpers for oven_phone_short: timing, camera paths, held objects, droplets."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props2 import *
import json

FPS = 30
WORDS = json.load(open(VID + '/whisper_words.json'))


def F(t):
    return int(round(t * FPS)) + 1


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ease_out(x):
    """fast start, soft landing (CLAUDE 13.1 easing)"""
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 2.2


def lerpv(a, b, t):
    return Vector(a).lerp(Vector(b), t)


class CamPath:
    """camera keyed every frame from piecewise segments: (f0, f1, loc0, loc1, tgt0, tgt1, lens0, lens1, ease, roll0, roll1).
    loc/tgt may be callables of the frame (to follow a moving subject)."""

    def __init__(self, cam):
        self.cam = cam; self.segs = []

    def add(self, f0, f1, loc0, loc1, tgt0, tgt1, lens0=35, lens1=None, fn=ease_out, roll0=0.0, roll1=None):
        self.segs.append((f0, f1, loc0, loc1, tgt0, tgt1, lens0, lens1 if lens1 else lens0, fn, roll0,
                          roll0 if roll1 is None else roll1))

    def bake(self):
        for (f0, f1, l0, l1, t0, t1, n0, n1, fn, r0, r1) in self.segs:
            for f in range(f0, f1 + 1):
                u = fn((f - f0) / max(1, f1 - f0))
                ev = lambda v: Vector(v(f)) if callable(v) else Vector(v)
                loc = ev(l0).lerp(ev(l1), u); tgt = ev(t0).lerp(ev(t1), u)
                aim(self.cam, loc, tgt, n0 + (n1 - n0) * u, r0 + (r1 - r0) * u)
                self.cam.keyframe_insert('location', frame=f); self.cam.keyframe_insert('rotation_euler', frame=f)
                self.cam.data.keyframe_insert('lens', frame=f)
        # Euler flips between frames -> make rotation curves continuous
        act = self.cam.animation_data.action
        for i in range(3):
            fc = act.fcurves.find('rotation_euler', index=i)
            prev = None
            for kp in fc.keyframe_points:
                if prev is not None:
                    while kp.co.y - prev > math.pi: kp.co.y -= 2 * math.pi
                    while kp.co.y - prev < -math.pi: kp.co.y += 2 * math.pi
                prev = kp.co.y
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
            fc.update()


def key_vis(objs, frames_on, f_first=1, f_last=600):
    """object visible only on frames in [a, b] ranges"""
    for o in objs:
        for f, v in ((f_first, True), (f_last, True)):
            pass
        on_any = lambda f: any(a <= f <= b for a, b in frames_on)
        prev = None
        for f in range(f_first, f_last + 1):
            v = on_any(f)
            if v != prev:
                o.hide_render = not v; o.keyframe_insert('hide_render', frame=f)
                o.hide_viewport = not v; o.keyframe_insert('hide_viewport', frame=f)
                prev = v


def bone_matrix(rig, bone):
    return rig.matrix_world @ rig.pose.bones[bone].matrix


def key_world(obj, frame, M):
    obj.matrix_world = M
    obj.keyframe_insert('location', frame=frame); obj.keyframe_insert('rotation_euler', frame=frame)


def water_mat():
    return pmat('water_drop', (0.85, 0.92, 0.95), 0.02, trans=1.0, ior=1.33)


def drop_obj(name, r):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=r)
    for v in bm.verts:
        v.co.z *= 1.25
    return mesh_obj(name, bm, water_mat(), smooth=True)


def droplets(name, births, rng_seed=1):
    """births: list of (frame, pos, vel, radius, floor_z, life). Each droplet: ballistic, hidden before birth,
    vanishes when it reaches floor_z or after life frames."""
    rng = np.random.default_rng(rng_seed)
    out = []
    for i, (f0, p, v, r, zf, life) in enumerate(births):
        o = drop_obj(f'{name}{i}', r)
        p = Vector(p); v = Vector(v)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
        o.location = p; o.keyframe_insert('location', frame=f0 - 1)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=f0)
        f = f0
        while True:
            t = (f - f0) / FPS
            q = p + v * t + Vector((0, 0, -4.9 * t * t))
            o.location = q; o.keyframe_insert('location', frame=f)
            if q.z <= zf or f - f0 >= life:
                break
            f += 1
        o.hide_render = True; o.keyframe_insert('hide_render', frame=f + 1)
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT' if fc.data_path == 'hide_render' else 'LINEAR'
        out.append(o)
    return out


def palm_point(rig, side, body, along=0.075):
    """point on the palm skin (world) + palm normal; hand bone +X = palm (left) / -X (right)"""
    from safebvh import world_bvh
    M = bone_matrix(rig, side + 'Hand')
    x = M.col[0].xyz.normalized() * (1 if side == 'Left' else -1)
    y = M.col[1].xyz.normalized()
    axis = M.translation + y * along
    tree = world_bvh([body])
    hit = tree.ray_cast(axis + x * 0.08, -x, 0.2)
    p = hit[0] if hit[0] is not None else axis + x * 0.02
    return p, x, y


def fix_wrists(rig, side, f0, f1, soft=55.0, hard=75.0):
    """straighten the wrist toward the forearm where the mocap/IK wrist bend exceeds ~soft deg
    (CLAUDE 10.2: wrist 80 down / 70 up). Eased weights, no pops."""
    import motion
    from scipy.ndimage import gaussian_filter1d
    scn = bpy.context.scene
    angs = []
    for f in range(f0, f1 + 1):
        scn.frame_set(f)
        mw = rig.matrix_world; pb = rig.pose.bones
        fa = (mw @ pb[side + 'Hand'].head) - (mw @ pb[side + 'ForeArm'].head)
        hd = (mw @ pb[side + 'Hand'].tail) - (mw @ pb[side + 'Hand'].head)
        angs.append(math.degrees(fa.angle(hd)))
    w = np.clip((np.array(angs) - soft) / (hard - soft), 0, 1)
    w = np.clip(gaussian_filter1d(np.maximum.accumulate(w * 0) + w, 3) * 2.0, 0, 1)
    frames = [f for f, wi in zip(range(f0, f1 + 1), w) if wi > 0.01]
    if not frames:
        return 0
    ws = [wi for wi in w if wi > 0.01]
    def fingers(f):
        scn.frame_set(f); mw = rig.matrix_world; pb = rig.pose.bones
        return ((mw @ pb[side + 'Hand'].head) - (mw @ pb[side + 'ForeArm'].head)).normalized()
    def palm(f):
        scn.frame_set(f); M = rig.matrix_world @ rig.pose.bones[side + 'Hand'].matrix
        return M.col[0].xyz.normalized() * (1 if side == 'Left' else -1)
    motion.hand_pose(rig, side, frames, fingers, palm, ws)
    return max(angs)
