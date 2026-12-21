"""Motion scan (Solo, Dec 21): every frame of every character, so clip joins are smooth and nothing shakes.
For each armature and each deforming bone it reads the posed world matrix on every frame and flags:
  POP    a sudden change of speed (a bad join or a jump): angular acceleration > POP_DEG deg/frame^2, or hips
         acceleration > POP_CM cm/frame^2
  SHAKE  jitter: the bone's turning speed flips direction 3+ frames in a row while turning > SHAKE_DEG deg/frame
  FREEZE a hold that snaps: a bone fully still for >= 8 frames that then starts at > 3 deg/frame (no ease-in)
usage (inside a segment script, after the scene is built):  import bk_motion_scan; bk_motion_scan.scan(f0, f1)
Prints a table; returns the list of problems (empty = pass)."""
import bpy, math
import numpy as np

POP_DEG, POP_CM, SHAKE_DEG = 6.0, 2.0, 1.2


def _rot_angle(R):
    c = (np.trace(R, axis1=-2, axis2=-1) - 1) / 2
    return np.degrees(np.arccos(np.clip(c, -1, 1)))


def scan(f0, f1, arms=None, skip_bones=('Jaw', 'Eye', 'eye', 'Brow', 'Lip', 'Mouth', 'Cheek', 'Tongue', 'Nose', 'Masseter', 'Caninus', 'Blink', 'CC_Base_Jaw', 'Teeth'),
         verbose=True):
    sc = bpy.context.scene
    arms = arms or [o for o in sc.objects if o.type == 'ARMATURE' and not o.hide_render and o.animation_data and o.animation_data.action]
    frames = list(range(f0, f1 + 1)); n = len(frames)
    data = {a.name: {} for a in arms}
    bones = {a.name: [b for b in a.pose.bones if b.bone.use_deform and not any(s in b.name for s in skip_bones)] for a in arms}
    for k, f in enumerate(frames):
        sc.frame_set(f)
        for a in arms:
            W = np.array(a.matrix_world)
            for b in bones[a.name]:
                M = W @ np.array(b.matrix)
                d = data[a.name].setdefault(b.name, np.zeros((n, 4, 4))); d[k] = M
    parent_of = {a.name: {b.name: (b.parent.name if b.parent and b.parent.name in data[a.name] else None) for b in bones[a.name]} for a in arms}
    probs = []
    for a in arms:
        for bn, M in data[a.name].items():
            R = M[:, :3, :3].copy()
            pn = parent_of[a.name].get(bn)
            if pn is not None:                                    # turn relative to the parent bone: flags the joint that moves, not its children
                Rp = data[a.name][pn][:, :3, :3]; Up, _, Vpt = np.linalg.svd(Rp); Rp = Up @ Vpt
                U0, _, V0t = np.linalg.svd(R); R = np.einsum('fji,fjk->fik', Rp, U0 @ V0t)
            # world matrices carry the rig's scale (e.g. 0.01 on Mixamo rigs): keep only the rotation (polar via SVD)
            U, _, Vt = np.linalg.svd(R); R = U @ Vt
            if n < 4: continue
            # per-frame turn (deg) between consecutive frames, and its change
            dR = np.einsum('fij,fkj->fik', R[1:], R[:-1])
            vel = _rot_angle(dR)                                  # >= 0
            acc = np.abs(np.diff(vel))
            for i in np.where(acc > POP_DEG)[0]:
                probs.append(('POP', a.name, bn, frames[i + 1], round(float(acc[i]), 1)))
            # signed turning about the bone's mean turning axis, for direction flips
            ax = np.stack([dR[:, 2, 1] - dR[:, 1, 2], dR[:, 0, 2] - dR[:, 2, 0], dR[:, 1, 0] - dR[:, 0, 1]], 1)
            for i in range(1, len(ax) - 2):
                trip = ax[i - 1:i + 3]
                if np.all(vel[i - 1:i + 3] > SHAKE_DEG) and all(np.dot(trip[j], trip[j + 1]) < 0 for j in range(3)):
                    probs.append(('SHAKE', a.name, bn, frames[i], round(float(vel[i]), 1)))
            still = vel < 0.05
            run = 0
            for i in range(len(vel)):
                if still[i]: run += 1; continue
                if run >= 8 and vel[i] > 3.0: probs.append(('FREEZE', a.name, bn, frames[i], round(float(vel[i]), 1)))
                run = 0
            if bn.split(':')[-1] in ('Hips', 'CC_Base_Hip', 'Bip01 Pelvis'):
                p = M[:, :3, 3]; la = np.linalg.norm(np.diff(p, 2, axis=0), axis=1) * 100
                for i in np.where(la > POP_CM)[0]:
                    probs.append(('POP', a.name, bn + '(move)', frames[i + 1], round(float(la[i]), 1)))
    # merge runs: one line per (kind, character, bone) range
    probs.sort(key=lambda p: (p[1], p[0], p[2], p[3]))
    merged = []
    for p in probs:
        if merged and merged[-1][:3] == p[:3] and p[3] - merged[-1][4] <= 2:
            m = merged[-1]; merged[-1] = (m[0], m[1], m[2], m[3], p[3], max(m[5], p[4]))
        else:
            merged.append((p[0], p[1], p[2], p[3], p[3], p[4]))
    if verbose:
        print('MOTION SCAN frames %d-%d, %d characters: %d problems' % (f0, f1, len(arms), len(merged)), flush=True)
        for m in merged[:200]:
            print('  %-6s %-14s %-24s f%d-%d  worst %.1f' % m, flush=True)
    return merged


def smooth_bones(arm, words, f0, f1, sigma=2.0):
    """Fix for POP/SHAKE: gaussian-smooth the rotation keys of the bones whose names contain any of `words`, between
    frames f0 and f1 (sigma in frames), with the edges eased back into the untouched keys. Quaternions are kept on one
    hemisphere and re-normalised. Re-run scan() after."""
    act = arm.animation_data.action
    groups = {}
    for fc in act.fcurves:
        if 'rotation_quaternion' not in fc.data_path: continue
        bn = fc.data_path.split('"')[1]
        if not any(w in bn for w in words): continue
        groups.setdefault(bn, {})[fc.array_index] = fc
    r = int(3 * sigma) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    for bn, fcs in groups.items():
        if len(fcs) < 4: continue
        kps = [fcs[i].keyframe_points for i in range(4)]
        fr = np.array([kp.co.x for kp in kps[0]])
        Q = np.stack([[kp.co.y for kp in kps[i]] for i in range(4)], 1)
        for j in range(1, len(Q)):
            if Q[j] @ Q[j - 1] < 0: Q[j] = -Q[j]
        pad = np.concatenate([np.repeat(Q[:1], r, 0), Q, np.repeat(Q[-1:], r, 0)])
        S = sum(k[i] * pad[i:i + len(Q)] for i in range(2 * r + 1))
        w = np.clip(np.minimum(fr - f0, f1 - fr) / max(1.0, 2 * sigma), 0, 1)[:, None]    # ease in/out of the range
        out = Q * (1 - w) + S * w; out /= np.linalg.norm(out, axis=1, keepdims=True)
        for i in range(4):
            for j, kp in enumerate(kps[i]):
                kp.co.y = out[j, i]; kp.handle_left.y = out[j, i]; kp.handle_right.y = out[j, i]
            fcs[i].update()
    return sorted(groups)
