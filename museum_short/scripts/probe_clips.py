import bpy, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import chars, mocap
from mocap import target_fk
bpy.ops.wm.read_factory_settings(use_empty=True)
G = chars.load_guard()
for c in ('sit_down_get_up', 'get_up_from_chair', 'point', 'walk_sad', 'idle_still', 'idle_standing'):
    seq = mocap.Sequence(); seq.add(c); res = mocap.apply(G, seq, at=(0, 0), heading=0)
    P = target_fk(res.T, res.M, res.hips); T = res.T
    hz = res.hips[:, 2]; rh = P[:, T.map['RightHand'], 2]; lh = P[:, T.map['LeftHand'], 2]
    k = 8
    print(c, len(hz) / 30, 'hipz', np.round(hz[::k], 2).tolist()[:45])
    if c == 'point': print('  RH', np.round(rh[::k], 2).tolist()[:60]); print('  LH', np.round(lh[::k], 2).tolist()[:60])
