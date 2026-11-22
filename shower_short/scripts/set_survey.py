import bpy, sys, mathutils
R="/home/user/My-videos/assets/"
def stats(tag):
    print("==",tag, len(bpy.data.objects))
    for o in bpy.data.objects:
        if o.type=='MESH':
            bb=[o.matrix_world@mathutils.Vector(c) for c in o.bound_box]
            mn=[min(v[i] for v in bb) for i in range(3)]; mx=[max(v[i] for v in bb) for i in range(3)]
            print("M",o.name,"|",o.parent.name if o.parent else None,"|", len(o.data.vertices), [round(x,2) for x in mn],[round(x,2) for x in mx], [m.name if m else None for m in o.data.materials][:5])
        elif o.type!='EMPTY': print(o.type,o.name)
    for m in bpy.data.materials:
        if m.use_nodes:
            print("MAT",m.name,m.blend_method,[(n.image.filepath.split('/')[-1] if n.image else '') for n in m.node_tree.nodes if n.type=='TEX_IMAGE'])
which=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
P={"house":"buildings/suburban_house/Suburban_House.usdz","living":"buildings/living_room/Living_Room.usdz","apt":"buildings/modern_apartment_interior/Modern_apartment_interior.usdz","car":"vehicles/police_car_modern/Police_car.usdz","bath":"buildings/bathroom_interior/scene.gltf"}[which]
if P.endswith("usdz"): bpy.ops.wm.usd_import(filepath=R+P)
else: bpy.ops.import_scene.gltf(filepath=R+P)
stats(which)
