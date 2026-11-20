"""camera paths (eased, never still, no motion blur), visibility keys, hand helpers"""
from lib import *
from mathutils import Quaternion
import mocap
FPS = 30

def F(t):            # seconds -> frame number (frame 1 = t 0)
    return int(round(t * FPS)) + 1

def ease_out(x):     # start fast, land soft (most distance in the first half)
    return 1 - (1 - x) ** 3

def ease_inout(x):
    return x * x * (3 - 2 * x)

def lin(x): return x

class CamPath:
    """list of moves: (t0, t1, (pos0, tgt0, lens0, roll0), (pos1, tgt1, lens1, roll1), ease)"""
    def __init__(self, cam):
        self.cam = cam; self.moves = []
    def add(self, t0, t1, a, b, ease=ease_out, via=None):
        self.moves.append((t0, t1, a, b, ease, via)); return self
    def at(self, t):
        for i, (t0, t1, a, b, e, via) in enumerate(self.moves):
            if t0 <= t < t1 or (t >= t1 and i == len(self.moves) - 1 and t <= t1 + 1e-6):
                x = e(min(1.0, (t - t0) / (t1 - t0)))
                if via:   # quadratic bezier through a control point (curved travel around obstacles)
                    A, C, B = Vector(a[0]), Vector(via), Vector(b[0])
                    pos = (1 - x) ** 2 * A + 2 * (1 - x) * x * C + x * x * B
                else:
                    pos = Vector(a[0]).lerp(Vector(b[0]), x)
                ta = a[1](t) if callable(a[1]) else a[1]; tb = b[1](t) if callable(b[1]) else b[1]
                tgt = Vector(ta).lerp(Vector(tb), x)
                lens = a[2] + (b[2] - a[2]) * x; roll = a[3] + (b[3] - a[3]) * x
                return pos, tgt, lens, roll
        return None
    def bake(self, f0, f1):
        cam = self.cam
        for f in range(f0, f1 + 1):
            r = self.at((f - 1) / FPS)
            if r is None: continue
            pos, tgt, lens, roll = r
            cam.location = pos
            q = (tgt - pos).to_track_quat('-Z', 'Y'); e = q.to_euler(); cam.rotation_euler = e
            cam.rotation_euler.rotate_axis('Z', math.radians(roll))
            cam.data.lens = lens
            cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
            cam.data.keyframe_insert('lens', frame=f)
        for fc in _fcurves(cam) + _fcurves(cam.data):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'

def _fcurves(idb):
    ad = idb.animation_data
    if not ad or not ad.action: return []
    a = ad.action
    if hasattr(a, 'fcurves'): return list(a.fcurves)
    return [fc for l in a.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]

def show_between(objs, f0, f1):
    """visible (render) only for frames f0..f1"""
    for o in objs:
        for f, v in ((1, True), (f0, False), (f1 + 1, True)):
            if f < 1: continue
            o.hide_render = v; o.hide_viewport = v
            o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
        for fc in _fcurves(o):
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

def char_objs(root):
    return [root] + list(root.children_recursive)

def joints(arm, res):
    """world positions of joints per frame: dict name -> (F,3)"""
    P = mocap.target_fk(res.T, res.M, res.hips)
    return P

def joint(res, P, name):
    return P[:, res.T.map[name]]

def carry(obj, res, P, hand='RightHand', drop=0.0, f0=None, tilt=(0.0, 0.0), fwd_off=0.0, frames=None, yaw_off=0.0, palm=0.0):
    """keyframe a carried object so its grip point (origin + drop up) stays in the hand every frame.
    tilt = (pitch, roll) radians relative to the body facing; fwd_off pushes it forward of the hand"""
    T = res.T; hi = T.map[hand]; hp = T.map['Hips']
    for i in range(len(P)):
        f = res.frames[0] + i
        h = P[i, hi]
        if palm:   # from the wrist joint forward to the middle of the palm
            fa = T.map[hand.replace('Hand', 'ForeArm')]; dv = P[i, hi] - P[i, fa]; h = h + dv / (np.linalg.norm(dv) + 1e-9) * palm
        fwd = res.M[i, hp] @ T.R[hp].T @ np.array([0, -1.0, 0])
        yaw = math.atan2(fwd[1], fwd[0]) + math.pi / 2
        if frames and not (frames[0] <= f <= frames[1]): continue
        fv = np.array([math.cos(yaw - math.pi / 2), math.sin(yaw - math.pi / 2), 0.0])
        obj.location = (h[0] + fv[0] * fwd_off, h[1] + fv[1] * fwd_off, h[2] - drop)
        obj.rotation_euler = Euler((tilt[0], tilt[1], yaw + yaw_off), 'ZXY') if False else (tilt[0], tilt[1], yaw + yaw_off)
        obj.keyframe_insert('location', frame=f); obj.keyframe_insert('rotation_euler', frame=f)

def ray_down(x, y, z0=2.0, ignore=()):
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    o = Vector((x, y, z0))
    for _ in range(10):
        r = sc.ray_cast(dg, o, Vector((0, 0, -1)))
        if not r[0]: return None
        if r[4] in ignore: o = r[1] - Vector((0, 0, 0.001)); continue
        return r[1], r[4]
def ray(o, d):
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    r = sc.ray_cast(dg, Vector(o), Vector(d).normalized())
    return (r[1], r[4]) if r[0] else (None, None)

def rel(base, heading, fwd=0.0, right=0.0, up=0.0):
    """point relative to a character: heading in mocap degrees (0 = facing -Y, 90 = +X)"""
    base = tuple(base) + (0.0,) * (3 - len(base))
    h = math.radians(heading); f = Vector((math.sin(h), -math.cos(h), 0)); r = Vector((f.y, -f.x, 0))
    return tuple(Vector(base) + f * fwd + r * right + Vector((0, 0, up)))

def follow(res, P, joint, off=(0, 0, 0)):
    """camera target that follows a joint over time (for CamPath)"""
    J = P[:, res.T.map[joint]]
    def f(t):
        i = int(round(t * FPS)) + 1 - res.frames[0]; i = max(0, min(len(J) - 1, i))
        return tuple(J[i] + np.array(off))
    return f

def grip(arm, side='Right', deg=55.0, thumb=25.0):
    """curl one hand's fingers (finger pose for holding an object) on top of the mocap action"""
    import re
    act = arm.animation_data.action
    for pb in arm.pose.bones:
        n = pb.name.split(':')[-1]
        m = re.match(side + r'Hand(Thumb|Index|Middle|Ring|Pinky)(\d)', n)
        if not m: continue
        ang = math.radians(thumb if m.group(1) == 'Thumb' else deg)
        q = Euler((ang, 0, 0)).to_quaternion()
        fcs = [fc for fc in _fcurves(arm) if fc.data_path == f'pose.bones["{pb.name}"].rotation_quaternion']
        if len(fcs) == 4:
            fcs.sort(key=lambda fc: fc.array_index)
            n_ = len(fcs[0].keyframe_points)
            for i in range(n_):
                cur = Quaternion([fcs[k].keyframe_points[i].co[1] for k in range(4)]) @ q
                for k in range(4): fcs[k].keyframe_points[i].co[1] = cur[k]
            for fc in fcs: fc.update()
        else:
            pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = pb.rotation_quaternion @ q
