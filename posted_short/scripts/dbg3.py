from lib import *
scn, cam = setup((360, 640))
ch = character('cop')
for clip in ['typing_laptop', 'tv_channel_surf', 'drive', 'sit_on_stool', 'get_up_from_chair']:
    seq = mocap.Sequence(30); seq.add(clip, 0.0, None)
    r = mocap.apply(ch['arm'], seq, start_frame=1, at=(0, 0), heading=0)
    T = r.T; P = mocap.target_fk(T, r.M, r.hips)
    hz = r.hips[:, 2]; wr = P[:, T.map['RightHand']]
    print(clip, len(hz), 'hips z min/med', hz.min().round(2), np.median(hz).round(2), 'R hand z med', np.median(wr[:, 2]).round(2), 'hand fwd', np.median(-(wr[:, 1] - r.hips[:, 1])).round(2))
