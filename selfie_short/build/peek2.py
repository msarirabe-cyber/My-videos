import bpy, sys, math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/user/My-videos/assets/characters/cool_man/scene.gltf')
for o in bpy.data.objects:
    if o.name.startswith('Icosphere') or o.name=='Object_17': o.hide_render=True
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
print([b.name for b in arm.data.bones])
for o in bpy.data.objects:
  if o.type=='MESH': print(o.name, [m.name for m in o.data.materials], o.parent.name if o.parent else None, [m.type for m in o.modifiers])
scn=bpy.context.scene; scn.render.engine='CYCLES'; scn.cycles.samples=16
scn.render.resolution_x=600; scn.render.resolution_y=900
w=bpy.data.worlds.new('w'); scn.world=w; w.use_nodes=True
bpy.ops.object.light_add(type='SUN',rotation=(0.7,0.2,0.8)); bpy.context.object.data.energy=3
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); scn.collection.objects.link(cam); scn.camera=cam
cam.location=(0.6,-3.2,1.2); cam.rotation_euler=(Vector((0,0,0.9))-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.lens=40
scn.render.filepath='peek/cm_notop.png'; bpy.ops.render.render(write_still=True)
cam.location=(0.15,-0.7,1.62); cam.rotation_euler=(Vector((0,0,1.6))-cam.location).to_track_quat('-Z','Y').to_euler()
for o in bpy.data.objects:
    if o.name=='Object_17': o.hide_render=False
scn.render.filepath='peek/cm_face.png'; bpy.ops.render.render(write_still=True)
