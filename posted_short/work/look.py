import bpy, sys, math, numpy as np
from mathutils import Vector
A="/home/user/My-videos/assets/"
args=sys.argv[sys.argv.index('--')+1:]
path,scale,engine,out=args[0],float(args[1]),args[2],args[3]
bpy.ops.wm.read_factory_settings(use_empty=True)
f=A+path
if f.endswith('.gltf') or f.endswith('.glb'): bpy.ops.import_scene.gltf(filepath=f)
elif f.endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=f)
else: bpy.ops.wm.usd_import(filepath=f)
for o in bpy.data.objects:
    if o.parent is None: o.scale=[v*scale for v in o.scale]
bpy.context.view_layer.update()
pts=[o.matrix_world@Vector(c) for o in bpy.data.objects if o.type=='MESH' and o.name!='Icosphere' for c in o.bound_box]
p=np.array(pts); mn,mx=p.min(0),p.max(0); c=(mn+mx)/2; r=np.linalg.norm(mx-mn)/2
print("bounds",mn.round(2),mx.round(2))
scn=bpy.context.scene
scn.render.engine=engine
if engine=='CYCLES': scn.cycles.samples=16; scn.cycles.device='CPU'
scn.render.resolution_x=640; scn.render.resolution_y=480
w=bpy.data.worlds.new('w'); scn.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=1.0
bpy.ops.object.light_add(type='SUN',rotation=(0.7,0.2,0.8)); bpy.context.object.data.energy=3
cam=bpy.data.objects.new('C',bpy.data.cameras.new('C')); scn.collection.objects.link(cam); scn.camera=cam
for i,(yaw,pit) in enumerate([(30,20),(150,20),(270,60)]):
    y,pp=math.radians(yaw),math.radians(pit)
    cam.location=Vector(c)+Vector((math.sin(y)*math.cos(pp),-math.cos(y)*math.cos(pp),math.sin(pp)))*r*2.2
    cam.rotation_euler=(Vector(c)-cam.location).to_track_quat('-Z','Y').to_euler()
    scn.render.filepath=f"{out}_{i}.png"; bpy.ops.render.render(write_still=True)
