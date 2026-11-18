import bpy, sys, os
bpy.ops.wm.read_factory_settings(use_empty=True)
d=os.path.join(os.environ['KEITH_ASSETS'],'a','dave-business','source')
bpy.ops.import_scene.fbx(filepath=os.path.join(d,os.listdir(d)[0]))
for o in bpy.data.objects:
    if o.type=='MESH':
        sk=o.data.shape_keys; print('SK', o.name, len(o.data.vertices), [k.name for k in sk.key_blocks] if sk else 0, list(o.vertex_groups.keys())[:5])
