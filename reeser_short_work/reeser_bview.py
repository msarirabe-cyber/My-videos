import bpy, sys, os, math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
bpy.ops.wm.usd_import(filepath=sys.argv[-2]); out=sys.argv[-1]
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam; cd.lens=30
sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.color_type='TEXTURE'; sc.render.resolution_x=800; sc.render.resolution_y=600
for i,(loc,tgt) in enumerate((((0,-7,2),(0,0,1.5)),((0,7,2),(0,0,1.5)),((7,0,2),(0,0,1.5)),((-5,-5,8),(0,0,0.8)))):
    cam.location=loc; cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=out+f'_b{i}.png'; bpy.ops.render.render(write_still=True)
