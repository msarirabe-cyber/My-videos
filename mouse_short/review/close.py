import bpy, sys, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/tmp/claude-0/s/444522402171/scratchpad/m.blend')
sc=bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = 450, 600; sc.eevee.taa_render_samples=4
OUT='/home/user/My-videos/mouse_short/review'
cam=sc.camera; cam.constraints[0].mute=True; cam.animation_data_clear(); cam.data.animation_data_clear()
MJ=bpy.data.objects['Armature.001']; JK=bpy.data.objects['Armature']
# extra neutral fill light so close-ups are readable
L=bpy.data.lights.new('rev_fill','AREA'); L.energy=120; L.size=3; lo=bpy.data.objects.new('rev_fill',L); sc.collection.objects.link(lo)
def B(a,n,t=False): pb=a.pose.bones[n]; return a.matrix_world@(pb.tail if t else pb.head)
def frame_axes(a):
    up=(B(a,'CC_Base_NeckTwist01')-B(a,'CC_Base_Hip')).normalized()
    lr=(B(a,'CC_Base_L_Upperarm')-B(a,'CC_Base_R_Upperarm')).normalized()
    fw=lr.cross(up).normalized(); return up,lr,fw
def shot(name,f,a,target_bone,view,dist,lens=50,tgt_off=Vector()):
    sc.frame_set(f); bpy.context.view_layer.update()
    up,lr,fw=frame_axes(a); t=B(a,target_bone)+tgt_off
    d={'front':fw,'back':-fw,'left':lr,'right':-lr,'top':up,'front_left':(fw+lr).normalized(),'front_right':(fw-lr).normalized(),'front_high':(fw+up*0.6).normalized()}[view]
    loc=t+d*dist
    cam.location=loc; cam.rotation_euler=(t-loc).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens; cam.data.clip_start=0.01
    lo.location=loc+up*0.5; lo.rotation_euler=(t-lo.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True); print('OK',name)
S=sys.argv[sys.argv.index('--')+1]
if S=='mj':
    shot('mj_f180_arms_front',180,MJ,'CC_Base_Spine02','front',1.0,40)
    shot('mj_f180_Rhand_tube',180,MJ,'CC_Base_R_Hand','front_high',0.35,50)
    shot('mj_f180_arms_side',180,MJ,'CC_Base_Spine02','right',1.0,40)
    shot('mj_f180_body_front',180,MJ,'CC_Base_Spine02','front',2.4,40,Vector((0,0,-0.25)))
    shot('mj_f180_Lhand',180,MJ,'CC_Base_L_Hand','front_high',0.35,50)
    shot('mj_f180_arms_back',180,MJ,'CC_Base_Spine02','back',1.0,40)
    shot('mj_f300_face',300,MJ,'CC_Base_Head','front',0.6,50)
    shot('mj_f150_arms_front',150,MJ,'CC_Base_Spine02','front',1.0,40)
if S=='jake':
    shot('jake_f195_face',195,JK,'CC_Base_Head','front',0.55,50)
    shot('jake_f300_chest_mouse',300,JK,'CC_Base_Spine02','front',0.8,40)
    shot('jake_f60_face',60,JK,'CC_Base_Head','front',0.55,50)
