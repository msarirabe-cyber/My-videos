import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; import models as MD
from mathutils import Vector
reset()
r,c,M = MD.import_walmart(); ri,ci,oi = MD.import_interior()
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def ray(o,d):
    h,loc,n,i,ob,m=sc.ray_cast(dg,Vector(o),Vector(d).normalized()); return (ob.name if h else None, tuple(round(v,2) for v in loc) if h else None)
for z in (0.5,1.5,2.5,3.5,4.5):
    print("z",z,[ (x,)+ray((x,-6,z),(0,1,0)) for x in (-6,-3,0,3,6)])
print("--- interior front wall from inside")
for x in range(-5,11):
    print(x, ray((x,4,1.2),(0,-1,0)), ray((x,4,2.6),(0,-1,0)))
# walmart storefront extents
for o in c.objects:
    if o.type=='MESH':
        a,b=world_bbox([o])
        if a.y<1 and b.y>-3 and a.x<2 and b.x>-2 and a.z<3: print("WM near door",o.name,tuple(round(v,2) for v in a),tuple(round(v,2) for v in b))
