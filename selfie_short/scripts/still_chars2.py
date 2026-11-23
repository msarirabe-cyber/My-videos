import sys; sys.path.insert(0,'/home/user/My-videos/selfie_short/scripts')
from sets import *
reset(); render_setup(1280,1000,32)
sky(0.8, sun=3.5, sun_rot=(math.radians(45),0,math.radians(30)))
g=ground_plane('floor',30,pbr_mat('conc',PH+'concrete_floor_02',scale=0.5,rough_mult=1.6))
chs=[(donald(),-0.9),(officer_a(),0),(officer_b(),0.9)]
for ch,x in chs:
    seq=mocap.Sequence(30); seq.add('idle_still',start=1.0,end=3.0)
    mapply(ch['arm'],seq,start_frame=1,at=(x,0),heading=0)
bpy.context.scene.frame_set(30)
area_light('rim',(0,3,2.6),(0,0,1.2),500,3)
cam=camera(lens=40); look(cam,(0.3,-5.6,1.35),(0,0,0.92))
render_to(SS+'stills/s01_characters.png')
