import sys; sys.path.insert(0,'/home/user/chess_work')
import bpy, math
from mathutils import Vector
import lib_c_props as PR, lib_c_sets as S, lib_c_anim as AN
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; coll=sc.collection; AN.render_setup(sc,'check'); sc.cycles.samples=16
S.world(sc,0.9)
root,bed,gate,bo=PR.dump_truck(coll)
bed.rotation_euler=(math.radians(float(sys.argv[-1])),0,0); gate.rotation_euler=(math.radians(-30),0,0)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); coll.objects.link(cam); sc.camera=cam
cam.location=(14,-1,3); cam.rotation_euler=(Vector((0,-1.5,2))-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.lens=35
sc.render.resolution_x,sc.render.resolution_y=640,400; sc.render.filepath='/home/user/chess_work/tt.png'; bpy.ops.render.render(write_still=True)
