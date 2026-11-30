import bpy, sys
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); f0, f1 = int(a[1]), int(a[2])
pts = [tuple(map(float, p.split(','))) for p in a[3:]]
sc = bpy.context.scene
for p in pts:
    vis = []
    for f in range(f0, f1 + 1, 3):
        sc.frame_set(f); v = world_to_camera_view(sc, sc.camera, Vector(p))
        if v.z > 0 and 0.08 < v.x < 0.92 and 0.06 < v.y < 0.94: vis.append(f)
    print('P', p, len(vis), vis[:3], vis[-3:])
