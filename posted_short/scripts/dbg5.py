from lib import *
scn, cam = setup((360, 640))
ch = character('idiot')
for clip in sys.argv[sys.argv.index('--')+1:]:
    seq = mocap.Sequence(30); seq.add(clip, 0.0, None)
    r = mocap.apply(ch['arm'], seq, start_frame=1, at=(0, 0), heading=0)
    T = r.T; P = mocap.target_fk(T, r.M, r.hips)
    rh = P[:, T.map['RightHand']] - r.hips; lh = P[:, T.map['LeftHand']] - r.hips
    print(clip, ' '.join(f"{i/30:.1f}:R({-rh[i,1]:.2f}f,{rh[i,2]:.2f}u)L({-lh[i,1]:.2f}f,{lh[i,2]:.2f}u)" for i in range(0, len(rh), 12)))
