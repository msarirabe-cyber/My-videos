"""Second hoodie pass (independent review: 'inflated like a padded suit, balloon sleeves'): every hoodie vertex below
the collar (sleeves, back, sides) further than 1.6 cm from the skin is pulled toward it: gap -> 1.6 cm + 30 % of the
excess. The hood (above the collar line, behind the neck) is left alone. Rest pose, base mesh.
~/bpyenv/bin/python fix_hoodie2.py -- <in.blend> <out.blend>"""
import bpy, sys, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
import lead
R = lead.rig(); B = lead.body(); H = lead.part(R, "elvs_hooded_sweat_jacket1")
R.data.pose_position = 'REST'
mods = [(m, m.show_viewport) for m in B.modifiers if m.type in ('MASK', 'SUBSURF')]
for m, _ in mods:
    m.show_viewport = False
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
e = B.evaluated_get(dg); me = e.to_mesh()
W = np.array(e.matrix_world)
bc = [tuple(W[:3, :3] @ np.array(v.co) + W[:3, 3]) for v in me.vertices]
bt = BVHTree.FromPolygons(bc, [tuple(p.vertices) for p in me.polygons], all_triangles=False)
e.to_mesh_clear()
for m, s in mods:
    m.show_viewport = s
neck = R.matrix_world @ R.data.bones["Neck"].head_local
hm = H.data
Wh = np.array(H.matrix_world); iWh = np.linalg.inv(Wh)
co = np.array([tuple(v.co) for v in hm.vertices])
wc = co @ Wh[:3, :3].T + Wh[:3, 3]
new = wc.copy(); moved = 0
for i, p in enumerate(wc):
    if p[2] > neck.z - 0.03:                      # hood / collar: keep
        continue
    loc, nrm, _, d = bt.find_nearest(Vector(p))
    if loc is None or d < 0.016:
        continue
    w = min(1.0, (neck.z - 0.03 - p[2]) / 0.05)
    target = 0.016 + 0.3 * (d - 0.016)
    v = (Vector(p) - loc).normalized()
    new[i] = tuple(loc + v * (d + (target - d) * w)); moved += 1
flat = (new @ iWh[:3, :3].T + iWh[:3, 3]).ravel()
hm.vertices.foreach_set("co", flat)
if hm.shape_keys:
    for kb in hm.shape_keys.key_blocks:
        kb.data.foreach_set("co", flat)
hm.update()
R.data.pose_position = 'POSE'
print("deflated", moved)
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
