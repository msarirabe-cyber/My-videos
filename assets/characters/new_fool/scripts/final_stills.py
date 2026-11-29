import bpy, sys, os
REPO=os.environ.get('REPO',os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','..')))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,REPO+'/mocap')
import rig_common as rc, face_fool, mocap
a=sys.argv[sys.argv.index('--')+1:]; blend,out,what=a[0],a[1],a[2]; samples=int(a[3]) if len(a)>3 else 40
bpy.ops.wm.open_mainfile(filepath=blend)
arm=bpy.data.objects['NewFool']
seq=mocap.Sequence(fps=30); seq.add('idle_standing',start=0.5,end=3.0); res=mocap.apply(arm,seq,start_frame=1,at=(0,0),heading=0)
import fool_tools; fool_tools.arms_out(arm,res); print('GROUND dz',fool_tools.ground(arm,res))
bpy.context.scene.frame_set(20)
hp=arm.matrix_world@arm.pose.bones['Head'].head
YAW={'front':0,'34':35,'side':90,'back':180}
if what=='body':
    rc.setup_render((720,1280),samples)
    for v in ('front','34','side','back'):
        rc.camera((0,0,0.92),5.2,YAW[v],1.0,50)
        bpy.context.scene.render.filepath=f"{out}/nf_{v}.png"; bpy.ops.render.render(write_still=True)
        rc.camera((hp.x,hp.y-0.02,hp.z+0.10),1.0,YAW[v],hp.z+0.12,60)
        bpy.context.scene.render.filepath=f"{out}/nf_head_{v}.png"; bpy.ops.render.render(write_still=True)
elif what=='faces':
    rc.setup_render((1080,1920),samples)
    rc.camera((hp.x,hp.y-0.05,hp.z+0.08),0.75,12,hp.z+0.11,60)
    for e in (os.environ['ONLY'].split(',') if os.environ.get('ONLY') else face_fool.EXPRESSIONS):
        face_fool.set_values(face_fool.values((e,1.0))); bpy.context.view_layer.update()
        bpy.context.scene.render.filepath=f"{out}/face_{e}.png"; bpy.ops.render.render(write_still=True)
