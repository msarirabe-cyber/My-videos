"""Add finger bones to The Fool (his FBX rig has none) so hands can grip.
Fingers are found in the hand mesh (k-means across the hand), each gets a
3-bone chain along its centre line; skin weights move from hand.X to the
chain with soft blends at the knuckles. Bone local X = across the palm, so
curling a finger = rotation about local X."""
import bpy, numpy as np
from mathutils import Vector, Matrix


def _kmeans(x, k, it=50):
    c = np.quantile(x, np.linspace(0.1, 0.9, k))
    for _ in range(it):
        lab = np.argmin(np.abs(x[:, None] - c[None]), 1)
        c = np.array([x[lab == i].mean() if np.any(lab == i) else c[i] for i in range(k)])
    return np.sort(c)


def add(arm, lp):
    Ainv = arm.matrix_world.inverted() @ lp.matrix_world
    names = [g.name for g in lp.vertex_groups]
    V = np.array([tuple(Ainv @ v.co) for v in lp.data.vertices])
    out = {}
    for side in ('L', 'R'):
        hb = arm.data.bones['hand.' + side]
        Mh = np.array(hb.matrix_local); R = Mh[:3, :3]; o = Mh[:3, 3]
        gi = names.index('hand.' + side)
        w = np.zeros(len(V))
        for v in lp.data.vertices:
            for g in v.groups:
                if g.group == gi: w[v.index] = g.weight
        idx = np.where(w > 0.05)[0]
        L = (V[idx] - o) @ R                     # hand-bone local (x across, y along, z palm normal)
        hl = hb.length
        # thumb side: the side where verts stick out at mid-hand
        mid = L[(L[:, 1] > 0.35 * hl / 0.16 * 0.16) & (L[:, 1] < 0.6 * L[:, 1].max())]
        tsign = 1.0 if (mid[:, 0].max() - np.median(L[:, 0])) > (np.median(L[:, 0]) - mid[:, 0].min()) else -1.0
        ymax = L[:, 1].max()
        # fingers: verts beyond the knuckle line (65% of max reach), excluding the thumb
        yk = 0.62 * ymax
        fsel = L[:, 1] > yk + 0.12 * ymax
        cx = _kmeans(L[fsel, 0], 4)
        fingers = []
        for c in cx:
            m = (L[:, 1] > yk) & (np.abs(L[:, 0] - c) < 0.5 * np.min(np.diff(cx)))
            P = L[m]
            tip = P[np.argmax(P[:, 1])]
            base = np.array([np.median(P[P[:, 1] < yk + 0.1 * ymax, 0]) if np.any(P[:, 1] < yk + 0.1 * ymax) else c,
                             yk, np.median(P[:, 2])])
            fingers.append((base, tip))
        # order index->pinky away from the thumb
        fingers.sort(key=lambda bt: -tsign * bt[0][0])
        # thumb: verts on the thumb side outside the palm, below the knuckle line
        palm_edge = np.quantile(L[(L[:, 1] > 0.3 * ymax) & (L[:, 1] < yk), 0], 0.9 if tsign > 0 else 0.1)
        tm = (tsign * (L[:, 0] - palm_edge) > -0.01 * ymax) & (L[:, 1] < yk + 0.05 * ymax) & (L[:, 1] > 0.15 * ymax)
        TP = L[tm]
        far = TP[np.argmax(tsign * TP[:, 0] + 0.5 * TP[:, 1])]
        tbase = np.array([palm_edge - tsign * 0.15 * ymax, 0.3 * ymax, np.median(TP[:, 2])])
        chains = [('index', fingers[0]), ('middle', fingers[1]), ('ring', fingers[2]), ('pinky', fingers[3]), ('thumb', (tbase, far))]
        out[side] = dict(chains=chains, R=R, o=o, L=L, idx=idx, w=w[idx], tsign=tsign, yk=yk, ymax=ymax)
    # --- create bones
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    made = {}
    for side, d in out.items():
        R, o = d['R'], d['o']
        hand = eb['hand.' + side]
        xax = Vector(R[:, 0])
        for nm, (b, t) in d['chains']:
            segs = (0.42, 0.32, 0.26)
            par = hand; s0 = 0.0; made[(side, nm)] = []
            for k, f in enumerate(segs):
                p0 = b + (t - b) * s0; p1 = b + (t - b) * (s0 + f); s0 += f
                e = eb.new(f'{nm}{k + 1}.{side}')
                e.head = Vector(R @ p0 + o); e.tail = Vector(R @ p1 + o)
                e.align_roll(xax)
                e.parent = par; e.use_connect = k > 0; e.use_deform = True
                par = e; made[(side, nm)].append(e.name)
    bpy.ops.object.mode_set(mode='OBJECT')
    # --- weights
    for side, d in out.items():
        L, idx, w0 = d['L'], d['idx'], d['w']
        hg = lp.vertex_groups['hand.' + side]
        lines = []
        for nm, (b, t) in d['chains']:
            lines.append((nm, b, t))
        groups = {}
        for nm, b, t in lines:
            for k in range(3):
                n = f'{nm}{k + 1}.{side}'
                groups[n] = lp.vertex_groups.get(n) or lp.vertex_groups.new(name=n)
        for j, vi in enumerate(idx):
            p = L[j]; best = None
            for nm, b, t in lines:
                ax = t - b; Lr = np.linalg.norm(ax); u = ax / Lr
                s = np.dot(p - b, u) / Lr
                dist = np.linalg.norm((p - b) - np.dot(p - b, u) * u)
                if s < -0.15 or s > 1.15: continue
                if best is None or dist < best[0]: best = (dist, nm, s, Lr)
            if best is None: continue
            dist, nm, s, Lr = best
            if nm == 'thumb' and dist > 0.5 * Lr: continue
            if nm != 'thumb' and s < 0.0 and dist > 0.35 * Lr: continue
            # blend from hand into segment 1 around the knuckle
            f_hand = np.clip(1 - (s + 0.12) / 0.3, 0, 1)
            cuts = (0.0, 0.42, 0.74, 1.0)
            seg_w = np.zeros(3); ss = np.clip(s, 0, 0.999)
            k = 0 if ss < cuts[1] else (1 if ss < cuts[2] else 2)
            seg_w[k] = 1.0
            # soften the joints (+-4% of length)
            for jn, cj in ((0, cuts[1]), (1, cuts[2])):
                if abs(ss - cj) < 0.07:
                    a = (ss - cj + 0.07) / 0.14; a = a * a * (3 - 2 * a); seg_w[:] = 0; seg_w[jn] = 1 - a; seg_w[jn + 1] = a
            tot = w0[j]
            hg.add([int(vi)], float(tot * f_hand), 'REPLACE')
            for k2 in range(3):
                if seg_w[k2] > 0:
                    groups[f'{nm}{k2 + 1}.{side}'].add([int(vi)], float(tot * (1 - f_hand) * seg_w[k2]), 'REPLACE')
    return {k: v for k, v in made.items()}, {s: d['tsign'] for s, d in out.items()}


def curl(arm, side, amounts, frame=None, spread=0.0):
    """amounts: dict finger -> (deg1, deg2, deg3); + = toward the palm (sign found per side)"""
    for nm, degs in amounts.items():
        for k, dg in enumerate(degs):
            pb = arm.pose.bones.get(f'{nm}{k + 1}.{side}')
            if pb is None: continue
            pb.rotation_mode = 'XYZ'
            pb.rotation_euler = (np.radians(dg), 0, 0)
            if frame is not None: pb.keyframe_insert('rotation_euler', frame=frame)
