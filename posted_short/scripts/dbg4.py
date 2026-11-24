from lib import *
scn, cam = setup((360, 640))
ch = character('idiot')
for clip in ['look_at_device', 'phone_answer', 'binoculars', 'idle_still']:
    seq = mocap.Sequence(30); seq.add(clip, 0.0, None)
    r = mocap.apply(ch['arm'], seq, start_frame=1, at=(0, 0), heading=0)
    T = r.T; P = mocap.target_fk(T, r.M, r.hips)
    hz = r.hips[:, 2]; rh = P[:, T.map['RightHand']]; lh = P[:, T.map['LeftHand']]
    print(clip, ' '.join(f"{i/30:.1f}s:h{hz[i]:.2f}/R{rh[i,2]:.2f}/L{lh[i,2]:.2f}" for i in range(0, len(hz), 15)))
