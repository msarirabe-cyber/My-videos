"""mocap.py helper (no change to the shared file): Gaussian smoothing of the retargeted world rotations and
hips path right after mocap.retarget, BEFORE arm fixes and foot planting - so planting still locks the feet.
    import mocap_patch; mocap_patch.install(sigma=1.2)"""
import numpy as np
import mocap
from scipy.ndimage import gaussian_filter1d

_orig = mocap.retarget


def smooth_M(M, hips, sigma):
    if sigma <= 0:
        return M, hips
    F, B = M.shape[:2]
    q = mocap.mat_to_quat(M.reshape(-1, 3, 3)).reshape(F, B, 4)
    for t in range(1, F):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    q = gaussian_filter1d(q, sigma, axis=0, mode='nearest')
    q /= np.linalg.norm(q, axis=-1, keepdims=True)
    M2 = mocap.quat_to_mat(q.reshape(-1, 4)).reshape(F, B, 3, 3)
    hips2 = gaussian_filter1d(hips, sigma, axis=0, mode='nearest')
    return M2, hips2


def install(sigma=1.2):
    def retarget(T, src, local, root):
        M, hips, scale = _orig(T, src, local, root)
        M, hips = smooth_M(M, hips, sigma)
        return M, hips, scale
    mocap.retarget = retarget
