import bpy, sys, mathutils
S="/tmp/claude-0/-home-user-My-videos/501e217a-4143-5652-9df6-f80b2d3dece4/scratchpad/"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
def imp(path, x):
    before=set(bpy.data.objects)
    if path.endswith("gltf"): bpy.ops.import_scene.gltf(filepath=path)
    else: bpy.ops.import_scene.fbx(filepath=path)
    new=[o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.name.startswith("Icosphere"): bpy.data.objects.remove(o); continue
    new=[o for o in bpy.data.objects if o not in before]
    roots=[o for o in new if o.parent is None]
    for r in roots: r.location.x += x
    return new
a=imp("assets/cool_man/scene.gltf", 0)
b=imp("assets/mr_man/scene.gltf", 1.2)
c=imp("assets/dancer/source/Wave Hip Hop Dance (1).fbx", 2.4)
sc.frame_set(1)
bpy.context.view_layer.update()
for grp,name in [(a,"cool"),(b,"mr"),(c,"dancer")]:
    zs=[];xs=[]
    for o in grp:
        if o.type=="MESH":
            for v in o.bound_box:
                w=o.matrix_world@mathutils.Vector(v); zs.append(w.z); xs.append(w.x)
    print(name,"z",min(zs),max(zs),"x",min(xs),max(xs))
    for o in grp:
        if o.type=="ARMATURE": print(" anim", o.animation_data.action.name if o.animation_data and o.animation_data.action else None)
