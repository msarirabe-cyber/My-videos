"""CMU mocap retarget test on the New Fool: idle -> walk -> idle, fix_floor, mocap.check, knee/elbow flex."""
import bpy, sys, os, json, math
REPO=os.environ.get('REPO',os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','..')))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,REPO+'/mocap')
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
import fool_tools; fool_tools.arms_out(arm,res); print('GROUND dz',fool_tools.ground(arm,res))
lift=mocap.fix_floor(arm,res); print('FIX_FLOOR lift cm',round(lift*100,1))
rep=mocap.check(arm,res,obstacles=[],floor_tol=0.01)
bad=[]
for f in range(res.frames[0],res.frames[1]+1):
    bpy.context.scene.frame_set(f)
    for up,lo,mx in (('thigh.L','shin.L',140),('thigh.R','shin.R',140),('upper_arm.L','forearm.L',145),('upper_arm.R','forearm.R',145)):
        pa=arm.pose.bones[up]; pc=arm.pose.bones[lo]
        ang=math.degrees((pa.tail-pa.head).angle(pc.tail-pc.head))
        if ang>mx: bad.append((f,lo,round(ang)))
print('FLEX_BAD',bad[:10],len(bad))
json.dump({'frames':res.frames,'flex_bad':len(bad),'self':{k:v[:2] for k,v in rep['self'].items()},'floor':len(rep['floor'])},open(out+'/walk_check.json','w'))
if render:
    rc.setup_render((360,640),16)
    sc=bpy.context.scene
    for f in range(res.frames[0],res.frames[1]+1,12):
        sc.frame_set(f); hp=arm.matrix_world@arm.pose.bones['Hips'].head
        for o in [o for o in bpy.data.objects if o.type=='CAMERA']: bpy.data.objects.remove(o)
        rc.camera((hp.x,hp.y,0.95),4.6,60,1.1,40)
        sc.render.filepath=f"{out}/walk_{f:04d}.png"; bpy.ops.render.render(write_still=True)
