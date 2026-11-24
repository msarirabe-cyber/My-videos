import bpy, sys
from mathutils import Vector
R='/home/user/My-videos/assets/'
def imp(p):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if p.endswith('.usdz'): bpy.ops.wm.usd_import(filepath=R+p)
    elif p.endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=R+p)
    else: bpy.ops.import_scene.gltf(filepath=R+p)
    bpy.context.view_layer.update()
    ms=[o for o in bpy.data.objects if o.type=='MESH']
    pts=[o.matrix_world@Vector(c) for o in ms for c in o.bound_box]
    mn=Vector([min(p[i] for p in pts) for i in range(3)]); mx=Vector([max(p[i] for p in pts) for i in range(3)])
    print('==',p,len(ms),'meshes; bbox',[round(v,2) for v in mn],[round(v,2) for v in mx])
    for o in ms[:40]:
        sk=len(o.data.shape_keys.key_blocks) if o.data.shape_keys else 0
        print('  ',o.name,len(o.data.vertices),'sk',sk,[m.name for m in o.data.materials][:4])
for p in sys.argv[sys.argv.index('--')+1:]: imp(p)
