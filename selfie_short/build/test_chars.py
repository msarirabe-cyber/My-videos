import bpy, sys, math
sys.path.insert(0,'.')
import chars, mocap, scene_utils as su
from mathutils import Vector
su.clear()
cam=su.stage(res=(600,900),samples=24)
D=chars.load_char('donald',at=(-0.5,0,0)); C=chars.load_char('cop',at=(0.5,0,0))
for ch,x in ((D,-0.5),(C,0.5)):
    seq=mocap.Sequence(); seq.add('idle_still',start=1,end=3)
    mocap.apply(ch['arm'],seq,start_frame=1,at=(x,0),heading=0)
bpy.context.scene.frame_set(20)
su.aim(cam,(0,0,1.0),4.2,15,5,40)
bpy.context.scene.render.filepath='peek/chars_full.png'; bpy.ops.render.render(write_still=True)
# faces
bpy.context.scene.render.resolution_x=400; bpy.context.scene.render.resolution_y=400
for nm,vals in [('neutral',{}),('smile',dict(smile=1)),('ugly',dict(mouth_open=1,squint=1,brows_frown=0.5)),('shock',dict(mouth_open=0.7,brows_up=1)),('sad',dict(sad=1))]:
    for k in ['smile','mouth_open','squint','brows_up','brows_frown','sad']: chars.face(D,**{k:0})
    chars.face(D,**vals)
    bpy.context.view_layer.update()
    head=D['arm'].matrix_world@D['arm'].pose.bones['mixamorig:Head_1'].head
    su.aim(cam,head+Vector((0,0,0.1)),0.75,10,3,60)
    bpy.context.scene.render.filepath=f'peek/face_{nm}.png'; bpy.ops.render.render(write_still=True)
