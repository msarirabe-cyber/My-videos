import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots_c.py')).read().split("if __name__ == '__main__':")[0]
exec(compile(src, 'shots_c', 'exec'))
from bpy_extras.object_utils import world_to_camera_view
ctx = build(); fx = effects(ctx); cam = cameras(ctx); sc = ctx['sc']
pf, cp = fx['props'][0], fx['props'][1]; res = {}
for f in range(1, END + 1):
    sc.frame_set(f); bpy.context.view_layer.update(); r = None
    for o in (pf, cp):
        if o.scale[0] > 0.05:
            p = world_to_camera_view(sc, sc.camera, o.matrix_world.translation)
            r = [round(p.x, 4), round(1 - p.y, 4), round(o.scale[0], 3), round(p.z, 2)]
    res[f] = r
json.dump(res, open(os.path.join(VID, 'outputs', 'puff_track.json'), 'w')); print('TRACKED', sum(1 for v in res.values() if v)); os._exit(0)
