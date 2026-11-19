import bpy, sys
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
import numpy as np
from lib import *
bpy.ops.wm.open_mainfile(filepath="/home/user/My-videos/lemon_short/work/film.blend")
sc = bpy.context.scene
ob = [o for o in bpy.data.collections["C_wheeler"].all_objects if o.name == "Object_11"][0]
a = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get("co", a); print("rest nan", np.isnan(a).sum())
print([m.type for m in ob.modifiers], ob.parent.name if ob.parent else None, ob.parent_type)
for f in (1, 60, 200, 342, 600):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); me = e.to_mesh()
    b = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", b); print(f, "nan", np.isnan(b).sum()); e.to_mesh_clear()
arm = [o for o in bpy.data.collections["C_wheeler"].objects if o.type == "ARMATURE"][0]
sc.frame_set(342)
for pb in arm.pose.bones:
    m = np.array(pb.matrix)
    if np.isnan(m).any(): print("NAN bone", pb.name)
