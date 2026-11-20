import bpy, numpy as np
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath="/home/user/My-videos/assets/buildings/building_interior_effect/source/maya2sketchfab.fbx")
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.type!='MESH': continue
    b = np.array([o.matrix_world @ Vector(c) for c in o.bound_box])
    print("%-12s %-12s mn=%s mx=%s" % (o.name, o.material_slots[0].material.name if o.material_slots else '-', b.min(0).round(3), b.max(0).round(3)))
for m in bpy.data.materials:
    ims = [n.image.name for n in (m.node_tree.nodes if m.use_nodes else []) if n.type=='TEX_IMAGE' and n.image]
    print("MAT", m.name, ims)
