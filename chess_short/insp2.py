import bpy, sys, numpy as np
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='/home/user/My-videos/assets/props/chess/chess.fbx')
for m in bpy.data.materials:
    b=m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
    print('MAT',m.name, tuple(round(x,2) for x in (b.inputs['Base Color'].default_value if b else m.diffuse_color)), [n.type for n in m.node_tree.nodes] if m.use_nodes else '')
for o in bpy.data.objects:
    if len(o.data.polygons)<2200:
        a=np.array([o.matrix_world@Vector(c) for c in o.bound_box]); 
        cnt={}
        for p in o.data.polygons: cnt[p.material_index]=cnt.get(p.material_index,0)+1
        print(o.name,len(o.data.polygons),a.min(0).round(1),a.max(0).round(1),[s.material.name for s in o.material_slots],cnt, o.parent.name if o.parent else None)
