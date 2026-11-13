import bpy, sys, os, math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
bpy.ops.wm.usd_import(filepath=sys.argv[-2]); out=sys.argv[-1]
# label each mesh with a text object at its bbox center (top-down)
for o in list(bpy.data.objects):
    if o.type!='MESH': continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]; c=sum(bb,Vector())/8
    bpy.ops.object.text_add(location=(c.x,c.y,3.5)); t=bpy.context.object; t.data.body=o.name.replace('Object_',''); t.data.size=0.22
    m=bpy.data.materials.new('r'); m.diffuse_color=(1,0,0,1); t.data.materials.append(m)
for o in bpy.data.objects:
    if o.type=='MESH' and o.name in ('Object_10','Object_5') : pass
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam
sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.color_type='TEXTURE'; sc.render.resolution_x=1200; sc.render.resolution_y=900
cd.type='ORTHO'; cd.ortho_scale=9.5; cam.location=(0.4,-2.5,20); cam.rotation_euler=(0,0,0)
# hide ceiling-ish meshes for top view: Object_10 spans the whole room (walls/ceiling)
bpy.data.objects['Object_10'].hide_render=True
sc.render.filepath=out+'_top.png'; bpy.ops.render.render(write_still=True)
bpy.data.objects['Object_10'].hide_render=False
for t in [o for o in bpy.data.objects if o.type=='FONT']: t.hide_render=True
cd.type='PERSP'; cd.lens=18
for i,(loc,tgt) in enumerate((((3.8,-0.5,1.6),(-1,-3,0.8)),((-3.2,-4.8,1.6),(1.5,-1,0.8)),((0.0,-4.9,1.7),(0,-0.5,0.9)))):
    cam.location=loc; cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=out+f'_v{i}.png'; bpy.ops.render.render(write_still=True)
