import bpy, sys, math
sys.path.insert(0,'.'); sys.path.insert(0,'/home/user/My-videos/mocap/examples')
import sets, props as P, scene_utils as su
from mathutils import Vector
su.clear()
scn=bpy.context.scene; scn.render.engine='CYCLES'; scn.cycles.samples=24; scn.cycles.use_denoising=True
scn.view_settings.view_transform='AgX'
house=sets.street(); sets.sky()
car,_=sets.police_car((16.5,-3,-0.16),0)
r=sets.donald_room(None)
mn,mx=sets.measure(house); print('HOUSE',mn,mx)
for n in ['neighbour1','tree0','police_car','desk']:
    print(n,sets.measure(bpy.data.objects[n]))
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); scn.collection.objects.link(cam); scn.camera=cam
scn.render.resolution_x=540; scn.render.resolution_y=960
def shot(loc,tgt,lens,name):
    cam.location=loc; cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens
    scn.render.filepath='peek/'+name; bpy.ops.render.render(write_still=True)
shot((26,-9,3.0),(4,0,3),20,'st_a.png')
shot((4,-4.2,1.3),(-0.75,-4.9,0.8),16,'st_room.png')
