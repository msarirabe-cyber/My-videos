import bpy, addon_utils, sys
from mathutils import Vector
for name,path in [("cool","/home/user/franz_work/assets/cool_man/scene.gltf"),("mr","/home/user/franz_work/assets/mr_man/scene.gltf")]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    print("=====",name)
    for o in bpy.data.objects:
        print(o.type,o.name,"parent",o.parent.name if o.parent else None, "scale",tuple(round(v,3) for v in o.scale), "dims",tuple(round(v,3) for v in o.dimensions))
    for a in bpy.data.actions: print("action",a.name,a.frame_range)
    arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    print("bones",len(arm.data.bones),[b.name for b in arm.data.bones][:80])
    bpy.context.view_layer.update()
    zs=[];
    for o in bpy.data.objects:
        if o.type=='MESH':
            dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); m=e.to_mesh()
            ws=[ (o.matrix_world@v.co) for v in m.vertices]; zs+= [w.z for w in ws]
            print(" mesh",o.name,len(m.vertices),"z",round(min(w.z for w in ws),3),round(max(w.z for w in ws),3), "mats",[s.material.name for s in o.material_slots if s.material])
            e.to_mesh_clear()
    print("overall z",min(zs),max(zs))
