import bpy,sys,math
sys.path.insert(0,'/home/user/My-videos/hijack_work/scripts')
from sets import *
which=sys.argv[-1]
def shot(name,loc,tgt,lens,res=(720,1280)):
    cam=bpy.context.scene.camera; cam.location=loc; aim_at(cam,tgt); cam.data.lens=lens
    bpy.context.scene.render.resolution_x,bpy.context.scene.render.resolution_y=res
    bpy.context.scene.render.filepath=ROOT+f'/stills/{name}.png'; bpy.ops.render.render(write_still=True)
if which=='street':
    cam=new_scene(samples=24); world_hdri(PH+'/qwantani_night_puresky.hdr',0.35,tint=(0.6,0.7,1.0))
    R=living_room('A'); R['screen_mat'].node_tree.nodes['SCREEN'].inputs[0].default_value=(0.5,0.7,1.0,1)
    street(); neighborhood(); tower((35,-160,0),120); city_far(yr=(60,420))
    shot('street_0',(28,-176,127),(8,-60,40),26)
    shot('street_1',(4,-14,3.5),(0,-2.3,1.6),28)
elif which=='roomB':
    cam=new_scene(samples=24); world_hdri(PH+'/qwantani_night_puresky.hdr',0.3)
    R=living_room('B'); R['screen_mat'].node_tree.nodes['SCREEN'].inputs[0].default_value=(0.4,0.5,0.9,1)
    bpy.context.scene.view_settings.exposure=0.8
    shot('roomB_0',(1.2,-1.9,1.5),(0,1.6,0.9),22)
elif which=='mask':
    cam=new_scene(samples=24)
    piv,sh,fl=corrugated_set(); piv.rotation_euler.z=0.35
    r,a,ms,l=import_masked(at=(0,0,0))
    seq=mocap.Sequence(); seq.add('idle_standing',start=4,end=6); mocap.apply(a,seq,at=(0,0),heading=0)
    bpy.context.scene.frame_set(10)
    shot('mask_set',(0.3,-2.6,1.55),(0,0,1.35),35)
elif which=='office':
    cam=new_scene(samples=24); R=fbi_office()
    shot('office',(2.4,-2.2,1.7),(-0.3,1.0,1.0),20)
elif which=='control':
    cam=new_scene(samples=24)
    fm=tv_screen_mat('feed',ROOT+'/stills/mask_set.png',strength=1.5)
    R=control_room(fm)
    shot('control_room',(1.5,-2.8,1.7),(0,1.5,1.2),20)
elif which=='props':
    cam=new_scene(res=(1280,720),samples=24)
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value=(0.2,0.2,0.22,1)
    light('AREA',(0,-2,2),150,(1,1,1),2,name='k'); aim_at(bpy.data.objects['k'],(0,0,0.3))
    box('tbl',(0,0,-0.02),(4,3,0.04),mat('tbl',(0.3,0.2,0.12),0.6))
    tv,scr=crt_tv((-1.0,0.2,0),0.3,0.7,tv_screen_mat('s',ROOT+'/stills/mask_set.png'))
    clk=wall_clock((0.1,0.6,0.25),0)
    sw=flyswatter(); sw.location=(0.55,0,0.3); sw.rotation_euler=(0,0.4,0.2)
    t=vhs_tape(); t.location=(0.9,-0.3,0.06); t.rotation_euler=(0,0,0.3)
    v,sl=vcr_deck((0.95,0.25,0))
    p,pm=smartphone(); p.location=(1.35,-0.35,0.08); p.rotation_euler=(-1.2,0,0.2)
    b=popcorn_bowl(); b.location=(0.25,-0.45,0)
    shot('props',(0.2,-2.6,1.2),(0.1,0,0.3),30,res=(1280,720))
