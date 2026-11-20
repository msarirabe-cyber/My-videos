"""camera paths (eased, never still, no motion blur), visibility keys, hand helpers"""
from lib import *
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
                tgt = Vector(a[1]).lerp(Vector(b[1]), x)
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

def carry(obj, res, P, hand='RightHand', drop=0.0, f0=None):
    """keyframe a carried object so its handle (origin+drop up) stays in the hand every frame"""
    T = res.T; hi = T.map[hand]; hp = T.map['Hips']
    for i in range(len(P)):
        f = res.frames[0] + i
        h = P[i, hi]
        fwd = res.M[i, hp] @ T.R[hp].T @ np.array([0, -1.0, 0])
        yaw = math.atan2(fwd[1], fwd[0]) + math.pi / 2
        obj.location = (h[0], h[1], h[2] - drop); obj.rotation_euler = (0, 0, yaw)
        obj.keyframe_insert('location', frame=f); obj.keyframe_insert('rotation_euler', frame=f)
