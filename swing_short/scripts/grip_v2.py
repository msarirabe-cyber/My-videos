"""Final chain grip used in beats 4-5 (swing_short/scripts/beat_45.py): fists AROUND the chain with 0 triangle overlaps.
Recipe per hand (vertical chain, idiot seated facing -Y, out = +X for the left hand / -X for the right):
  1. wrist target = chain_point(z) - out*0.034 - fwd*0.025  (fwd = (0,-1,0)): hand on the INSIDE of the chain, palm
     facing it, fingers forward; elbow pole = shoulder - out*0.45 + (0,-0.05,-0.55); hp.set_hand(fwd, out).
  2. fit_grip(res, side, [chain], push=-out, f_local, frames, start_frame): fit_hold (palm onto it, 9 mm) +
     grip_joints (per-joint curl, 7 mm), then TRIANGLE-level clearance: back the hand off 2 mm at a time (then open
     the fingers 4 deg at a time) until BVHTree.overlap(hand, chain) == 0, +4 mm margin; the hand offset is applied
     to every held frame; fingers copied hand-relative; fists close over 3 frames at the start of the hold and open
     over 3 frames at the end (hand arrives palm first).
Needs: bpy, numpy, mocap, handpose (as hp)."""
import bpy, numpy as np
import mocap, handpose as hp


def fix_ctrl(T, M):
    """bones outside the Hips subtree back to rest (mocap.apply rotates rig controls on turned rigs)"""
    sub = set(hp._subtree(T, T.j('Hips')))
    for i in T.order:
        if i in sub:
            continue
        p = T.parent[i]
        M[:, i] = T.R[i] if p < 0 else M[:, p] @ T.R[p].T @ T.R[i]
    return M


def fit_grip(res, side, objs, push, f_local, frames, start_frame, clr=0.009, gclr=0.007):
    """see module doc. res: mocap Result-like (T, M, hips, action); f_local: index into res.M of the fit frame;
    frames: indices that hold the same grip; start_frame: scene frame of res.M[0]; push: unit vector pointing
    from the object toward the body (hand backs off along it)."""
    F0 = start_frame; scn = bpy.context.scene
    Tx = res.T
    one = type('R', (), {})(); one.T = Tx; one.M = res.M[f_local:f_local + 1].copy(); one.hips = res.hips[f_local:f_local + 1].copy()
    nm = res.action.name + '_fit'
    wr1 = lambda: mocap.write_action(Tx, fix_ctrl(Tx, one.M), one.hips, F0 + f_local, nm)
    wr1()
    if gclr is None:      # chains: palm onto it, fingers curl round it (fit_hold, 1.2 mm)
        d = hp.fit_hold(Tx, one, side, objs, push, F0 + f_local, wr1, clearance=clr)
    else:                 # bill: pinch with per-joint grip
        d = hp.fit_hold(Tx, one, side, objs, push, F0 + f_local, wr1, clearance=clr, curl_fingers=False)
        hp.grip_joints(Tx, one, side, objs, F0 + f_local, wr1, clearance=gclr)
    h = Tx.j(side + 'Hand')
    kids = [k for k in hp._subtree(Tx, h) if k != h]
    # triangle-level clearance (owner: 0 triangle overlaps): back the hand off the object 2 mm at a time,
    # then open the fingers 4 deg at a time, until no hand triangle touches it
    from mathutils.bvhtree import BVHTree as _BT
    def _tris(objs_):
        dg_ = bpy.context.evaluated_depsgraph_get(); V_ = []; F_ = []
        for o_ in objs_:
            e_ = o_.evaluated_get(dg_); me_ = e_.to_mesh(); mw_ = e_.matrix_world; off_ = len(V_)
            V_ += [mw_ @ v.co for v in me_.vertices]; F_ += [[off_ + i for i in p_.vertices] for p_ in me_.polygons]; e_.to_mesh_clear()
        return _BT.FromPolygons(V_, F_)
    def _n_over():
        scn.frame_set(F0 + f_local)
        return len(_tris(mocap.body_meshes(Tx.arm)).overlap(_tris(objs if isinstance(objs, (list, tuple)) else [objs])))
    pdir = np.asarray(push, float) / np.linalg.norm(push)
    for it_ in range(30):
        n_ = _n_over()
        if n_ == 0:
            Ph_ = mocap.target_fk(Tx, one.M, one.hips)[0][h]; Rk_ = one.M[0, h].copy()   # +4 mm margin for the frames around it
            one.M = hp.reach(Tx, one.M, one.hips, side, (Ph_ + pdir * 0.004)[None]); one.M[0, h] = Rk_; wr1()
            break
        if it_ < 12:
            Ph_ = mocap.target_fk(Tx, one.M, one.hips)[0][h]; Rk_ = one.M[0, h].copy()
            one.M = hp.reach(Tx, one.M, one.hips, side, (Ph_ + pdir * 0.002)[None]); one.M[0, h] = Rk_
        else:
            one.M = hp.curl(Tx, one.M, side, [0], (-4, -4, -4), thumb=(-3, -3, -3))
        wr1()
    print('TRIANGLE overlaps after fit', _n_over())
    # the fit may have moved the hand (pushed it off / onto the object): move it the same way on every held frame
    P_one = mocap.target_fk(Tx, one.M, one.hips)[0]; P_src = mocap.target_fk(Tx, res.M[f_local:f_local + 1], res.hips[f_local:f_local + 1])[0]
    dh = P_one[h] - P_src[h]
    if np.linalg.norm(dh) > 1e-4:
        fl = list(frames)
        Pf_all = mocap.target_fk(Tx, res.M, res.hips)
        for i in fl:
            Rh_keep = res.M[i, h].copy()
            res.M[i:i + 1] = hp.reach(Tx, res.M[i:i + 1], res.hips[i:i + 1], side, (Pf_all[i, h] + dh)[None])
            res.M[i, h] = Rh_keep
    print('FIT moved hand mm', round(float(np.linalg.norm(dh)) * 1000, 1))
    # fingers relative to the hand: copy as hand-local rotations
    Rh0 = one.M[0, h]
    fl_ = list(frames); n_c = 3 if len(fl_) > 8 else 0
    for j_, i in enumerate(fl_):
        Rh = res.M[i, h]
        # open hand (palm leading, fingers straight) at the ends of the hold, fist in between
        wq = 1.0 if n_c == 0 else min(1.0, (j_ + 1) / (n_c + 1), (len(fl_) - j_) / (n_c + 1)) if gclr is not None else 1.0
        if wq < 1.0:
            open_ = hp.curl(Tx, res.M[i:i + 1].copy(), side, [0], (4, 4, 4), thumb=(4, 4, 4))
        for k in kids:
            fist_k = Rh @ Rh0.T @ one.M[0, k]
            res.M[i, k] = fist_k if wq >= 1.0 else mocap.slerp_mats(open_[0, k][None], fist_k[None], np.array([[wq]]))[0]
    print('GRIP', res.action.name[:20], side, 'frame', F0 + f_local, 'min clearance mm', round(float(d) * 1000, 2))
    return d


