"""camera moves: keys (time, loc, target, lens, roll, ease) -> per-frame keyframes (no motion blur)"""
import bpy, math
from mathutils import Vector


def ease(u, kind):
    u = max(0.0, min(1.0, u))
    if kind == 'out':      # start fast, land soft
        return 1 - (1 - u) ** 2.6
    if kind == 'inout':
        return u * u * (3 - 2 * u)
    if kind == 'soft':     # gentle start and end, for travel moves
        return u * u * u * (u * (6 * u - 15) + 10)
    return u


def sample(keys, t):
    if t <= keys[0][0]: k = keys[0]; return Vector(k[1]), Vector(k[2]), k[3], k[4]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u = ease((t - a[0]) / (b[0] - a[0]), b[5] if len(b) > 5 else 'lin')
            L = Vector(a[1]).lerp(Vector(b[1]), u); Tg = Vector(a[2]).lerp(Vector(b[2]), u)
            return L, Tg, a[3] + (b[3] - a[3]) * u, a[4] + (b[4] - a[4]) * u
    k = keys[-1]; return Vector(k[1]), Vector(k[2]), k[3], k[4]


def bake(cam, keys, f0, f1, fps=30, follow=None, avoid=None):
    """follow(t) -> Vector offset added to loc and target (to track a moving subject)"""
    cam.rotation_mode = 'XYZ'
    for f in range(f0, f1 + 1):
        t = (f - 1) / fps
        L, Tg, lens, roll = sample(keys, t)
        if follow:
            o = follow(t); L = L + o; Tg = Tg + o
        if avoid:
            L = avoid(f, L)
        cam.location = L
        q = (Tg - L).to_track_quat('-Z', 'Y'); e = q.to_euler()
        cam.rotation_euler = e
        if roll: cam.rotation_euler.rotate_axis('Z', math.radians(roll))
        cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('lens', frame=f)
    for fc in list(cam.animation_data.action.fcurves) + list(cam.data.animation_data.action.fcurves):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
