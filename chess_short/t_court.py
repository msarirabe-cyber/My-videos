import sys; sys.path.insert(0,'/home/user/chess_work')
import bpy, math, numpy as np
from mathutils import Vector
import lib_c_sets as S
bpy.ops.wm.read_factory_settings(use_empty=True)
coll=bpy.context.scene.collection
C=S.castle(coll); bpy.context.view_layer.update()
B=S.bvh_of(C['meshes'])
for z in (1.5,4.0,8.0):
  for c0 in [Vector((0,0,z)),Vector((3,-3,z)),Vector((4,-4,z))]:
    pts=[]
    for k in range(72):
        a=2*math.pi*k/72; d=Vector((math.cos(a),math.sin(a),0))
        h=B.ray_cast(c0,d,40)
        if h[0]: pts.append((h[0].x,h[0].y))
    P=np.array(pts)
    A=np.c_[2*P,np.ones(len(P))]; bb=(P**2).sum(1); sol=np.linalg.lstsq(A,bb,rcond=None)[0]
    cx,cy=sol[0],sol[1]; r=math.sqrt(sol[2]+cx*cx+cy*cy)
    res=np.abs(np.hypot(P[:,0]-cx,P[:,1]-cy)-r)
    print('Z',z,'from',tuple(c0)[:2],'n',len(P),'center',round(cx,2),round(cy,2),'r',round(r,2),'medres',round(np.median(res),2))
# ground height grid near center
for y in np.arange(-12,13,3):
    print('G',y,' '.join('%5.2f'%(B.ray_cast(Vector((x,y,30)),Vector((0,0,-1)))[0].z) if B.ray_cast(Vector((x,y,30)),Vector((0,0,-1)))[0] else '  -  ' for x in np.arange(-12,13,3)))
