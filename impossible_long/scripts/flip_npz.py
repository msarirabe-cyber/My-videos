"""mirror a motion.npz left<->right (selfie videos are often mirrored):  python3 flip_npz.py IN.npz OUT.npz"""
import sys, numpy as np
d = dict(np.load(sys.argv[1], allow_pickle=True)); o = {}
for k, v in d.items():
    if k.startswith('joint_'):
        j = k[6:]; j2 = j.replace('left_', 'TMP_').replace('right_', 'left_').replace('TMP_', 'right_')
        v = v.astype(float).copy(); v[..., 0] *= -1; o['joint_' + j2] = v
    elif k == 'root_translation':
        v = v.astype(float).copy(); v[..., 0] *= -1; o[k] = v
    else: o[k] = v
np.savez(sys.argv[2], **o); print('flipped', sys.argv[2])
