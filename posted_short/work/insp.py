import bpy, sys, numpy as np
from mathutils import Vector
A="/home/user/My-videos/assets/"
def bbox(objs):
    pts=[]
    for o in objs:
        if o.type!='MESH': continue
        for c in o.bound_box: pts.append(o.matrix_world@Vector(c))
    p=np.array(pts); return p.min(0).round(2),p.max(0).round(2)
for path in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    b=set(bpy.data.objects)
    f=A+path
    if f.endswith('.gltf') or f.endswith('.glb'): bpy.ops.import_scene.gltf(filepath=f)
    elif f.endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=f)
    else: bpy.ops.wm.usd_import(filepath=f)
    new=[o for o in bpy.data.objects if o not in b]
    bpy.context.view_layer.update()
    print("=====",path,len(new),"objs; meshes",sum(o.type=='MESH' for o in new), bbox(new))
    for o in new:
        if o.type=='MESH':
            mn,mx=bbox([o]); print("  ",o.name[:40],o.type,len(o.data.vertices),[m.name[:25] for m in o.data.materials if m][:4],mn,mx)
        elif o.type=='ARMATURE': print("  ARM",o.name,len(o.data.bones),[b.name for b in o.data.bones][:6])
