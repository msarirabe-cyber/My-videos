"""Masked mocap (UPDATES 2026-11-29 rule 1: "applied to only the bones that need it (mask the rest)").
Two mocap.Sequence objects with the SAME item timing: `base` drives the whole body; `over` replaces only the
joints picked by `use` (e.g. the arms for a wave while the legs stay planted in a standing idle).
Both are real CMU clips; nothing is keyed by hand.
usage: mocap.apply(arm, MixSeq(base, over, ARMS), ...)"""
import numpy as np


def ARMS(name):
    return any(k in name for k in ('Shoulder', 'Arm', 'Hand', 'Finger', 'Thumb')) and 'Leg' not in name


def RIGHT_ARM(name):
    return ARMS(name) and (name.startswith('Right') or name.startswith('R'))


class MixSeq:
    def __init__(self, base, over, use=ARMS):
        self.base, self.over, self.use = base, over, use
        self.fps = base.fps; self.items = base.items

    def build(self):
        ra, la, roa, ma = self.base.build()
        rb, lb, _, _ = self.over.build()
        n = min(len(la), len(lb))
        if abs(len(la) - len(lb)) > 2:
            raise ValueError(f'MixSeq: base {len(la)} frames vs over {len(lb)} frames - give both the same timing')
        la = la[:n].copy()
        picked = [nm for nm in ra.idx if self.use(nm)]
        for nm in picked:
            la[:, ra.idx[nm]] = lb[:n, rb.idx[nm]]
        print('MIXSEQ joints from the overlay clip:', picked)
        return ra, la, roa[:n], ma


def foot_down(arm, res, f0, f1, fps=30, max_gap=0.09, tol=0.006, still=0.35):
    """put a resting foot flat on the floor: on frames f0..f1, a foot that is not moving (slower than `still` m/s)
    but hovers tol..max_gap above the floor is brought down with two-bone leg IK (the hips stay where they are).
    For poses where the lowest point is the other foot, a knuckle or the rump, so a whole-body drop can't fix it."""
    import bpy, numpy as np, mocap
    scn = bpy.context.scene; meshes = mocap.body_meshes(arm); a0, a1 = res.frames
    T, M, hips = res.T, res.M.copy(), res.hips
    P = mocap.target_fk(T, M, hips)
    n = 0
    for s in ('Left', 'Right'):
        ia = T.map[s + 'Foot']; it = T.map.get(s + 'ToeBase', ia)
        ank = P[:, ia]
        sp = np.r_[0, np.linalg.norm(np.diff(ank[:, :2], axis=0), axis=1)] * fps
        gap = np.zeros(len(ank))
        for f in range(max(f0, a0), min(f1, a1) + 1):
            i = f - a0
            if sp[i] > still: continue
            scn.frame_set(f); pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=2)
            pb = arm.pose.bones; mw = arm.matrix_world
            a = np.array(mw @ pb[T.bnames[ia]].head); tb = np.array(mw @ pb[T.bnames[it]].head)
            b = tb + 0.9 * (tb - a)                                         # heel .. toe tip, in the scene
            a, b, q = a[:2], b[:2], pts[:, :2]                             # the foot's footprint seen from above (the sole is far below the ankle bone)
            ab = b - a; t = np.clip((q - a) @ ab / (ab @ ab + 1e-9), 0, 1)
            near = pts[np.linalg.norm(q - (a + t[:, None] * ab), axis=1) < 0.08]
            if not len(near): continue
            g = near[:, 2].min() - res.floor_z
            if tol < g < max_gap: gap[i] = g - tol * 0.5
        if gap.max() <= 0: continue
        idx = np.nonzero(gap > 0)[0]                 # only the hovering frames are touched
        tgt = ank[idx].copy(); tgt[:, 2] -= gap[idx]
        M[idx] = mocap.leg_ik(T, M[idx], hips[idx], s, tgt, P[idx])
        P = mocap.target_fk(T, M, hips); n += int((gap > 0.003).sum())
    res.M = M
    mocap.write_action(T, M, hips, a0, res.action.name)
    res.action = arm.animation_data.action
    print('FOOT DOWN', arm.name, n, 'foot-frames')


def UPPER(name):
    """arms + chest, neck and head (the owner's phone clips show only the upper body; legs/hips come from the base)"""
    return ARMS(name) or name in ('Spine1', 'Spine2', 'Neck', 'Head')
