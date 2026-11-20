import sys; sys.path.insert(0,'/home/user/My-videos/mocap')
import numpy as np, mocap
for c in ['place_object','pass_object','buy_handover','pick_up_box','two_hand_work','look_at_device','quarrel','point','joy','cheer','get_up_from_chair','sit_down_get_up','laugh','laugh_2','shrug','shrug_2','idle_still']:
    b=mocap.load_clip(c); W,P=b.fk(b.local,b.root_pos); 
    idx=b.idx; H=(P[1:,idx['Head'],1]-np.minimum(P[1:,idx['LeftFoot'],1],P[1:,idx['RightFoot'],1])).max() if False else None
    # Y-up raw; use z after conversion: fk returns blender frame
    z=P[1:,:,2]; foot=np.minimum(z[:,idx['LeftFoot']],z[:,idx['RightFoot']]).min()
    head=z[:,idx['Head']].max()-foot; s=1.62/head
    rh=(z[:,idx['RightHand']]-foot)*s; lh=(z[:,idx['LeftHand']]-foot)*s; hip=(z[:,idx['Hips']]-foot)*s
    fr=np.argmin(np.minimum(rh,lh))
    print(f'{c:18s} dur {len(z)/30:5.1f}s  minhand {min(rh.min(),lh.min()):.2f} at {fr/30:.1f}s  hipmin {hip.min():.2f}  maxhand {max(rh.max(),lh.max()):.2f}')
