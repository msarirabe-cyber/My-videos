"""CMU mocap retarget test on the New Fool: idle -> walk -> idle, mocap.check, joint-limit check, foot sliding."""
import bpy, sys, os, json, math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','..','mocap'))
import mocap, rig_common as rc
a=sys.argv[sys.argv.index('--')+1:]; blend,out=a[0],a[1]; render='render' in a
bpy.ops.wm.open_mainfile(filepath=blend)
arm=bpy.data.objects['NewFool']
seq=mocap.Sequence(fps=30)
seq.add('idle_standing',start=0.5,end=2.0)
seq.add('walk',start=0.3,end=3.3,blend=0.4)
seq.add('idle_standing',start=2.0,end=3.5,blend=0.5)
res=mocap.apply(arm,seq,start_frame=1,at=(0,0),heading=0)
print('FRAMES',res.frames)
lift=mocap.fix_floor(arm,res); print('FIX_FLOOR lift cm',round(lift*100,1))
rep=mocap.check(arm,res,obstacles=[],floor_tol=0.01)
# knee/elbow flex (no hyperextension), head roll
bad=[]
for f in range(res.frames[0],res.frames[1]+1):
    bpy.context.scene.frame_set(f)
    for up,lo,mx in (('LeftUpLeg','LeftLeg',140),('RightUpLeg','RightLeg',140),('LeftArm','LeftForeArm',145),('RightArm','RightForeArm',145)):
        pa=arm.pose.bones['mixamorig:'+up]; pc=arm.pose.bones['mixamorig:'+lo]
        ang=math.degrees((pa.tail-pa.head).angle(pc.tail-pc.head))
        if ang>mx: bad.append((f,lo,round(ang)))
print('FLEX_BAD',bad[:10],len(bad))
json.dump({'frames':res.frames,'flex_bad':len(bad)},open(out+'/walk_check.json','w'))
if render:
    rc.setup_render((360,640),16)
    sc=bpy.context.scene
    for f in range(res.frames[0],res.frames[1]+1,12):
        sc.frame_set(f); hp=arm.matrix_world@arm.pose.bones['mixamorig:Hips'].head
        for o in [o for o in bpy.data.objects if o.type=='CAMERA']: bpy.data.objects.remove(o)
        rc.camera((hp.x,hp.y,0.95),4.6,60,1.1,40)
        sc.render.filepath=f"{out}/walk_{f:04d}.png"; bpy.ops.render.render(write_still=True)
