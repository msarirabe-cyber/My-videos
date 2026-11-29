"""Reactions reel for the New Fool: idle mocap + each expression eased in, held, eased out; slow camera drift."""
import bpy, sys, os, math
REPO=os.environ.get('REPO',os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','..')))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,REPO+'/mocap')
import rig_common as rc, face_fool, mocap, fool_tools
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; blend,out=a[0],a[1]; w,h=map(int,a[2].split('x')); samples=int(a[3])
bpy.ops.wm.open_mainfile(filepath=blend)
arm=bpy.data.objects['NewFool']
# timeline (s): talk, blink, smile, shock, sad, bored yawn, proud grin
T=[(0.0,{}),
   (0.30,{'talk_open':1}),(0.50,{'talk_mid':1}),(0.70,{'talk_open':1}),(0.90,{}),(1.10,{'talk_mid':1}),(1.30,{}),
   (1.60,{}),(1.67,{'blink':1}),(1.73,{}),
   (2.00,{}),(2.35,{'smile':1}),(3.10,{'smile':1}),(3.45,{}),
   (3.70,{}),(3.95,{'shock':1}),(4.70,{'shock':1}),(5.10,{}),
   (5.35,{}),(5.75,{'sad':1}),(6.50,{'sad':1}),(6.90,{}),
   (7.15,{}),(7.65,{'bored_yawn':1}),(8.40,{'bored_yawn':1}),(8.85,{}),
   (9.10,{}),(9.45,{'proud_grin':1}),(10.20,{'proud_grin':1}),(10.60,{}),
   (10.85,{}),(10.92,{'blink':1}),(10.98,{}),(11.40,{})]
END=round(T[-1][0]*30)+1
seq=mocap.Sequence(fps=30); seq.add('idle_standing',start=0.5,end=3.6)
for _ in range(4): seq.add('idle_standing',start=0.6,end=3.6,blend=0.5)     # loop the calm part of the idle
res=mocap.apply(arm,seq,start_frame=1,at=(0,0),heading=0); fool_tools.arms_out(arm,res); fool_tools.ground(arm,res)
sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=END; sc.render.fps=30
face_fool.key_expression_track(T)
import numpy as np
rolls=[]
for f in range(1,END+1,5):
    sc.frame_set(f); hb=arm.pose.bones['Head']; x=(arm.matrix_world.to_3x3()@hb.matrix.to_3x3()).col[0]
    rolls.append(abs(math.degrees(math.asin(max(-1,min(1,x.z))))))
print('MAX HEAD ROLL deg',round(max(rolls),1))
rc.setup_render((w,h),samples)
# camera follows the head smoothly (he sways/drifts in the idle mocap), slow eased arc + push-in
import numpy as np
H=[]
for f in range(1,END+1):
    sc.frame_set(f); H.append(np.array(arm.matrix_world@arm.pose.bones['Head'].head))
H=np.array(H); k=np.ones(31)/31; Hs=np.stack([np.convolve(np.pad(H[:,i],15,mode='edge'),k,mode='valid') for i in range(3)],1)
cam=rc.camera(Vector(Hs[0]),0.9,14,Hs[0][2]+0.1,55)
for f in range(1,END+1,3):
    t=(f-1)/(END-1); e=t*t*(3-2*t)
    d=0.95+(0.78-0.95)*e; y=math.radians(16+(-10-16)*e)
    tgt=Vector(Hs[f-1])+Vector((0,0,0.06))
    cam.location=tgt+Vector((math.sin(y)*d,-math.cos(y)*d,0.05))
    cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f)
sc.render.filepath=out+'/r_'; sc.render.image_settings.file_format='PNG'
f0=int(os.environ.get('F0',1)); f1=int(os.environ.get('F1',END)); sc.frame_start=f0; sc.frame_end=f1
bpy.ops.render.render(animation=True)
print('END',END)
