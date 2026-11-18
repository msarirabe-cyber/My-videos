import bpy, numpy as np, sys
sys.path.insert(0, "/home/user/My-videos/gas_short/work")
from lib import canon
bpy.ops.wm.open_mainfile(filepath="/home/user/My-videos/gas_short/work/film.blend")
sc = bpy.context.scene; sc.frame_set(360); dg = bpy.context.evaluated_depsgraph_get()
m = bpy.data.objects["Object_11.003"]; me = m.evaluated_get(dg).to_mesh(); k = bpy.data.objects["duffel"]
Mi = k.matrix_world.inverted(); bb = np.array([list(c) for c in k.bound_box]); lo, hi = bb.min(0), bb.max(0); cnt = {}; pts = {}
for v in me.vertices:
    p = Mi @ (m.matrix_world @ v.co)
    if all(lo[i] + 0.004 < p[i] < hi[i] - 0.004 for i in range(3)):
        g = max(m.data.vertices[v.index].groups, key=lambda g: g.weight); n = canon(m.vertex_groups[g.group].name)[:9]; cnt[n] = cnt.get(n, 0) + 1; pts.setdefault(n, []).append(tuple(p))
print("DUF", cnt)
for n, ps in pts.items(): a = np.array(ps); print("DUF", n, a.min(0).round(3), a.max(0).round(3))
arm = [o for o in bpy.data.objects if o.type == "ARMATURE" and o.name == m.find_armature().name][0]
for b in ("LeftHand", "RightHand"):
    pb = [p for p in arm.pose.bones if b in p.name][0]; print("DUF", b, arm.matrix_world @ pb.head)
