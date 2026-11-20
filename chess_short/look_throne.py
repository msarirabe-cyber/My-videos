import bpy, math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath='/home/user/My-videos/assets/buildings/throne_room/Throne_room.usdz')
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.render.resolution_x=640; sc.render.resolution_y=480
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=2.0
for o in bpy.data.objects:
    if o.type=='LIGHT': o.data.energy*=1
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=28
for n,loc,tgt in [('throne',(0,5,2.5),(0,12.3,1.4)),('tables',(0,0,2.2),(-6,3.5,1)),('side',(10,8,3),(0,12,1.5))]:
    cam.location=loc; cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f'/home/user/chess_work/th_{n}.png'; bpy.ops.render.render(write_still=True)
for o in bpy.data.objects: print('OB',o.name,o.type,o.parent.name if o.parent else None)
