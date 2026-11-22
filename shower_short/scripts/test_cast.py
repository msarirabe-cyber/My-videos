import bpy, sys, math
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts"); sys.path.insert(0,"/home/user/My-videos/mocap")
import rutil, cast, mocap
SCR="/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/"
what=sys.argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
rutil.setup((480,640),16); rutil.sun(); rutil.ground()
if what.startswith('tim'):
    arm,parts=cast.load_timothy(what.split('_')[1])
    seq=mocap.Sequence(fps=30); seq.add('walk',start=0.2,end=2.2); res=mocap.apply(arm,seq,start_frame=1,at=(0,0),heading=0)
    cam=rutil.cam((1.6,-3.2,1.2),(0,-0.3,0.95),50)
    for i,f in enumerate((1,22,40)):
        bpy.context.scene.frame_set(f); hp=arm.matrix_world@arm.pose.bones['mixamorig:Hips'].head
        a=[35,-140,80][i]; r=3.4
        rutil.look(cam,(hp.x+r*math.sin(math.radians(a)),hp.y-r*math.cos(math.radians(a)),1.25),(hp.x,hp.y,0.95))
        rutil.render(SCR+f"c_{what}_{i}.png",f)
    rutil.look(cam,(hp.x+0.9,hp.y-0.4,1.7),(hp.x,hp.y,1.6)); rutil.render(SCR+f"c_{what}_face.png",f)
elif what.startswith('man'):
    root,arm,meshes,by=cast.load_mrman(what.split('_')[1])
    seq=mocap.Sequence(fps=30); seq.add('idle',start=0.5,end=2.0); res=mocap.apply(arm,seq,start_frame=1,at=(0,0),heading=0)
    cam=rutil.cam((1.2,-3.2,1.2),(0,0,0.95),50); rutil.render(SCR+f"c_{what}_0.png",20)
    rutil.look(cam,(0.35,-0.9,1.68),(0,0,1.6)); rutil.render(SCR+f"c_{what}_face.png",20)
elif what.startswith('dog'):
    arm,meshes,ex=cast.load_dog(what.split('_')[1])
    cam=rutil.cam((1.8,-1.5,0.7),(0,0,0.4),50); rutil.render(SCR+f"c_{what}_0.png",1)
