import sys, os, bpy, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
s = reset(); daylight()
objs = import_gltf(os.path.join(A, sys.argv[1], 'scene.gltf'))
for o in objs: print(o.name, o.type, tuple(round(x,2) for x in o.scale), o.parent.name if o.parent else '')
arm = [o for o in objs if o.type == 'ARMATURE'][0]
act = sys.argv[2]; fr = int(sys.argv[3])
if act != 'none':
    arm.animation_data.action = bpy.data.actions[act]
s.frame_set(fr)
from mathutils import Vector
dg = bpy.context.evaluated_depsgraph_get()
pts=[]
for o in objs:
    if o.type=='MESH':
        e=o.evaluated_get(dg); pts += [e.matrix_world@v.co for v in e.data.vertices]
import numpy as np; P=np.array(pts); print('bbox', P.min(0).round(2), P.max(0).round(2))
c=(P.min(0)+P.max(0))/2; h=P.max(0)[2]-P.min(0)[2]
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); link(cam); s.camera=cam
cam.data.lens=50
cam.location=(c[0]+0.0, c[1]-h*2.6, c[2]+0.1*h); cam.rotation_euler=(math.radians(88),0,0)
pl = bpy.data.objects.new('floor', bpy.data.meshes.new('f')); 
bpy.ops.mesh.primitive_plane_add(size=50, location=(0,0,P.min(0)[2])); assign(bpy.context.active_object, principled('fl',(0.3,0.3,0.3),0.8))
s.render.resolution_x, s.render.resolution_y = 500, 700; s.cycles.samples=16
s.render.filepath = sys.argv[4]; bpy.ops.render.render(write_still=True)
