import sys
sys.path.insert(0,'/home/user/My-videos/jerome_short'); sys.path.insert(0,'/home/user/My-videos/shorts_common')
import bpy, jerome_shots as sh
from mathutils.bvhtree import BVHTree
shot=sys.argv[-1]; s=sh.build(shot); f0,f1=sh.SHOTS[shot]
bad=[]
for f in range(f0,f1+1):
    s.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); c=s.camera.matrix_world.translation
    best=(9,None)
    for o in s.objects:
        if o.type!='MESH' or o.hide_render or o.name in ('sea','wash','sand') : continue
        bb=[o.matrix_world@__import__('mathutils').Vector(v) for v in o.bound_box]
        if any(c[i]<min(p[i] for p in bb)-0.3 or c[i]>max(p[i] for p in bb)+0.3 for i in range(3)): continue
        oe=o.evaluated_get(dg); me=oe.to_mesh()
        b=BVHTree.FromPolygons([o.matrix_world@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons]); oe.to_mesh_clear()
        loc,n,i,d=b.find_nearest(c)
        if d is not None and d<best[0]: best=(d,o.name)
    if best[0]<0.15: bad.append((f,round(best[0],3),best[1]))
print('CAMCLEAR',shot,bad if bad else 'clear')
