import sys; sys.path.insert(0,'/home/user/My-videos/mocap')
import numpy as np, mocap
for c in sys.argv[1:]:
    b=mocap.load_clip(c); W,P=b.fk(b.local,b.root_pos); idx=b.idx
    z=P[1:,:,2]; foot=np.minimum(z[:,idx['LeftFoot']],z[:,idx['RightFoot']]).min(); s=1.62/(z[:,idx['Head']].max()-foot)
    out=[]
    for f in range(0,len(z),6):
        rh=(z[f,idx['RightHand']]-foot)*s; lh=(z[f,idx['LeftHand']]-foot)*s
        re=(z[f,idx['RightForeArm']]-foot)*s; le=(z[f,idx['LeftForeArm']]-foot)*s
        out.append(f'{f/30:.1f}:R{rh:.2f}/e{re:.2f} L{lh:.2f}/e{le:.2f}')
    print(c,' '.join(out))
