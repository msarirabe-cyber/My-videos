import bpy, sys
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
from lib import *
bpy.ops.wm.open_mainfile(filepath="/home/user/My-videos/lemon_short/work/film.blend")
sc = bpy.context.scene; sc.frame_set(342)
dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.collections["C_wheeler"].all_objects:
    if o.type != "MESH": continue
    e = o.evaluated_get(dg); me = e.to_mesh()
    import numpy as np
    a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", a); a = a.reshape(-1, 3)
    M_ = np.array(o.matrix_world); w = a @ M_[:3, :3].T + M_[:3, 3]
    print(o.name, o.hide_render, np.round(w.min(0), 2), np.round(w.max(0), 2), [round(x,3) for x in o.scale])
    e.to_mesh_clear()
