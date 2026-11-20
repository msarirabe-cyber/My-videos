import sys; sys.path.insert(0,'/home/user/chess_work')
import bpy, math, numpy as np
from mathutils import Vector
import lib_c_sets as S
bpy.ops.wm.read_factory_settings(use_empty=True)
coll=bpy.context.scene.collection
C=S.castle(coll); bpy.context.view_layer.update()
B=S.bvh_of(C['meshes'])
for r in (15.5,17.0,20.0):
    zs=[]
    for k in range(24):
        a=2*math.pi*k/24; h=B.ray_cast(Vector((r*math.cos(a),r*math.sin(a),60)),Vector((0,0,-1)))
        zs.append(round(h[0].z,1) if h[0] else None)
    print('R',r,zs)
# lowest arch openings: horizontal rays from center at increasing heights, fraction of hits within r<13
for z in np.arange(-2,6,0.5):
    hits=0
    for k in range(72):
        a=2*math.pi*k/72; h=B.ray_cast(Vector((0,0,z)),Vector((math.cos(a),math.sin(a),0)),14.5)
        hits+= 1 if h[0] else 0
    print('H',z,hits)
