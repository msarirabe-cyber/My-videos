"""Final render of one shot.  python render.py <shot 1-5> [res_x res_y samples] [frame_step]
Frames go to tv_short/frames/s<shot>/####.png (local frame numbers 1..N)."""
import bpy, sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import shots, scene as sc, mocap
from mathutils import Vector
args = [a for a in sys.argv[sys.argv.index(__file__) + 1:]] if __file__ in sys.argv else sys.argv[1:]
SHOT = int(args[0])
RX, RY, SAMP = (int(args[1]), int(args[2]), int(args[3])) if len(args) >= 4 else (720, 1280, 20)
STEP = int(args[4]) if len(args) >= 5 else 1
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(os.environ.get('OUTROOT', os.path.join(REPO, 'tv_short', 'frames')), f's{SHOT}')
os.makedirs(OUT, exist_ok=True)
N = shots.nframes(SHOT - 1)


def cam_rig(lens):
    cam = sc.camera(lens=lens)
    tgt = bpy.data.objects.new('CamTarget', None); bpy.context.scene.collection.objects.link(tgt)
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    return cam, tgt


def key_path(obj, keys):
    """keys: list of (frame, Vector) - bezier eased"""
    for f, p in keys:
        obj.location = p; obj.keyframe_insert('location', frame=f)
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'


def head(arm):
    return arm.matrix_world @ arm.pose.bones['Head'].head


def eyes(arm):
    return (arm.matrix_world @ arm.pose.bones['Eyeball.L'].head + arm.matrix_world @ arm.pose.bones['Eyeball.R'].head) / 2


extra = {}
def S():
    return bpy.context.scene
if SHOT == 1:
    d, arm, res = shots.shot1()
    cam, tgt = cam_rig(55)
    S().frame_set(1); e = eyes(arm); hp = head(arm)
    sc.rim(hp, (0.5, 0.9, 0.7), 90)
    # tight on the face, then one continuous pull back (and up/right) to show him on the couch facing the black TV
    # tight on the face, then one continuous pull back around his right side and up over the couch back:
    # ends behind his shoulder with him in the foreground and the black TV ahead of him
    key_path(cam, [(1, e + Vector((0.10, -0.42, 0.02))), (20, Vector((2.25, -1.05, 1.30))),
                   (N, Vector((2.38, -0.10, 1.58)))])
    key_path(tgt, [(1, e), (20, Vector((1.50, -1.25, 0.95))), (N, Vector((1.62, -2.10, 0.92)))])
    cam.data.lens = 55
    cam.data.keyframe_insert('lens', frame=1); cam.data.lens = 17; cam.data.keyframe_insert('lens', frame=N)
    # head position per frame for the IDIOT arrow overlay
    pts = []
    for f in range(1, N + 1):
        S().frame_set(f)
        from bpy_extras.object_utils import world_to_camera_view
        v = world_to_camera_view(S(), cam, head(arm) + Vector((0, 0, 0.05)))
        pts.append((f, v.x, v.y))
    extra['head2d'] = pts
elif SHOT == 2:
    d, arm, res, fc = shots.shot2()
    extra['slap_frame'] = fc
    cam, tgt = cam_rig(30)
    S().frame_set(1); hp = head(arm)
    sc.rim(hp, (0.3, -0.9, 0.7), 70, (0.75, 0.85, 1.0))
    side = Vector((sc.TV_X[0] + 0.15, -4.33, 1.22))
    # over his left shoulder toward the TV; slow push-in, settles on the palm hitting the TV side
    key_path(cam, [(1, hp + Vector((0.55, 1.05, 0.12))), (N, hp + Vector((0.42, 0.78, 0.04)))])
    key_path(tgt, [(1, side * 0.6 + hp * 0.4 + Vector((0.05, 0, -0.1))), (fc, side + Vector((0.10, 0.12, -0.05))), (N, side + Vector((0.12, 0.14, -0.05)))])
elif SHOT == 3:
    d, arm, res, h = shots.shot3()
    cam, tgt = cam_rig(18)
    S().frame_set(1); hp = head(arm)
    sc.rim(hp, (0.2, 1.0, 0.8), 90)
    # low angle beside the TV looking up at him; the aim tilts up with the raised hammer then follows it down
    tk = []
    for f in range(1, N + 1, 3):
        S().frame_set(f); hh = h.matrix_world @ Vector((0, 0, 0.3)); tk.append((f, head(arm) * 0.55 + hh * 0.45 + Vector((0, 0, -0.15))))
    S().frame_set(N); hh = h.matrix_world @ Vector((0, 0, 0.3)); tk.append((N, head(arm) * 0.5 + hh * 0.5 + Vector((0, 0, -0.1))))
    # smooth the aim path (no jitter)
    import numpy as np
    P = np.array([tuple(p) for _, p in tk]); Ps = mocap.smooth(P, 1.2)
    key_path(tgt, [(f, Vector(p)) for (f, _), p in zip(tk, Ps)])
    key_path(cam, [(1, Vector((hp.x - 0.95, -3.98, 0.78))), (N, Vector((hp.x - 0.80, -3.98, 0.70)))])
elif SHOT == 4:
    d = sc.build(); cr, m = shots.crack()
    shots.animate_crack(m, 1, 9)
    shots.sparks(1); shots.smoke(3, N)
    cam, tgt = cam_rig(32)
    # close on the screen at the hit point, slow pull back
    key_path(cam, [(1, shots.HIT + Vector((0.10, 0.62, 0.02))), (N, shots.HIT + Vector((0.18, 1.20, 0.08)))])
    key_path(tgt, [(1, shots.HIT), (N, shots.HIT + Vector((0.02, 0, 0.0)))])
elif SHOT == 5:
    d = sc.build()
    cam, tgt = cam_rig(24)
    p = sc.PLUG_POS; o = sc.OUTLET_POS
    arrive = int(round((8.6 - shots.CUTS[4]) * shots.FPS))
    # start behind the TV on the cable, glide down the gap along it, along the floor, arrive on the plug
    key_path(cam, [(1, Vector((2.42, -4.66, 1.20))), (14, Vector((2.45, -4.67, 0.62))),
                   (28, Vector((2.80, -4.69, 0.30))), (arrive, Vector((3.62, -4.28, 0.30))),
                   (N, Vector((3.52, -4.40, 0.22)))])
    key_path(tgt, [(1, Vector((2.21, -4.53, 0.85))), (14, Vector((2.30, -4.67, 0.25))),
                   (28, Vector((2.75, -4.71, 0.02))), (arrive, (p + o) / 2 + Vector((-0.02, 0, -0.04))),
                   (N, (p + o) / 2 + Vector((-0.01, -0.02, -0.05)))])
    cam.data.keyframe_insert('lens', frame=1); cam.data.lens = 30; cam.data.keyframe_insert('lens', frame=N)
    sc.rim(p, (0.4, 0.5, 0.5), 25)

S().render.resolution_x, S().render.resolution_y = RX, RY
S().cycles.samples = SAMP; S().cycles.max_bounces = 4; S().cycles.use_adaptive_sampling = True
S().render.use_motion_blur = False
S().render.image_settings.file_format = 'PNG'
S().frame_start, S().frame_end, S().frame_step = 1, N, STEP
S().render.filepath = os.path.join(OUT, '')
if extra:
    json.dump(extra, open(os.path.join(OUT, 'extra.json'), 'w'))
if os.environ.get('SAVE_BLEND'):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f'shot{SHOT}.blend'))
bpy.ops.render.render(animation=True)
print('DONE shot', SHOT, 'frames', N)
