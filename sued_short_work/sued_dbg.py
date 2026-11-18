import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
from sued_chars import *
arm, meshes, P, F = load_robert('flannel')
print('F', F)
for o in meshes:
    if o.data.shape_keys: print('MOD', o.name, [(m.type, m.name) for m in o.modifiers], [k.name for k in o.data.shape_keys.key_blocks])
import numpy as np
o = next(m for m in meshes if 'Eye_Std_Eye_L' in m.name)
def ev():
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); me=e.to_mesh(); r=np.array([v.co[:] for v in me.vertices]); e.to_mesh_clear(); return r
a=ev(); set_face(meshes, cross=1); b=ev()
kb=o.data.shape_keys.key_blocks['cross']
print('DIFF', np.abs(a-b).max(), kb.value, np.abs(np.array([d.co[:] for d in kb.data])-np.array([v.co[:] for v in o.data.vertices])).max(), o.data.shape_keys.use_relative, kb.relative_key.name, kb.mute)
