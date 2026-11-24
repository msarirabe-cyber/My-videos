import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import chars, mocap, set as S
import numpy as np
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
out = sys.argv[-1]
scn = bpy.context.scene
scn.render.engine = 'CYCLES'; scn.cycles.samples = 24; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 540, 960
R = S.build_room()
dg = bpy.context.evaluated_depsgraph_get()
for y in (-0.3, -0.5, -0.7, -0.9, -1.1):
    hit = scn.ray_cast(dg, Vector((1.9, y, 2.0)), Vector((0, 0, -1)))
    print('SEAT', y, round(hit[1].z, 3), hit[4].name if hit[0] else None)
b = mocap.load_clip('lay_down'); print('LEN', len(b.local) * b.frame_time)
