import bpy, math, sys, time
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
bpy.ops.import_scene.fbx(filepath='/tmp/claude-0/x/shark/source/Shark_GreatWhite.fbx')
img=bpy.data.images.load('/tmp/claude-0/x/shark/textures/Body.002-color.png')
for o in list(sc.objects):
    print(o.name,o.type,o.parent and o.parent.name, tuple(o.location), tuple(o.rotation_euler), tuple(o.scale))
    if o.type=='MESH':
        for s in o.material_slots:
            m=s.material; nt=m.node_tree; b=nt.nodes.get('Principled BSDF')
            print('  mat',m.name,[n.type for n in nt.nodes], b.inputs['Base Color'].default_value[:] if b else None, [n.image.name for n in nt.nodes if n.type=='TEX_IMAGE' and n.image])
arm=[o for o in sc.objects if o.type=='ARMATURE'][0]
print([b.name for b in arm.data.bones])
for o in sc.objects:
    if o.type=='MESH': print(o.name,[m.type for m in o.modifiers],[g.name for g in o.vertex_groups][:8])
