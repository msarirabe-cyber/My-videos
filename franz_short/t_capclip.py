import bpy, sys
sys.path.insert(0,"/home/user/franz_work")
import lib_people as P
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="/home/user/franz_work/out_test/stills.blend")
cap=bpy.data.objects["FranzSuit_leathercap"]; skin=[o for o in bpy.data.objects if o.name.startswith("FranzSuit") and o.type=='MESH' and o.material_slots and "Skin" in o.material_slots[0].material.name][0]
bvh=P.coat_bvh(cap)
dg=bpy.context.evaluated_depsgraph_get(); e=skin.evaluated_get(dg); m=e.to_mesh()
head=bpy.data.objects["FranzSuit_leathercap"].matrix_world.translation
out=0
# a skin vertex is "poking through" if it is outside the cap: ray from the head centre through the vertex hits the cap before reaching it
import mathutils
cen=sum((e.matrix_world@v.co for v in m.vertices if (e.matrix_world@v.co).z>1.5+57),Vector())
pts=[e.matrix_world@v.co for v in m.vertices]; hp=[p for p in pts if p.z>57+1.55]
c=sum(hp,Vector())/len(hp)
for p in hp:
    d=(p-c); L=d.length; hit=bvh.ray_cast(c,d.normalized(),L)
    if hit[0] is not None and (hit[0]-c).length < L-0.0005: out+=1
print("CAPCLIP skin verts outside cap:",out,"of",len(hp))
bad=[]
for p in hp:
    d=(p-c); L=d.length; hit=bvh.ray_cast(c,d.normalized(),L)
    if hit[0] is not None and (hit[0]-c).length < L-0.0005: bad.append((p-c, L-(hit[0]-c).length))
for q,dep in sorted(bad,key=lambda t:-t[1])[:12]: print("BAD rel x%.3f y%.3f z%.3f depth_mm %.1f"%(q.x,q.y,q.z,dep*1000))
