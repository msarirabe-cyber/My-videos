import bpy, sys, math
sys.path.insert(0,'/home/user/My-videos/selfie_short/build'); sys.path.insert(0,'/home/user/My-videos/mocap/examples')
import scene_utils as su, sets, chars, scene_home as H
from mathutils import Vector
su.clear()
scn=bpy.context.scene; scn.render.engine='CYCLES'; scn.cycles.samples=32; scn.cycles.use_denoising=True
scn.view_settings.view_transform='AgX'
house=sets.street(); sets.sky(); H.room_lights()
D=chars.load_char('donald')
R=H.build(D)
print('INFO',R['info']['hips'],R['desk_top'],R['seat_top'])
import mocap
rep=mocap.check(D['arm'],R['res'],obstacles=[o for o in R['chair'].children_recursive if o.type=='MESH']+[o for o in R['desk'].children_recursive if o.type=='MESH'],every=10)
scn.frame_set(60)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); scn.collection.objects.link(cam); scn.camera=cam
scn.render.resolution_x=540; scn.render.resolution_y=960
def shot(loc,tgt,lens,name):
    cam.location=loc; cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens
    scn.render.filepath='peek/'+name; bpy.ops.render.render(write_still=True)
hp=D['arm'].matrix_world@D['arm'].pose.bones['mixamorig:Head_1'].head
shot((0.8,-2.4,1.5),(H.DX,-4.6,0.9),18,'room_a.png')
shot((H.DX-0.1,-4.85,1.25),hp+Vector((0,0,0.05)),35,'room_face.png')
