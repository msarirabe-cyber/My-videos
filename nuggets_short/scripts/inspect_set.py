import bpy, sys, numpy as np, math
import os as _os; REPO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from mathutils import Vector
out = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=REPO + '/assets/buildings/fast_food_interior/FAST_FOOD_INTERIOR.usdz')
dg = bpy.context.evaluated_depsgraph_get()
allmin = np.array([1e9]*3); allmax = -allmin
rows = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    bb = np.array([o.matrix_world @ Vector(c) for c in o.bound_box])
    mn, mx = bb.min(0), bb.max(0)
    allmin = np.minimum(allmin, mn); allmax = np.maximum(allmax, mx)
    rows.append((o.name, len(o.data.vertices), [m.name for m in o.data.materials][:4], mn.round(2).tolist(), mx.round(2).tolist()))
for r in sorted(rows, key=lambda r: -(np.prod(np.array(r[4])-np.array(r[3])+0.01))):
    print(r)
print('ALL', allmin.round(2), allmax.round(2), len(rows))
bpy.ops.wm.save_as_mainfile(filepath=out)
