import bpy, sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','..','mocap'))
import rig_common as rc, face_nf, mocap
a=sys.argv[sys.argv.index('--')+1:]; blend,out,what=a[0],a[1],a[2]
bpy.ops.wm.open_mainfile(filepath=blend)
arm=bpy.data.objects['NewFool']
seq=mocap.Sequence(fps=30); seq.add('idle_standing',start=0.5,end=3.0); mocap.apply(arm,seq,start_frame=1,at=(0,0),heading=0)
bpy.context.scene.frame_set(20)
hp=arm.matrix_world@arm.pose.bones['mixamorig:Head'].head
YAW={'front':0,'34':35,'side':90,'back':180}
if what=='body':
    rc.setup_render((720,1280),40)
    for v in ('front','34','side','back'):
        rc.camera((0,0,0.92),5.2,YAW[v],1.0,50)
        bpy.context.scene.render.filepath=f"{out}/nf_{v}.png"; bpy.ops.render.render(write_still=True)
        rc.camera((hp.x,hp.y-0.02,hp.z+0.08),1.0,YAW[v],hp.z+0.10,60)
        bpy.context.scene.render.filepath=f"{out}/nf_head_{v}.png"; bpy.ops.render.render(write_still=True)
elif what=='faces':
    rc.setup_render((1080,1920),28)
    rc.camera((hp.x,hp.y-0.05,hp.z+0.075),0.75,12,hp.z+0.09,60)
    for e in face_nf.EXPRESSIONS:
        face_nf.set_values(face_nf.EXPRESSIONS[e])
        bpy.context.scene.render.filepath=f"{out}/face_{e}.png"; bpy.ops.render.render(write_still=True)
