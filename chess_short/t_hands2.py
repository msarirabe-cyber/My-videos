import sys; sys.path.insert(0,'/home/user/My-videos/mocap')
import numpy as np, mocap
for c in sys.argv[1:]:
    b=mocap.load_clip(c); W,P=b.fk(b.local,b.root_pos); idx=b.idx
    z=P[1:,:,2]; foot=np.minimum(z[:,idx['LeftFoot']],z[:,idx['RightFoot']]).min(); s=1.62/(z[:,idx['Head']].max()-foot)
    rh=(z[:,idx['RightHand']]-foot)*s; lh=(z[:,idx['LeftHand']]-foot)*s; hd=(z[:,idx['Head']]-foot)*s
    hx=P[1:,idx['Hips'],:2]*s
    print(c)
    for f in range(0,len(z),6): print(f'  {f/30:4.1f}s R {rh[f]:.2f} L {lh[f]:.2f} head {hd[f]:.2f} hips_xy {hx[f].round(2)}')
