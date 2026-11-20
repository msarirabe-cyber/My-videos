import sys; sys.path.insert(0,'/home/user/chess_work')
import bpy
from mathutils import Vector
import lib_c_sets as S
bpy.ops.wm.read_factory_settings(use_empty=True)
coll=bpy.context.scene.collection
R=S.throne_room(coll)
for o in bpy.data.objects:
    if o.type=='MESH' and o.name.startswith('Object'): print('OBJ',o.name,o.hide_render, len(o.data.polygons))
cs=S.chess_set(coll,(0,6.5,0.15),0)
bpy.context.view_layer.update()
import numpy as np
for o in [cs['board']]+cs['table_meshes'][:3]:
    a=np.array([list(o.matrix_world@Vector(c)) for c in o.bound_box]); print('BB',o.name,a.min(0).round(3),a.max(0).round(3))
print('SQ0',cs['square'](0),'SQ63',cs['square'](63))
