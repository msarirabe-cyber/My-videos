import bpy, sys, math
from mathutils import Vector
p,out=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath='/home/user/My-videos/assets/'+p)
bpy.context.view_layer.update()
ms=[o for o in bpy.data.objects if o.type=='MESH']
pts=[o.matrix_world@Vector(c) for o in ms for c in o.bound_box]
mn=Vector([min(q[i] for q in pts) for i in range(3)]); mx=Vector([max(q[i] for q in pts) for i in range(3)])
print('BB',mn,mx)
for o in ms:
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    print(o.name,[round(min(b[i] for b in bb),1) for i in range(3)],[round(max(b[i] for b in bb),1) for i in range(3)],[m.name for m in o.data.materials][:2])
scn=bpy.context.scene; scn.render.engine='CYCLES'; scn.cycles.samples=12; scn.cycles.use_denoising=True
scn.render.resolution_x=640; scn.render.resolution_y=400
w=bpy.data.worlds.new('w'); scn.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=1.5
c=(mn+mx)/2; h=mx.z-mn.z
bpy.ops.object.light_add(type='POINT',location=(c.x,c.y,mn.z+h*0.8)); bpy.context.object.data.energy=2e3*(h/3)**2 ;bpy.context.object.data.shadow_soft_size=h*0.3
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); scn.collection.objects.link(cam); scn.camera=cam
cam.data.lens=14; cam.data.clip_start=h*0.01; cam.data.clip_end=h*50
for i,yaw in enumerate([0,90,180,270]):
    cam.location=(c.x,c.y,mn.z+h*0.5); cam.rotation_euler=(math.radians(85),0,math.radians(yaw))
    scn.render.filepath=out+f'_in{i}.png'; bpy.ops.render.render(write_still=True)
cam.location=(c.x,c.y,mx.z+h*2); cam.rotation_euler=(0,0,0); cam.data.lens=20
for o in ms:
    if o.name.lower().find('roof')>=0 or o.name.lower().find('ceil')>=0: o.hide_render=True
scn.render.filepath=out+'_top.png'; bpy.ops.render.render(write_still=True)
