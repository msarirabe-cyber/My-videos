import bpy, sys
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[-4]); sc=bpy.context.scene
f=int(sys.argv[-3]); c=Vector(map(float,sys.argv[-2].split(','))); d=Vector(map(float,sys.argv[-1].split(',')))
sc.frame_set(f); cam=bpy.data.objects.new('D',bpy.data.cameras.new('D')); sc.collection.objects.link(cam); sc.camera=cam
cam.location=c+d; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); cam.data.lens=30
sc.use_nodes=False; sc.render.engine='CYCLES'; sc.cycles.samples=8; sc.render.resolution_x=640; sc.render.resolution_y=360
sc.render.filepath='/tmp/claude-0/x/dbg.png'; bpy.ops.render.render(write_still=True)
