import bpy, sys, math, numpy as np
from mathutils import Vector
p, out = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
if p.endswith('.usdz'): bpy.ops.wm.usd_import(filepath=p)
else: bpy.ops.import_scene.fbx(filepath=p)
sc=bpy.context.scene
ms=[o for o in bpy.data.objects if o.type=='MESH']
a=np.concatenate([np.array([o.matrix_world@Vector(c) for c in o.bound_box]) for o in ms]); lo,hi=a.min(0),a.max(0); c=(lo+hi)/2; r=np.linalg.norm(hi-lo)/2
sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.use_denoising=True; sc.render.resolution_x=640; sc.render.resolution_y=480
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=1.0
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sc.collection.objects.link(sun); sun.rotation_euler=(0.7,0.2,0.8); sun.data.energy=3
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=24; cam.data.clip_end=1e5
views=[('a',(1.6,-1.6,1.1)),('b',(-1.2,1.4,0.6)),('top',(0.01,-0.3,2.2))]
if len(sys.argv)>3 and 'inside' in out: views=[('a',(0.0,-0.85,0.3)),('b',(0.0,0.85,0.3)),('c',(0.8,0,0.25))]
for n,d in views:
    cam.location=Vector(c)+Vector(d)*r*(0.9 if 'inside' not in out else 0.9)
    if 'inside' in out: cam.location=Vector(c)+Vector((d[0]*(hi-lo)[0]/2,d[1]*(hi-lo)[1]/2,-((hi-lo)[2]/2)+2.5))
    dirv=Vector(c)-cam.location; 
    if 'inside' in out: dirv=Vector((-d[0],-d[1],-0.05))
    cam.rotation_euler=dirv.to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f'{out}_{n}.png'; bpy.ops.render.render(write_still=True)
