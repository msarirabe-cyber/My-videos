import bpy, sys, math
from mathutils import Vector
R='/home/user/My-videos/assets/'
p,out=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
if p.endswith('.usdz'): bpy.ops.wm.usd_import(filepath=R+p)
elif p.endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=R+p)
else: bpy.ops.import_scene.gltf(filepath=R+p)
for o in bpy.data.objects:
    if o.name.startswith('Icosphere'): o.hide_render=True
bpy.context.view_layer.update()
ms=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render]
pts=[o.matrix_world@Vector(c) for o in ms for c in o.bound_box]
mn=Vector([min(q[i] for q in pts) for i in range(3)]); mx=Vector([max(q[i] for q in pts) for i in range(3)])
c=(mn+mx)/2; d=(mx-mn).length
scn=bpy.context.scene; scn.render.engine='CYCLES'; scn.cycles.samples=16; scn.cycles.use_denoising=True
scn.render.resolution_x=800; scn.render.resolution_y=600
w=bpy.data.worlds.new('w'); scn.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=1.0
bpy.ops.object.light_add(type='SUN',rotation=(0.7,0.2,0.8)); bpy.context.object.data.energy=3
for i,(yaw,pit) in enumerate([(35,25),(215,25)]):
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); scn.collection.objects.link(cam); scn.camera=cam
    cam.data.clip_end=d*10; cam.data.clip_start=d/1000
    y,pp=math.radians(yaw),math.radians(pit)
    cam.location=c+Vector((math.sin(y)*math.cos(pp),-math.cos(y)*math.cos(pp),math.sin(pp)))*d*0.9
    cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
    scn.render.filepath=out+f'_{i}.png'; bpy.ops.render.render(write_still=True)
