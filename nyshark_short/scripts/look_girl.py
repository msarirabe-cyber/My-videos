import bpy, math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
f='/home/user/My-videos/assets/characters/psx/psx_soviet_schoolgirl/source/pioner_anim.blend'
with bpy.data.libraries.load(f) as (s,d): d.objects=s.objects
for o in d.objects:
    if o: sc.collection.objects.link(o); print(o.name,o.type,tuple(round(x,2) for x in o.dimensions),[s.material.name for s in o.material_slots if s.material] if o.type=='MESH' else '')
for a in bpy.data.actions: print('ACT',a.name,a.frame_range)
ms=[o for o in sc.objects if o.type=='MESH']
cam=bpy.data.objects.new('C',bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera=cam
import mathutils
lo=Vector((1e9,)*3); hi=-lo
for o in ms:
    for c in o.bound_box:
        w=o.matrix_world@Vector(c); lo=Vector(map(min,lo,w)); hi=Vector(map(max,hi,w))
print('bbox',lo,hi)
c=(lo+hi)/2; h=hi.z-lo.z
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=1.0
sc.render.engine='CYCLES'; sc.cycles.samples=8; sc.render.resolution_x=600; sc.render.resolution_y=800
for i,(name,d) in enumerate([('front',Vector((0,-1,0))),('back',Vector((0,1,0))),('side',Vector((1,0,0)))]):
    cam.location=c+d*h*1.6; cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.lens=50
    sc.render.filepath='/tmp/claude-0/x/r/girl_%s.png'%name; bpy.ops.render.render(write_still=True)
