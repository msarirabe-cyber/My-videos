import bpy, sys, mathutils
def clear():
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; return
    bpy.ops.wm.read_factory_settings(use_empty=True)
def bbox(objs):
    pts=[o.matrix_world@mathutils.Vector(c) for o in objs if o.type=='MESH' for c in o.bound_box]
    if not pts: return None
    mn=[min(p[i] for p in pts) for i in range(3)]; mx=[max(p[i] for p in pts) for i in range(3)]
    return [round(v,2) for v in mn],[round(v,2) for v in mx]
which=sys.argv[-1]
clear()
if which=='gas': bpy.ops.import_scene.fbx(filepath='/root/gs/Gas_station/Gas_station.fbx')
if which=='jail': bpy.ops.import_scene.gltf(filepath='/home/user/My-videos/assets/buildings/jail_cell/scene.gltf')
if which=='cool': bpy.ops.import_scene.gltf(filepath='/home/user/My-videos/assets/characters/cool_man/scene.gltf')
if which=='girl': bpy.ops.import_scene.fbx(filepath='/home/user/My-videos/assets/characters/dancer_girl/source/Wave Hip Hop Dance (1).fbx')
bpy.context.view_layer.update()
objs=list(bpy.context.scene.objects)
print("N objs",len(objs),"bbox",bbox(objs))
meshes=[o for o in objs if o.type=='MESH']
for o in sorted(meshes,key=lambda o:-len(o.data.vertices))[:60]:
    print(o.name, len(o.data.vertices), bbox([o]), [m.name for m in o.data.materials][:4])
for o in objs:
    if o.type=='ARMATURE': print("ARM",o.name,len(o.data.bones),[b.name for b in o.data.bones][:8])
