"""rare_traits_long - the 7 reused Short clips re-rendered wide (16:9) with the rising "1 in N" numbers.
Hooked into one_in_a_million_short/scripts/om_render.py and blue_eyes_short/scripts/be_render.py by RT_WIDE=om|be.
Wide = the same camera moves, with the vertical view angle kept (sensor fit vertical, 36 mm), so the 16:9 frame shows
the Short's picture plus more of the town on each side."""
import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, '/home/user/My-videos/rare_traits_long/scripts')
import rt_numbers as NUM

# kind -> [(text, (x, y, z), height, yaw, rise at voice time, sink at voice time)]
NUMS = {'om': [], 'be': []}


_PENDING = []


def apply(kind, X, cam):
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36.0
    import importlib
    S = importlib.import_module('om_scene' if kind == 'om' else 'be_scene')
    spec = os.environ.get('RT_NUMS')
    nums = NUMS[kind] if spec is None else eval(spec)
    for text, at, h, yaw, t_up, t_down in nums:
        if isinstance(at, tuple) and at and at[0] in ('anchor', 'fixed'):
            _PENDING.append((S, cam, text, at, h, yaw, t_up, t_down)); continue    # placed once the camera is keyed
        ob = NUM.make(text, at, height=h, yaw=yaw)
        NUM.key_rise(ob, S.T(t_up), S.T(t_down) if t_down else None)
        print('NUM', text, at, flush=True)


def place():
    """anchor numbers: ('anchor', x, y, R, t_view) = stand R metres beyond the group at (x, y), on the far side from
    where the camera is at t_view (so the pull back shows the group in front of its number), facing the camera,
    leaning back `tilt` degrees (the 4th field) so a high camera still reads it. Extras standing in its footprint go."""
    sc = bpy.context.scene
    for S, cam, text, at, h, tilt, t_up, t_down in _PENDING:
        if at[0] == 'fixed':             # ('fixed', x, y, yaw_deg): a placement an earlier anchor run printed
            _, fx, fy, fyaw = at; yaw = math.radians(fyaw); base = Vector((fx, fy)); d = Vector((-math.sin(yaw), math.cos(yaw)))
        else:
            _, ax, ay, R, t_view = at
            sc.frame_set(S.T(t_view)); bpy.context.view_layer.update()
            mw = cam.matrix_world; fw = -(mw.to_3x3() @ Vector((0, 0, 1))); up = mw.to_3x3() @ Vector((0, 1, 0))
            d = Vector((fw.x, fw.y))
            if d.length < 0.3: d = Vector((up.x, up.y))
            d.normalize()
            base = Vector((ax, ay)) + d * R
            yaw = math.atan2(-d.x, d.y)
        ob = NUM.make(text, (base.x, base.y, 0.0), height=h, yaw=math.degrees(yaw))
        ob.rotation_euler = (math.radians(90 - tilt), 0, yaw)
        W = 0.62 * h * len(text); ux = Vector((math.cos(yaw), math.sin(yaw)))
        gone = 0
        for o in list(sc.objects):
            if not (o.type == 'ARMATURE' or (o.type == 'EMPTY' and o.instance_type == 'COLLECTION')): continue
            q = Vector((o.matrix_world.translation.x, o.matrix_world.translation.y)) - base
            if abs(q.dot(ux)) < W / 2 + 0.4 and -0.7 < q.dot(d) < h * math.sin(math.radians(tilt)) + 0.7:
                for c in [o, *o.children_recursive]: c.hide_render = True
                gone += 1
        NUM.key_rise(ob, S.T(t_up), S.T(t_down) if t_down else None)
        print('NUM', text, tuple(round(v, 2) for v in base), 'yaw', round(math.degrees(yaw)), 'hid', gone, flush=True)
