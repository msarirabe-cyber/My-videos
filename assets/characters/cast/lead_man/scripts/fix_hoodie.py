"""The CC-BY hoodie (elvs_hooded_sweat_jacket1) is a ladies' cut: flatten its bust onto the male chest.
Front-torso vertices further than 1.3 cm from the skin are pulled toward it (gap -> 1.3 cm + 8 % of the excess),
with a smooth falloff; rest pose, base mesh.  ~/bpyenv/bin/python fix_hoodie.py -- <in.blend> <out.blend>"""
import bpy, sys, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
import lead
R = lead.rig(); B = lead.body()
H = lead.part(R, "elvs_hooded_sweat_jacket1")
pp = R.data.pose_position; R.data.pose_position = 'REST'
masks = [m for m in B.modifiers if m.type == 'MASK']
st = [(m, m.show_viewport) for m in masks]
for m in masks:
    m.show_viewport = False
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
e = B.evaluated_get(dg); me = e.to_mesh()
W = np.array(e.matrix_world)
bc = np.array([tuple(W[:3, :3] @ np.array(v.co) + W[:3, 3]) for v in me.vertices])
bt = BVHTree.FromPolygons([tuple(v) for v in bc], [tuple(p.vertices) for p in me.polygons], all_triangles=False)
e.to_mesh_clear()
for m, s in st:
    m.show_viewport = s
hm = H.data
Wh = np.array(H.matrix_world); iWh = np.linalg.inv(Wh)
co = np.array([tuple(v.co) for v in hm.vertices])
wc = co @ Wh[:3, :3].T + Wh[:3, 3]
sp2 = R.matrix_world @ R.data.bones["Spine2"].head_local
neck = R.matrix_world @ R.data.bones["Neck"].head_local
hips = R.matrix_world @ R.data.bones["Hips"].head_local
new = wc.copy()
moved = 0
for i, p in enumerate(wc):
    # front torso only: between the belly and the collar, in front of the spine, not the arms
    if not (hips.z - 0.04 < p[2] < neck.z - 0.06) or p[1] > sp2.y - 0.02 or abs(p[0]) > 0.17:
        continue
    loc, nrm, _, d = bt.find_nearest(Vector(p))
    if loc is None or d < 0.013:
        continue
    zc = (p[2] - (hips.z - 0.04)) / 0.05; zc2 = ((neck.z - 0.06) - p[2]) / 0.06
    xs = (0.17 - abs(p[0])) / 0.05
    w = max(0.0, min(1.0, zc, zc2, xs))
    target = 0.013 + 0.08 * (d - 0.013)
    v = (Vector(p) - loc).normalized()
    q = loc + v * (d + (target - d) * w)
    new[i] = tuple(q); moved += 1
loc_new = new @ iWh[:3, :3].T + iWh[:3, 3]
flat = loc_new.ravel()
hm.vertices.foreach_set("co", flat)
if hm.shape_keys:
    for kb in hm.shape_keys.key_blocks:
        kb.data.foreach_set("co", flat)
hm.update()
R.data.pose_position = pp
print("hoodie vertices moved", moved)
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
