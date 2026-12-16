"""rare_traits_long - the 7 reused Short clips re-rendered wide (16:9) with the rising "1 in N" numbers.
Hooked into one_in_a_million_short/scripts/om_render.py and blue_eyes_short/scripts/be_render.py by RT_WIDE=om|be.
Wide = the same camera moves, with the vertical view angle kept (sensor fit vertical, 36 mm), so the 16:9 frame shows
the Short's picture plus more of the town on each side."""
import bpy, sys, os
sys.path.insert(0, '/home/user/My-videos/rare_traits_long/scripts')
import rt_numbers as NUM

# kind -> [(text, (x, y, z), height, yaw, rise at voice time, sink at voice time)]
NUMS = {'om': [], 'be': []}


def apply(kind, X, cam):
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36.0
    import importlib
    S = importlib.import_module('om_scene' if kind == 'om' else 'be_scene')
    spec = os.environ.get('RT_NUMS')
    nums = NUMS[kind] if spec is None else eval(spec)
    for text, at, h, yaw, t_up, t_down in nums:
        ob = NUM.make(text, at, height=h, yaw=yaw)
        NUM.key_rise(ob, S.T(t_up), S.T(t_down) if t_down else None)
        print('NUM', text, at, flush=True)
