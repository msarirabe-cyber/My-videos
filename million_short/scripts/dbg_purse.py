import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; from chars import *; from rig import *
import scene as SC
reset(); al = make_alice(); upd(); r = Rig(al); r.setup_ik()
bag, strap = SC.make_purse_and_strap(al, r); upd()
body = al.meshes[0]
print("body parent", body.parent and body.parent.name, body.parent_type, [ (m.type, getattr(m,'object',None) and m.object.name) for m in body.modifiers])
print("bag parent", bag.parent.name, [(m.type) for m in bag.modifiers], [g.name for g in bag.vertex_groups])
print("bag orig bbox", world_bbox([bag]) if False else None)
dg=bpy.context.evaluated_depsgraph_get(); be=bag.evaluated_get(dg); me=be.to_mesh()
import mathutils
pts=[bag.matrix_world@v.co for v in me.vertices]; print("eval z range", min(p.z for p in pts), max(p.z for p in pts))
pts=[bag.matrix_world@v.co for v in bag.data.vertices]; print("orig z range", min(p.z for p in pts), max(p.z for p in pts))
print("arm matrix", al.arm.matrix_world.to_scale(), "bag scale", bag.matrix_world.to_scale())
for b in ("mixamorig:Spine",):
    pb=al.arm.pose.bones[b]; print(b, pb.matrix_channel)
