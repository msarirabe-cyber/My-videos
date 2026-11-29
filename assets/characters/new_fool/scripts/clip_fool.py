"""3 s test clip: calm idle (CMU mocap), blink, smooth change to shock and back to neutral, slow push-in."""
import bpy, sys, os, math
REPO=os.environ.get('REPO',os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','..')))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,REPO+'/mocap')
import rig_common as rc, face_fool, mocap, fool_tools
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; blend,out=a[0],a[1]; w,h=map(int,(a[2] if len(a)>2 else '540x960').split('x'))
bpy.ops.wm.open_mainfile(filepath=blend)
arm=bpy.data.objects['NewFool']
seq=mocap.Sequence(fps=30); seq.add('idle_standing',start=0.5,end=4.0)
res=mocap.apply(arm,seq,start_frame=1,at=(0,0),heading=0); fool_tools.arms_out(arm,res); fool_tools.ground(arm,res)
sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=90; sc.render.fps=30
face_fool.key_expression_track([(0.0,{}),(0.40,{}),(0.47,{'blink':1}),(0.53,{}),
       (0.85,{}),(1.20,{'shock':1}),(1.95,{'shock':1}),(2.35,{}),
       (2.62,{}),(2.69,{'blink':1}),(2.75,{}),(3.0,{})])
rc.setup_render((w,h),14)
sc.frame_set(45); hp=arm.matrix_world@arm.pose.bones['Head'].head
cam=rc.camera((hp.x,hp.y,hp.z+0.05),0.95,8,hp.z+0.08,55)
for f,(d,y) in ((1,(0.95,10)),(90,(0.72,2))):
    t=Vector((hp.x,hp.y,hp.z+0.05)); ang=math.radians(y)
    cam.location=t+Vector((math.sin(ang)*d,-math.cos(ang)*d,0.04))
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f)
for fc in cam.animation_data.action.fcurves:
    for p in fc.keyframe_points: p.interpolation='SINE'; p.easing='EASE_OUT'
sc.render.filepath=out+'/clip_'; sc.render.image_settings.file_format='PNG'
bpy.ops.render.render(animation=True)
