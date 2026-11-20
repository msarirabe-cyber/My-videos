import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath='/home/user/My-videos/assets/buildings/throne_room/Throne_room.usdz')
for o in bpy.data.objects:
    if o.type=='MESH' and o.name not in ('Object_10','Object_11','Object_12','Object_17'): o.hide_render=True
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=8
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=3
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=35
sc.render.resolution_x=800; sc.render.resolution_y=500
for n,loc in [('f',(0.5,7.0,2.0)),('s',(4.5,10.5,2.0))]:
    cam.location=loc; cam.rotation_euler=(Vector((0,12.2,1.5))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f'/home/user/chess_work/o10_{n}.png'; bpy.ops.render.render(write_still=True)
