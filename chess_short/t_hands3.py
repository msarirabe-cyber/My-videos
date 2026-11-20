import sys; sys.path.insert(0,'/home/user/My-videos/mocap')
import numpy as np, mocap
for c in sys.argv[1:]:
    b=mocap.load_clip(c); W,P=b.fk(b.local,b.root_pos); idx=b.idx
    z=P[1:,:,2]; foot=np.minimum(z[:,idx['LeftFoot']],z[:,idx['RightFoot']]).min(); s=1.62/(z[:,idx['Head']].max()-foot)
    hip=(z[:,idx['Hips']]-foot)*s; hd=(z[:,idx['Head']]-foot)*s
    sw=np.linalg.norm(P[1:,idx['LeftHand']]-P[1:,idx['RightHand']],axis=1)*s
    rh=(z[:,idx['RightHand']]-foot)*s; lh=(z[:,idx['LeftHand']]-foot)*s
    print(c, ' '.join(f'{f/30:.1f}:hip{hip[f]:.2f}/hd{hd[f]:.2f}/span{sw[f]:.2f}/h{(rh[f]+lh[f])/2:.2f}' for f in range(0,len(z),6)))
