import bpy,sys,math
sys.path.insert(0,'/home/user/My-videos/hijack_work/scripts')
from sets import *
v=sys.argv[-1]
cam=new_scene(res=(720,1280),samples=24)
bpy.context.scene.view_settings.exposure=0.8
world_hdri(PH+'/qwantani_night_puresky.hdr',0.3)
R=living_room(v)
R['screen_mat'].node_tree.nodes['SCREEN'].inputs[0].default_value=(0.3,0.6,0.35,1)
for i,(loc,tgt,lens) in enumerate([((0.3,-2.0,1.6),(0,1.7,0.9),24),((0.9,1.3,1.3),(0,-1.2,0.7),20),((0,1.0,1.0),(0,1.8,0.85),30)]):
    cam.location=loc; aim_at(cam,tgt); cam.data.lens=lens
    bpy.context.scene.render.filepath=ROOT+f'/stills/room_{v}_{i}.png'
    bpy.ops.render.render(write_still=True)
