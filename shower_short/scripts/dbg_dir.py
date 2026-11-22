import sys, bpy, numpy as np
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts"); sys.path.insert(0,"/home/user/My-videos/mocap")
import cast, mocap, acting
for clip,a,b in (('walk',0.2,2.2),('walk_sneak',1.2,2.6),('walk_sneak',0,9.7)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tim,_=cast.load_timothy('hoodie','T')
    seq=mocap.Sequence(fps=30); seq.add(clip,start=a,end=b)
    r=acting.apply_at(tim,seq,(0,0),-90)
    h=r.hips; P=mocap.target_fk(r.T,r.M,r.hips)
    fw=np.cross(P[:,r.T.map['LeftUpLeg']]-P[:,r.T.map['RightUpLeg']],[0,0,1])
    print("DIR",clip,a,b,"start",h[0].round(2),"end",h[-1].round(2),"facing0",(fw[0]/np.linalg.norm(fw[0])).round(2),"facingEnd",(fw[-1]/np.linalg.norm(fw[-1])).round(2))
    if clip=='walk_sneaky_2':
        step=15
        for i in range(0,len(h)-step,step*4): print("  ",round(i/30,1),h[i].round(2),(fw[i]/np.linalg.norm(fw[i])).round(2))
