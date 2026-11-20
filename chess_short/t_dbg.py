import sys; sys.path.insert(0,'/home/user/chess_work')
import bpy, numpy as np
import lib_c_people as CP, lib_char as C
bpy.ops.wm.read_factory_settings(use_empty=True)
coll=bpy.context.scene.collection
inv=CP.make_inventor(coll); sa=CP.make_servant(coll,0)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type!='MESH' or not o.visible_get(): continue
    e=o.evaluated_get(dg); m=e.to_mesh(); 
    if len(m.vertices)==0: print('EMPTY',o.name); continue
    ws=np.array([list(e.matrix_world@v.co) for v in m.vertices]); e.to_mesh_clear()
    print(o.name, len(ws), ws.min(0).round(2), ws.max(0).round(2), [s.material.name for s in o.material_slots][:3], 'scale',tuple(round(x,3) for x in o.matrix_world.to_scale()))
