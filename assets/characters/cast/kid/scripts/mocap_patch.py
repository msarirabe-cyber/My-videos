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

    # vertex_parts() labels every ORIGINAL vertex, but the evaluated MakeHuman body has MASK modifiers (helper
    # geometry + clothes delete groups) that drop vertices -> label/point arrays of different length in
    # fit_chair/check/fix_hands. Label only the vertices the enabled masks keep (same order as the evaluated mesh).
    import numpy as np
    orig_vp = mocap.vertex_parts

    def kept(o):
        n = len(o.data.vertices)
        keep = np.ones(n, bool)
        for md in o.modifiers:
            if md.type != 'MASK' or not md.show_viewport or md.mode != 'VERTEX_GROUP':
                continue
            g = o.vertex_groups.get(md.vertex_group)
            inside = np.zeros(n, bool)
            if g is not None:
                gi = g.index
                for v in o.data.vertices:
                    for e in v.groups:
                        if e.group == gi and e.weight > md.threshold:
                            inside[v.index] = True
                            break
            keep &= (~inside) if md.invert_vertex_group else inside
        return keep

    def labels(o):
        """max-weight DEFORM group (a bone of the rig) per vertex - MPFB meshes also carry 'Left'/'Right'/'Mid'
        side groups with weight 1, which the original picked as the body part"""
        arm = next((m.object for m in o.modifiers if m.type == 'ARMATURE' and m.object), None)
        bones = set(arm.data.bones.keys()) if arm else None
        g = {x.index: x.name for x in o.vertex_groups}
        ok = {i for i, n in g.items() if bones is None or n in bones}
        lab = []
        for v in o.data.vertices:
            gs = [e for e in v.groups if e.group in ok]
            lab.append(mocap.canonical(g[max(gs, key=lambda e: e.weight).group]) if gs else '?')
        return np.array(lab, dtype=object)

    def vertex_parts(objs, step=1):
        out = []
        for o in objs:
            lab = labels(o)
            out.append(lab[kept(o)][::step])
        return np.concatenate(out) if out else np.zeros(0, dtype=object)

    mocap.vertex_parts = vertex_parts
    mocap._kid_patched = True
