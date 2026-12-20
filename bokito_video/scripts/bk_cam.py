"""One continuous camera from keys. Each key: (t_seconds, loc, target, lens[, ease[, roll_deg]]).
Between two keys the move uses the NEXT key's ease: 'eio' ease-in-out (default), 'eo' fast start soft landing (most glides),
'lin', or 'cut' (jump on that frame: only behind a full-frame wipe). Every frame is keyed (linear) so the path is exact.
A 'creep' never stops: callers place keys so the subject keeps changing size/position (CLAUDE.md 13.1)."""
import bpy, math
from mathutils import Vector, Quaternion


def _ease(u, kind):
    if kind == 'lin': return u
    if kind == 'eo': return 1 - (1 - u) ** 3                    # fast start, soft landing
    if kind == 'ei': return u ** 3
    if kind == 'cut': return 1.0 if u >= 1.0 else 0.0
    return u * u * (3 - 2 * u)                                   # eio


def sample(keys, t):
    """camera (loc, target, lens, roll) at time t"""
    if t <= keys[0][0]: k = keys[0]; return Vector(k[1]), Vector(k[2]), k[3], (k[5] if len(k) > 5 else 0.0)
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0]); e = _ease(u, b[4] if len(b) > 4 else 'eio')
            la, lb = Vector(a[1]), Vector(b[1]); ta, tb = Vector(a[2]), Vector(b[2])
            ra = a[5] if len(a) > 5 else 0.0; rb = b[5] if len(b) > 5 else 0.0
            return la.lerp(lb, e), ta.lerp(tb, e), a[3] + (b[3] - a[3]) * e, ra + (rb - ra) * e
    k = keys[-1]; return Vector(k[1]), Vector(k[2]), k[3], (k[5] if len(k) > 5 else 0.0)


def build(keys, fps, f0, f1, name='Cam', sensor=36.0):
    cd = bpy.data.cameras.new(name); cd.sensor_width = sensor; cd.clip_start = 0.02; cd.clip_end = 3000
    cam = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(cam)
    for f in range(f0, f1 + 1):
        t = (f - 1) / fps
        loc, tgt, lens, roll = sample(keys, t)
        q = (tgt - loc).to_track_quat('-Z', 'Y')
        if roll: q = q @ Quaternion((0, 0, 1), math.radians(roll))
        cam.location = loc; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q; cd.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); cd.keyframe_insert('lens', frame=f)
    for fc in list(cam.animation_data.action.fcurves) + list(cd.animation_data.action.fcurves):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    bpy.context.scene.camera = cam
    return cam
