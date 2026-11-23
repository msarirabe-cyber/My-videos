"""camera paths per scene (scene-local frames, 30 fps). Each shot: (f0, f1, pos0, tgt0, pos1, tgt1, lens0, lens1, roll)
ease: fast out, soft (not zero) landing so the camera never fully stops between shots."""
import math
from mathutils import Vector

def ease(u):
    u = max(0.0, min(1.0, u))
    return 0.82 * (1 - (1 - u) ** 3) + 0.18 * u

# scene 2+3 'club' (scene frame 1 = 4.0 s of the video)
CLUB = [
    # 2: crane down from the neon sign + moon to the facade (4.0-5.6 s)
    (1, 49, (-2.3, 5.0, 7.3), (-2.0, 14.0, 6.6), (-1.7, 3.0, 2.5), (-1.6, 12.0, 2.45), 20, 22, 0),
    # 3: fast push to the window, he stands alone inside (5.6-7.6 s)
    (49, 109, (-1.7, 3.0, 2.5), (-1.6, 12.0, 2.45), (-1.32, 10.4, 1.9), (-1.28, 14.0, 1.62), 22, 30, 0),
]

def camera_at(shots, f):
    for (a, b, p0, t0, p1, t1, l0, l1, roll) in shots:
        if a <= f <= b:
            u = ease((f - a) / max(1, b - a))
            p = Vector(p0).lerp(Vector(p1), u); t = Vector(t0).lerp(Vector(t1), u)
            return p, t, l0 + (l1 - l0) * u, roll
    a, b, p0, t0, p1, t1, l0, l1, roll = shots[-1]
    return Vector(p1), Vector(t1), l1, roll

def key_camera(cam, shots, f0, f1):
    import bpy
    from common import look
    for f in range(f0, f1 + 1):
        p, t, lens, roll = camera_at(shots, f)
        look(cam, p, t, roll); cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam.data.keyframe_insert('lens', frame=f)
