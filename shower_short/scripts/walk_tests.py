"""Checkpoint-1 walking tests: Timothy (mocap walk) and one German shepherd (walk -> sit), side by side in one clip."""
import bpy, sys, math, numpy as np
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts"); sys.path.insert(0,"/home/user/My-videos/mocap")
import rutil, cast, mocap, dog
OUT="/home/user/My-videos/shower_short/stills/walk_test/"
bpy.ops.wm.read_factory_settings(use_empty=True)
s=rutil.setup((540,960),12); rutil.sun((55,0,-35),3.2); rutil.ground(60,(0.42,0.44,0.40))
arm,parts=cast.load_timothy('hoodie')
seq=mocap.Sequence(fps=30); seq.add('walk',start=0.2,end=4.4)
res=mocap.apply(arm,seq,start_frame=1,at=(0.55,2.2),heading=0)
rep=mocap.check(arm,res,every=2,verbose=False); print("MANCHECK",{k:(v if len(str(v))<200 else str(v)[:200]) for k,v in rep.items()})
darm,dmeshes,ex=cast.load_dog('a')
n=126; tr=dog.Track(n); tr.path([(0,-0.45,1.6),(100,-0.45,-3.3),(125,-0.45,-3.6)]); tr.key('pant',[(0,0.8),(125,0.8)]); tr.key('wag',[(0,0.3),(125,0.3)])
d=dog.Dog(darm,seed=2); d.animate(tr,1)
print("DOGCHECK",dog.check(darm,[m for m in dmeshes],1,n,contact=d.contact))
cam=rutil.cam((4,0,1),(0,0,0.8),35)
for f in range(1,n+1):
    s.frame_set(f); hp=arm.matrix_world@arm.pose.bones['mixamorig:Hips'].head
    y=hp.y-0.2
    a=math.radians(55+20*math.sin(f/n*math.pi))
    rutil.look(cam,(0.05+4.3*math.sin(a),y-4.3*math.cos(a),1.15),(0.05,y,0.82))
    cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f)
s.frame_start=1; s.frame_end=n
s.render.filepath=OUT+"f_"; s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=92
bpy.ops.render.render(animation=True)
