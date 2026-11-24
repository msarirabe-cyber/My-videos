"""camera path: list of framings, each held (with a gentle creep) and joined by eased glides.
framing = dict(f0, f1, eye0, tgt0, eye1, tgt1, lens0, lens1, roll0, roll1)  (frames are GLOBAL video frames)
Between framing i (ends f1) and i+1 (starts f0) the camera glides with an ease-out curve."""
import bpy, math, numpy as np
from mathutils import Vector, Euler

def ease_out(x):   # fast start, soft landing (13.1 easing)
    x = min(max(x, 0.0), 1.0); return 1 - (1 - x) ** 3
def ease_io(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

def lerp(a, b, t): return [a[i] + (b[i] - a[i]) * t for i in range(len(a))]

def state(F, f):
    """camera (eye, tgt, lens, roll) at frame f"""
    for i, s in enumerate(F):
        if s['f0'] <= f <= s['f1']:
            t = (f - s['f0']) / max(1, s['f1'] - s['f0'])
            t = ease_io(t) * 0.35 + t * 0.65            # steady creep, slightly eased
            if 'fn' in s:                                # tracked framing: fn(f) -> (eye, tgt)
                e, g = s['fn'](f)
                return list(e), list(g), s['lens0'] + (s['lens1'] - s['lens0']) * t, s.get('roll0', 0)
            return (lerp(s['eye0'], s['eye1'], t), lerp(s['tgt0'], s['tgt1'], t),
                    s['lens0'] + (s['lens1'] - s['lens0']) * t, s.get('roll0', 0) + (s.get('roll1', 0) - s.get('roll0', 0)) * t)
        if i + 1 < len(F) and s['f1'] < f < F[i + 1]['f0']:
            n = F[i + 1]; x_ = (f - s['f1']) / (n['f0'] - s['f1']); t = ease_io(x_) if s.get('ease') == 'io' else ease_out(x_)
            e1, g1 = (s['fn'](s['f1']) if 'fn' in s else (s['eye1'], s['tgt1']))
            e2, g2 = (n['fn'](n['f0']) if 'fn' in n else (n['eye0'], n['tgt0']))
            # glide: also arc the eye a little so it never passes through the subject
            e = lerp(list(e1), list(e2), t); g = lerp(list(g1), list(g2), t)
            lift = s.get('arc', 0.0) * math.sin(math.pi * t)
            e[2] += lift
            return e, g, s['lens1'] + (n['lens0'] - s['lens1']) * t, s.get('roll1', 0) + (n.get('roll0', 0) - s.get('roll1', 0)) * t
    s = F[0] if f < F[0]['f0'] else F[-1]
    return (s['eye0'], s['tgt0'], s['lens0'], s.get('roll0', 0)) if f < F[0]['f0'] else (s['eye1'], s['tgt1'], s['lens1'], s.get('roll1', 0))

def apply(cam, F, fa, fb):
    """key the camera on every frame fa..fb (no interpolation surprises)"""
    cam.animation_data_clear()
    for f in range(fa, fb + 1):
        e, g, lens, roll = state(F, f)
        cam.location = e
        q = (Vector(g) - Vector(e)).to_track_quat('-Z', 'Y')
        if roll: q = q @ Euler((0, 0, math.radians(roll))).to_quaternion()
        cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q
        cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
        cam.data.keyframe_insert('lens', frame=f)

def T(sec): return int(round(sec * 30)) + 1     # seconds -> global frame
