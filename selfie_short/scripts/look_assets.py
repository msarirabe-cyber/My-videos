import bpy, sys, numpy as np
A='/home/user/My-videos/assets/'
files={'living':A+'buildings/living_room/Living_Room.usdz','house':A+'buildings/suburban_house/Suburban_House.usdz',
'office':A+'buildings/building_interior_effect/source/maya2sketchfab.fbx','car':A+'vehicles/police_car_modern/Police_car.usdz'}
for k,f in files.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if f.endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=f)
    else: bpy.ops.wm.usd_import(filepath=f)
    ms=[o for o in bpy.data.objects if o.type=='MESH']
    pts=[]
    for o in ms:
        bb=np.array([o.matrix_world@__import__('mathutils').Vector(c) for c in o.bound_box]); pts.append(bb)
    p=np.concatenate(pts)
    print('==',k,len(ms),'meshes; bounds',p.min(0).round(2),p.max(0).round(2))
    for o in sorted(ms,key=lambda o:-len(o.data.vertices))[:40]:
        bb=np.array([o.matrix_world@__import__('mathutils').Vector(c) for c in o.bound_box])
        print('  ',o.name[:40],len(o.data.vertices),bb.min(0).round(2),bb.max(0).round(2),[m.name[:20] for m in o.data.materials][:3])
    print('  imgs',[i.name for i in bpy.data.images][:30])
