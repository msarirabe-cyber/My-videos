"""3 s test clip: calm idle (CMU mocap), blink, smooth change to a smile and back to neutral, slow push-in."""
import bpy, sys, os, math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','..','mocap'))
import rig_common as rc, face_nf, mocap
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; blend,out=a[0],a[1]; res_=a[2] if len(a)>2 else '720x1280'
w,h=map(int,res_.split('x'))
bpy.ops.wm.open_mainfile(filepath=blend)
arm=bpy.data.objects['NewFool']
seq=mocap.Sequence(fps=30); seq.add('idle_standing',start=0.5,end=4.0)
r=mocap.apply(arm,seq,start_frame=1,at=(0,0),heading=0)
sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=90; sc.render.fps=30
track=[(0.0,{}),(0.40,{}),(0.47,{'blink':1}),(0.53,{}),
       (0.85,{}),(1.20,{'shock':1}),(1.95,{'shock':1}),(2.35,{}),
       (2.62,{}),(2.69,{'blink':1}),(2.75,{}),(3.0,{})]
face_nf.key_expression_track(track)
rc.setup_render((w,h),14)
sc.frame_set(45); hp=arm.matrix_world@arm.pose.bones['mixamorig:Head'].head
cam=rc.camera((hp.x,hp.y,hp.z+0.02),0.95,8,hp.z+0.06,55)
# slow eased push-in + small arc (camera never still)
for f,(d,y) in ((1,(0.95,10)),(90,(0.72,2))):
    t=Vector((hp.x,hp.y,hp.z+0.02)); ang=math.radians(y)
    cam.location=t+Vector((math.sin(ang)*d,-math.cos(ang)*d,0.04))
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f)
for fc in cam.animation_data.action.fcurves:
    for p in fc.keyframe_points: p.interpolation='SINE'; p.easing='EASE_OUT'
sc.render.filepath=out+'/clip_'
sc.render.image_settings.file_format='PNG'
bpy.ops.render.render(animation=True)
