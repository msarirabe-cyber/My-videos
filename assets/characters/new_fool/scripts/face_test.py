import bpy, sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import rig_common as rc, face_fool
a=sys.argv[sys.argv.index('--')+1:]; blend,out,res=a[0],a[1],a[2]; exprs=a[3].split(',') if len(a)>3 else list(face_fool.EXPRESSIONS)
w,h=map(int,res.split('x')); samples=int(a[4]) if len(a)>4 else 24
bpy.ops.wm.open_mainfile(filepath=blend)
arm=bpy.data.objects['NewFool']
if os.environ.get('POSE')=='idle':
    sys.path.insert(0,os.environ.get('REPO',os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','..')))+'/mocap'); import mocap
    seq=mocap.Sequence(fps=30); seq.add('idle_standing',start=0.5,end=3.0); mocap.apply(arm,seq,start_frame=1,at=(0,0),heading=0)
    bpy.context.scene.frame_set(20)
rc.setup_render((w,h),samples)
hp=arm.matrix_world@arm.pose.bones['Head'].head
rc.camera((hp.x,hp.y-0.05,hp.z+0.06),0.75,12,hp.z+0.09,60)
for e in exprs:
    face_fool.set_values(face_fool.values((e,1.0))); bpy.context.view_layer.update()
    bpy.context.scene.render.filepath=f"{out}/face_{e}.png"; bpy.ops.render.render(write_still=True)
