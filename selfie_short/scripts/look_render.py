import bpy, sys, math, numpy as np
from mathutils import Vector
A='/home/user/My-videos/assets/'
OUT=sys.argv[-1]
files={'living':A+'buildings/living_room/Living_Room.usdz','house':A+'buildings/suburban_house/Suburban_House.usdz',
'office':A+'buildings/building_interior_effect/source/maya2sketchfab.fbx','car':A+'vehicles/police_car_modern/Police_car.usdz'}
for k,f in files.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if f.endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=f)
    else: bpy.ops.wm.usd_import(filepath=f)
    ms=[o for o in bpy.data.objects if o.type=='MESH']
    p=np.concatenate([np.array([o.matrix_world@Vector(c) for c in o.bound_box]) for o in ms])
    c=(p.min(0)+p.max(0))/2; r=np.linalg.norm(p.max(0)-p.min(0))/2
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=16; s.render.resolution_x=640; s.render.resolution_y=480
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=1.0
    bpy.ops.object.light_add(type='SUN',rotation=(0.7,0.2,0.8)); bpy.context.object.data.energy=3
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); s.collection.objects.link(cam); s.camera=cam
    cam.data.clip_start=r*0.001; cam.data.clip_end=r*100
    for i,(yaw,pit) in enumerate([(30,25),(210,25)]):
        y,pp=math.radians(yaw),math.radians(pit)
        cam.location=Vector(c)+Vector((math.sin(y)*math.cos(pp),-math.cos(y)*math.cos(pp),math.sin(pp)))*r*2.2
        cam.rotation_euler=(Vector(c)-cam.location).to_track_quat('-Z','Y').to_euler()
        s.render.filepath=f'{OUT}/{k}_{i}.png'; bpy.ops.render.render(write_still=True)
