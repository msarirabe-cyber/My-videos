"""Scene 8 dream-bubble mini scene (plays inside the bubble, f190-280 of scene 8 = 91 frames):
a guy holds a bowl of toe fungus and eats a forkful (d1-55), then floats up off the grass toward a big red planet
(from d60 = 'Mars' 8.44 s). Rendered 640x360 frames -> _src/dream8/d_0001.png ..."""
import sys, os, math
sys.path.insert(0, '/home/user/My-videos/iq30_video/scripts68')
sys.path.insert(0, '/home/user/My-videos/mocap')
import bpy, numpy as np
from mathutils import Vector
from common import *
import mocap, props68 as P, cast as C, toeprops as T
import scene6 as S6, scene6b as B

OUTD = REPO + '/iq30_video/scripts68/_src/dream8'
N = 91


def build():
    sc = reset()
    sc.frame_start, sc.frame_end = 1, N
    daylight(1.0, sky_str=0.7)
    bpy.ops.mesh.primitive_plane_add(size=60)
    bpy.context.object.data.materials.append(mat('Grass', (0.25, 0.42, 0.15), rough=0.95))
    a, m = C.make(C.CAST[11], loc=(0, 0, 0))
    rb, T_ = B.compose(a, 1, N, (0, 0), 0, [('idle_still', 2.0, 2.0 + N / 30 + 0.3, 0.3, 1.0)],
                       overrides=[('Left', [('look_at_device', 1.6, 1.6 + N / 30 + 0.3, 0.3, 1.0)]),
                                  ('Right', [('drink_coffee', 1.0, 1.0 + N / 30 + 0.3, 0.3, 1.0)])], name='dream_eat')
    B.palm_up(T_, rb, 'Left', 0, N)
    B.write(rb, T_, 1, 'dream_eat')
    S6.hand_grip(a, curl=22)
    sc.frame_set(1)
    pnt, lb = B.hand_point(a, 'Left', 1)
    bw = T.bowl('DreamBowl', r=0.11, h=0.06)
    bw.location = pnt + Vector((0, 0, 0.012))
    chunks = []
    for k in range(14):
        c, parts = T.fungus_chunk('DC%d' % k, seed=40 + k, size=0.03)
        ang = k * 2.4
        rr = 0.065 * math.sqrt((k % 7 + 1) / 7)
        c.location = pnt + Vector((math.cos(ang) * rr, math.sin(ang) * rr, 0.045 + 0.02 * (k // 7) + 0.04 * (1 - rr / 0.065)))
        c.rotation_euler = (0.3 * math.sin(k), 0.3 * math.cos(k), ang)
        chunks.append(c)
    bpy.context.view_layer.update()
    for o in [bw] + chunks:
        B.attach(o, a, lb, 1)
    fk, _ = T.fork('DreamFork', length=0.16)
    pr, rbn = B.hand_point(a, 'Right', 1, along=0.8)
    fk.location = pr
    fk.rotation_euler = (math.radians(-60), 0, math.radians(90))
    bpy.context.view_layer.update()
    B.attach(fk, a, rbn, 1)
    B.face_track(m, 'hs', [(1, 'neutral'), (30, 'chew'), (37, 'neutral'), (44, 'chew'), (51, 'neutral'), (58, 'sheepish')], blinks=[20])
    # float up from d60 (eased), toward the planet
    for f, z in ((1, 0.0), (58, 0.0), (91, 2.2)):
        a.location.z = z
        a.keyframe_insert('location', index=2, frame=f)
    P.red_planet('Mars', r=4.0, loc=(7, 35, 14))
    cam = camera((0.4, -3.4, 1.4), (0, 0, 1.2), lens=35)
    S6.cam_path(cam, [(1, (0.3, -1.6, 1.95), (0, 0, 1.2), 35), (58, (0.35, -1.9, 2.0), (0.05, 0, 1.3), 35),
                      (91, (0.5, -4.6, 2.2), (1.2, 4, 4.4), 30)])
    return sc


if __name__ == '__main__':
    sc = build()
    if "--test" in sys.argv:
        for f in (20, 50, 91):
            sc.frame_set(f); sc.render.resolution_x, sc.render.resolution_y = 640, 360; sc.cycles.samples = 8
            sc.render.filepath = OUTD + "_t%d.png" % f; bpy.ops.render.render(write_still=True)
        sys.exit(0)
    os.makedirs(OUTD, exist_ok=True)
    sc.cycles.samples = 10
    sc.render.resolution_x, sc.render.resolution_y = 640, 360
    nearest_all()
    for f in range(1, N + 1):
        sc.frame_set(f)
        sc.render.filepath = OUTD + '/d_%04d.png' % f
        bpy.ops.render.render(write_still=True)
    print('DREAM_DONE')
