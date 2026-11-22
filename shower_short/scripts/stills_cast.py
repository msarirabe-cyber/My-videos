"""Checkpoint 1: cast line-up + props stills."""
import bpy, sys, math
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts"); sys.path.insert(0,"/home/user/My-videos/mocap")
import rutil, cast, mocap, dog, props
OUT="/home/user/My-videos/shower_short/stills/"
bpy.ops.wm.read_factory_settings(use_empty=True)
s=rutil.setup((1600,900),48); rutil.sun((58,0,-30),3.2); rutil.ground(60,(0.42,0.44,0.40))
def idle(arm,x,clip='idle',st=0.5,h=0):
    seq=mocap.Sequence(fps=30); seq.add(clip,start=st,end=st+1.0)
    res=mocap.apply(arm,seq,start_frame=1,at=(x,0),heading=h)
    rep=mocap.check(arm,res,every=5,verbose=False); print("CHK",arm.name,rep.get('floor'),rep.get('self'),rep.get('joints'))
xs=[-2.7,-1.5,-1.0,-0.2,1.2,2.4]
a,_=cast.load_timothy('hoodie','TimHoodie'); idle(a,xs[0],'idle_still',6.0)
a,_=cast.load_timothy('towel','TimTowel'); idle(a,xs[1],'idle_still',2.0)
r,a,m,by=cast.load_mrman('homeowner'); idle(a,xs[3],'idle_still',7.0)
bag=props.messenger_bag(); bag.location=(xs[3]+0.55,-0.1,0.29); bag.rotation_euler=(0,0,0.3)
r,a,m,by=cast.load_mrman('officer1'); idle(a,xs[4],'idle_still',2.6)
r,a,m,by=cast.load_mrman('officer2'); idle(a,xs[5],'idle_still',8.5)
for i,(v,x,sit) in enumerate((('a',-2.3,0),('b',-0.4,1),('police',1.7,0))):
    darm,dm,ex=cast.load_dog(v); tr=dog.Track(40); tr.yaw0=math.radians(-60)
    import numpy as np
    tr.xy[:]=(x,-1.5); tr.key('sit',[(0,sit),(39,sit)]); tr.key('pant',[(0,0.7),(39,0.7)])
    d=dog.Dog(darm,seed=i); d.animate(tr,1)
    print("DOG",v,dog.check(darm,dm,30,35,contact={k:c[29:] for k,c in d.contact.items()}))
rutil.cam((0.0,-9.2,1.5),(-0.25,0,0.95),48)
rutil.render(OUT+"cast_lineup.png",35)
