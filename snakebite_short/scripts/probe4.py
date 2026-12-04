import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from mathutils import Vector
import iq30_build as B, mocap
bpy.ops.wm.read_factory_settings(use_empty=True)
for clip, s, e in (('tv_channel_surf', 0.5, 6), ('typing_laptop', 0.5, 5), ('get_up_from_chair', 0.3, 4), ('sit_down_get_up', 0.3, 8)):
    arm, meshes, objs = B.load_char('you')
    q = mocap.Sequence(fps=24); q.add(clip, start=s, end=e)
    res = mocap.apply(arm, q, start_frame=1, at=(0, 0), heading=90)
    try:
        parts = mocap.fit_chair(arm, res, back=False)
        seat = parts[0]; print('CLIP', clip, 'frames', res.frames, 'seat_top', round(seat.location.z + seat.dimensions.z / 2, 3), 'seat_xy', tuple(round(x, 3) for x in seat.location[:2]))
        for p in parts: bpy.data.objects.remove(p)
    except Exception as ex: print('CLIP', clip, 'ERR', ex)
    for o in objs: bpy.data.objects.remove(o)
os._exit(0)
