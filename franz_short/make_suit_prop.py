"""Builds the held parachute-suit prop (coat + folded silk, frozen from the suited Franz) into assets/suit_prop.blend."""
import bpy, sys
sys.path.insert(0, "/home/user/franz_work")
import lib_char as C, lib_people as P
from mathutils import Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
people = bpy.data.collections.new("People"); bpy.context.scene.collection.children.link(people)
TMP = P.make_franz(people, "suit", "SuitProp"); C.place_on(TMP, 0, 0, 0, 0)
dg = bpy.context.evaluated_depsgraph_get()
out = bpy.data.collections.new("SuitPropOut"); bpy.context.scene.collection.children.link(out)
for o in [x for x in bpy.data.objects if x.name.startswith("SuitProp")]:
    keep = o.type == 'MESH' and (("_silk" in o.name) or (o.material_slots and o.material_slots[0].material and "Outfit_Top" in o.material_slots[0].material.name))
    if o.type == 'CURVE' and "silkroll" in o.name: keep = True
    if keep:
        e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg)
        n = bpy.data.objects.new("Suit_" + o.name.replace("SuitProp_", ""), me); out.objects.link(n)
        print("PART", n.name, len(me.vertices))
bpy.ops.wm.save_as_mainfile(filepath="/home/user/franz_work/assets/suit_prop_src.blend")
bpy.data.libraries.write("/home/user/franz_work/assets/suit_prop.blend", {o for o in out.objects}, fake_user=True)
print("WROTE")
