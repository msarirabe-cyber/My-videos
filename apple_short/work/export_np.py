import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath='assets/manhattan/scene.usdc')
V=[];F=[];off=0
for o in bpy.context.scene.objects:
    if o.type!='MESH' or 'SAT' in o.name: continue
    me=o.data; me.calc_loop_triangles()
    v=np.array([o.matrix_world@x.co for x in me.vertices]); t=np.array([lt.vertices[:] for lt in me.loop_triangles])
    V.append(v);F.append(t+off);off+=len(v)
np.savez('work/city.npz',V=np.vstack(V),F=np.vstack(F))
g=[o for o in bpy.context.scene.objects if 'SAT' in o.name and o.type=='MESH'][0]
print('ground', [tuple(g.matrix_world@v.co) for v in g.data.vertices])
