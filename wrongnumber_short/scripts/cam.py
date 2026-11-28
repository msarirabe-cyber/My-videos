"""one flying camera: keyed every frame from a list of waypoints.
keys: [(frame, pos, target, lens, ease_to_next)], ease: 'lin' (creep) | 'io' (smoothstep travel) | 'out'"""
import bpy, math
import numpy as np
from mathutils import Vector, Euler
import lib


def _e(kind, t):
    t = min(max(t, 0.0), 1.0)
    if kind == 'io':
        return t * t * t * (t * (t * 6 - 15) + 10)          # smootherstep: soft start + soft landing
    if kind == 'out':
        return 1 - (1 - t) ** 3
    if kind == 'in':
        return t ** 2
    return t


def sample(keys, f):
    if f <= keys[0][0]:
        k = keys[0]; return Vector(k[1]), Vector(k[2]), k[3], (k[5] if len(k) > 5 else 0.0)
    for a, b in zip(keys, keys[1:]):
        if a[0] <= f <= b[0]:
            t = _e(a[4], (f - a[0]) / max(b[0] - a[0], 1e-6))
            pa, pb = Vector(a[1]), Vector(b[1]); ta, tb = Vector(a[2]), Vector(b[2])
            ra = a[5] if len(a) > 5 else 0.0; rb = b[5] if len(b) > 5 else 0.0
            if isinstance(ra, Vector) or isinstance(rb, Vector):
                va = ra if isinstance(ra, Vector) else Vector((0, 0, 1)); vb = rb if isinstance(rb, Vector) else Vector((0, 0, 1))
                return pa.lerp(pb, t), ta.lerp(tb, t), a[3] + (b[3] - a[3]) * t, va.lerp(vb, t).normalized()
            return pa.lerp(pb, t), ta.lerp(tb, t), a[3] + (b[3] - a[3]) * t, ra + (rb - ra) * t
    k = keys[-1]
    return Vector(k[1]), Vector(k[2]), k[3], (k[5] if len(k) > 5 else 0.0)


def build(keys, f0, f1, name='CAM'):
    sc = bpy.context.scene
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name)); sc.collection.objects.link(cam)
    cam.data.sensor_width = 36; cam.data.clip_start = 0.002; cam.data.clip_end = 300
    sc.camera = cam
    prev = None
    for f in range(f0, f1 + 1):
        p, t, lens, roll = sample(keys, f)
        if isinstance(roll, Vector):          # an explicit 'up' direction for the frame (e.g. a phone's top edge)
            from mathutils import Matrix
            z = (p - t).normalized(); x = roll.cross(z).normalized(); y = z.cross(x)
            q = Matrix((x, y, z)).transposed().to_quaternion()
        else:
            q = (t - p).to_track_quat('-Z', 'Y')
            if roll:
                q = q @ Euler((0, 0, math.radians(roll))).to_quaternion()
        e = q.to_euler('XYZ', prev) if prev else q.to_euler('XYZ')
        prev = e
        cam.location = p; cam.rotation_euler = e; cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('lens', frame=f)
    return cam
