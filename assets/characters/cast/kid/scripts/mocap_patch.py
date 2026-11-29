"""Kid-specific patch for mocap/mocap.py (shared file not edited - CAST_COMMON rule).

mocap.py patch needed: leg_ik() takes its knee pole from the CURRENT knee offset (kn - (hip+ankle)/2). On a nearly
straight leg that offset is tiny and can point backwards, so the stance-width correction in retarget() and the foot
planting IK can flip the knee into a BACKWARD bend (seen on wave_hello / handshake: 30+ deg hyperextension on a
narrow-hipped child). Here the pole is the thigh's own kneecap direction (rest forward carried by the thigh's world
rotation), blended with the current offset only when the leg is clearly bent the right way. The knee then always
bends forward, like a real knee.
    import mocap, mocap_patch; mocap_patch.install(mocap)
"""
import numpy as np


def install(mocap):
    if getattr(mocap, "_kid_patched", False):
        return
    two_bone_ik, swing, target_fk, _carry_twins = mocap.two_bone_ik, mocap.swing, mocap.target_fk, mocap._carry_twins

    def leg_ik(T, M, hips, side, target, P=None):
        if P is None:
            P = target_fk(T, M, hips)
        iu, il, ia = T.map[side + 'UpLeg'], T.map[side + 'Leg'], T.map[side + 'Foot']
        hp, kn, an = P[:, iu], P[:, il], P[:, ia]
        # kneecap: world rotation delta of the thigh applied to the rest forward direction (-Y)
        D = M[:, iu] @ T.R[iu].T
        kc = D @ np.array([0, -1.0, 0])
        u = an - hp
        u /= np.linalg.norm(u, axis=-1, keepdims=True) + 1e-9
        kc = kc - (kc * u).sum(-1, keepdims=True) * u
        kc /= np.linalg.norm(kc, axis=-1, keepdims=True) + 1e-9
        pv = kn - (hp + an) / 2
        pv = pv - (pv * u).sum(-1, keepdims=True) * u
        good = (pv * kc).sum(-1, keepdims=True)              # current bend along the kneecap = keep it
        pole_dir = np.where(good > 0.02, pv / (np.linalg.norm(pv, axis=-1, keepdims=True) + 1e-9), kc)
        pole = kn + pole_dir * 0.5
        new_knee, new_ank = two_bone_ik(hp, kn, an, target, pole)
        M0 = M; M = M.copy()
        R1 = swing(kn - hp, new_knee - hp)
        kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp)
        an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
        R2 = swing(an1 - kn1, new_ank - kn1)
        M[:, iu] = R1 @ M[:, iu]
        M[:, il] = R2 @ R1 @ M[:, il]
        return _carry_twins(T, M0, M, (iu, il))

    mocap.leg_ik = leg_ik
    mocap._kid_patched = True
